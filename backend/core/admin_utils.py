import csv

from django.http import HttpResponse
from django.utils import timezone


def export_csv(filename, columns):
    """Build an admin action that downloads the selected rows as a CSV file.

    columns is a list of (header, function taking the object) pairs.
    """
    def action(modeladmin, request, queryset):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        stamp = timezone.localtime().strftime("%Y-%m-%d")
        response["Content-Disposition"] = f'attachment; filename="{filename}-{stamp}.csv"'
        response.write("﻿")  # so Excel opens it as UTF-8
        writer = csv.writer(response)
        writer.writerow([header for header, _ in columns])
        for obj in queryset:
            writer.writerow([_safe(get(obj)) for _, get in columns])
        return response

    action.short_description = "Download selected as CSV"
    action.__name__ = f"export_{filename.replace('-', '_')}_csv"
    return action


def _safe(value):
    """Stop spreadsheet apps from running cell values as formulas."""
    if value is None:
        return ""
    text = str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text
