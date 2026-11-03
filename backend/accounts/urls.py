from django.urls import path

from . import views

urlpatterns = [
    path("auth/config", views.auth_config),
    path("auth/otp/request", views.otp_request),
    path("auth/otp/verify", views.otp_verify),
    path("auth/google", views.google_login),
    path("auth/apple", views.apple_login),
    path("auth/logout", views.logout),
    path("me", views.me),
]
