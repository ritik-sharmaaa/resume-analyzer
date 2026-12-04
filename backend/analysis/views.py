import logging
import os
import time

from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes, throttle_classes
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.views import scoped
from core.models import SiteSettings
from .checks import basic_report, run_checks
from .gemini import GeminiError, analyze_resume
from .models import Report, Resume
from .resume import ResumeError, extract, looks_like_resume

log = logging.getLogger(__name__)

ERROR_STATUS = {
    "NO_FILE": 400, "NOT_PDF": 400, "BAD_TYPE": 400, "TOO_LARGE": 413, "UNREADABLE": 422,
    "NO_TEXT": 422, "NOT_A_RESUME": 422, "LIMIT": 429,
}
# When the AI service itself fails, the rule-based checks still give a report.
AI_UNAVAILABLE = {"AI_NOT_CONFIGURED", "AI_BUSY", "AI_ERROR"}


def fail(code, message):
    return Response({"code": code, "error": message}, status=ERROR_STATUS.get(code, 400))


def over_daily_limit(user):
    if user.is_staff:
        return None
    limit = SiteSettings.load().daily_analysis_limit
    since = timezone.now() - timezone.timedelta(hours=24)
    if Report.objects.filter(user=user, created_at__gte=since).count() >= limit:
        return fail("LIMIT", f"You have run {limit} analyses in the last 24 hours, which is the daily limit. Please try again tomorrow.")
    return None


def _options(request, user):
    target_role = str(request.data.get("target_role") or user.target_role or "").strip()[:120]
    job_description = str(request.data.get("job_description") or "").strip()[:8000]
    level = user.get_experience_level_display() if user.experience_level else ""
    return target_role, job_description, level


def _run(user, resume, target_role, job_description, level):
    """Analyze stored resume text and save the report."""
    started = time.monotonic()
    checks = run_checks(resume.text, resume.pages, job_description)
    engine, model_name = Report.GEMINI, settings.GEMINI_MODEL
    try:
        result = analyze_resume(resume.text, target_role, level, job_description)
    except GeminiError as exc:
        if exc.code not in AI_UNAVAILABLE:
            raise
        log.warning("Gemini unavailable (%s); using the built-in checks", exc.code)
        result = basic_report(resume.text, checks, target_role)
        engine, model_name = Report.BASIC, ""

    return Report.objects.create(
        user=user,
        resume=resume,
        filename=resume.filename,
        target_role=target_role,
        job_description=job_description,
        checks=checks,
        engine=engine,
        model_name=model_name,
        duration_ms=int((time.monotonic() - started) * 1000),
        **result,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser])
@throttle_classes([scoped("analyze")])
def analyze(request):
    upload = request.FILES.get("file")
    if not upload:
        return fail("NO_FILE", "Choose your resume to upload.")
    if upload.size > settings.MAX_UPLOAD_BYTES:
        return fail("TOO_LARGE", "This file is larger than 10 MB.")
    limited = over_daily_limit(request.user)
    if limited:
        return limited

    target_role, job_description, level = _options(request, request.user)
    try:
        doc = extract(upload)
        if not looks_like_resume(doc.text):
            raise ResumeError("NOT_A_RESUME", "This does not look like a resume, so no score was given. Please upload your CV or resume.")
        filename = os.path.basename(upload.name)[:255]
        # The same file uploaded again reuses its stored text.
        resume = Resume.objects.filter(user=request.user, sha256=doc.sha256).first()
        created = resume is None
        if created:
            resume = Resume.objects.create(
                user=request.user, filename=filename, file_type=doc.file_type, size_bytes=upload.size,
                pages=doc.pages, word_count=doc.word_count, sha256=doc.sha256, text=doc.text,
            )
        elif resume.filename != filename:
            resume.filename = filename
            resume.save(update_fields=["filename"])
        try:
            report = _run(request.user, resume, target_role, job_description, level)
        except GeminiError:
            if created:
                resume.delete()  # not a resume after all; keep nothing
            raise
    except (ResumeError, GeminiError) as exc:
        return fail(exc.code, exc.message)
    return Response(report.as_json(), status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([JSONParser])
@throttle_classes([scoped("analyze")])
def reanalyze(request, pk):
    """Check a resume that was uploaded before, for example against a new job post."""
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    limited = over_daily_limit(request.user)
    if limited:
        return limited
    target_role, job_description, level = _options(request, request.user)
    try:
        report = _run(request.user, resume, target_role, job_description, level)
    except GeminiError as exc:
        return fail(exc.code, exc.message)
    return Response(report.as_json(), status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def report_list(request):
    reports = Report.objects.filter(user=request.user)[:200]
    return Response([r.as_json(full=False) for r in reports])


@api_view(["GET", "DELETE"])
@permission_classes([IsAuthenticated])
def report_detail(request, pk):
    report = get_object_or_404(Report.objects.select_related("resume"), pk=pk, user=request.user)
    if request.method == "DELETE":
        resume = report.resume
        report.delete()
        # Remove the stored resume text once no report uses it.
        if resume and not resume.reports.exists():
            resume.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    return Response(report.as_json())


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def resume_list(request):
    return Response([r.as_json() for r in Resume.objects.filter(user=request.user)[:50]])
