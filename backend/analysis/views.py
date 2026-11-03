import os

from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes, throttle_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.views import scoped
from .gemini import GeminiError, analyze_resume
from .models import Report
from .resume import ResumeError, extract_text, looks_like_resume

ERROR_STATUS = {
    "NO_FILE": 400, "NOT_PDF": 400, "TOO_LARGE": 413, "UNREADABLE": 422,
    "NO_TEXT": 422, "NOT_A_RESUME": 422,
    "AI_NOT_CONFIGURED": 503, "AI_BUSY": 503, "AI_ERROR": 502,
}


def fail(code, message):
    return Response({"code": code, "error": message}, status=ERROR_STATUS.get(code, 400))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser])
@throttle_classes([scoped("analyze")])
def analyze(request):
    upload = request.FILES.get("file")
    if not upload:
        return fail("NO_FILE", "Choose a PDF resume to upload.")
    if upload.size > settings.MAX_UPLOAD_BYTES:
        return fail("TOO_LARGE", "This file is larger than 10 MB.")
    if not upload.name.lower().endswith(".pdf"):
        return fail("NOT_PDF", "Only PDF files are supported.")

    try:
        text = extract_text(upload)
        if not looks_like_resume(text):
            raise ResumeError("NOT_A_RESUME", "This does not look like a resume, so no score was given. Please upload your CV or resume.")
        result = analyze_resume(text)
    except (ResumeError, GeminiError) as exc:
        return fail(exc.code, exc.message)

    report = Report.objects.create(
        user=request.user,
        filename=os.path.basename(upload.name)[:255],
        model_name=settings.GEMINI_MODEL,
        **result,
    )
    return Response(report.as_json(), status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def report_list(request):
    reports = Report.objects.filter(user=request.user)[:100]
    return Response([r.as_json(full=False) for r in reports])


@api_view(["GET", "DELETE"])
@permission_classes([IsAuthenticated])
def report_detail(request, pk):
    report = get_object_or_404(Report, pk=pk, user=request.user)
    if request.method == "DELETE":
        report.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    return Response(report.as_json())
