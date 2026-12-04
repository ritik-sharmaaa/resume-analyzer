from django.conf import settings
from django.db import models


class Resume(models.Model):
    """An uploaded resume. The text read from the file is kept so the same
    resume can be checked again against another job without uploading it
    again. The original file is not stored."""

    PDF = "pdf"
    DOCX = "docx"
    TYPES = [(PDF, "PDF"), (DOCX, "Word")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="resumes")
    filename = models.CharField(max_length=255)
    file_type = models.CharField(max_length=4, choices=TYPES, default=PDF)
    size_bytes = models.PositiveIntegerField(default=0)
    pages = models.PositiveSmallIntegerField(null=True, blank=True)
    word_count = models.PositiveIntegerField(default=0)
    sha256 = models.CharField(max_length=64, db_index=True)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.filename} ({self.user})"

    def as_json(self):
        return {
            "id": self.id,
            "filename": self.filename,
            "file_type": self.file_type,
            "pages": self.pages,
            "word_count": self.word_count,
            "created_at": self.created_at.isoformat(),
        }


class Report(models.Model):
    """The result of one analysis."""

    LEVELS = [("excellent", "Strong"), ("good", "Getting there"), ("poor", "Needs work")]
    GEMINI = "gemini"
    BASIC = "basic"
    ENGINES = [(GEMINI, "Gemini"), (BASIC, "Built-in checks only")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reports")
    resume = models.ForeignKey(Resume, null=True, blank=True, on_delete=models.SET_NULL, related_name="reports")
    filename = models.CharField(max_length=255)
    target_role = models.CharField(max_length=120, blank=True)
    job_description = models.TextField(blank=True)
    score = models.PositiveSmallIntegerField()
    level = models.CharField(max_length=10, choices=LEVELS)
    summary = models.TextField(blank=True)
    breakdown = models.JSONField(default=dict)       # {"keywords": 0-100, ...}
    found_skills = models.JSONField(default=list)
    missing_skills = models.JSONField(default=list)
    strengths = models.JSONField(default=list)
    improvements = models.JSONField(default=list)    # [{"priority","area","issue","fix"}]
    checks = models.JSONField(default=list)          # [{"id","label","status","detail"}]
    engine = models.CharField(max_length=10, choices=ENGINES, default=GEMINI)
    model_name = models.CharField(max_length=80, blank=True)
    duration_ms = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} {self.filename} {self.score}"

    def as_json(self, full=True):
        data = {
            "id": self.id,
            "filename": self.filename,
            "target_role": self.target_role,
            "score": self.score,
            "level": self.level,
            "engine": self.engine,
            "created_at": self.created_at.isoformat(),
            "resume_id": self.resume_id,
        }
        if full:
            data.update({
                "job_description": self.job_description,
                "summary": self.summary,
                "breakdown": self.breakdown,
                "found_skills": self.found_skills,
                "missing_skills": self.missing_skills,
                "strengths": self.strengths,
                "improvements": self.improvements,
                "checks": self.checks,
                "resume": self.resume.as_json() if self.resume_id and self.resume else None,
            })
        return data
