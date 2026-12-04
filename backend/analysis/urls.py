from django.urls import path

from . import views

urlpatterns = [
    path("analyze", views.analyze),
    path("reports", views.report_list),
    path("reports/<int:pk>", views.report_detail),
    path("resumes", views.resume_list),
    path("resumes/<int:pk>/analyze", views.reanalyze),
]
