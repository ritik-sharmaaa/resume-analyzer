from django.urls import path

from . import views

urlpatterns = [
    path("auth/config", views.auth_config),
    path("auth/register", views.register),
    path("auth/register/verify", views.register_verify),
    path("auth/login", views.password_login),
    path("auth/password/forgot", views.password_forgot),
    path("auth/password/reset", views.password_reset),
    path("auth/otp/request", views.otp_request),
    path("auth/otp/verify", views.otp_verify),
    path("auth/google", views.google_login),
    path("auth/apple", views.apple_login),
    path("auth/logout", views.logout),
    path("me", views.me),
    path("me/password", views.change_password),
    path("me/email", views.change_email),
    path("me/email/verify", views.change_email_verify),
    path("me/activity", views.activity),
    path("me/social/<str:provider>", views.unlink_social),
]
