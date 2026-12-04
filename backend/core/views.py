from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from accounts.views import clean_name, scoped
from .models import ContactMessage


@api_view(["POST"])
@authentication_classes([TokenAuthentication])
@permission_classes([AllowAny])
@throttle_classes([scoped("contact")])
def contact(request):
    name = clean_name(request.data.get("name"))
    email = str(request.data.get("email") or "").strip().lower()
    message = str(request.data.get("message") or "").strip()
    if not name:
        return Response({"error": "Please enter your name."}, status=400)
    try:
        validate_email(email)
    except ValidationError:
        return Response({"error": "Enter a valid email address so we can reply."}, status=400)
    if len(message) < 10:
        return Response({"error": "Please write a little more in your message."}, status=400)
    ContactMessage.objects.create(
        name=name, email=email, message=message[:5000],
        user=request.user if request.user.is_authenticated else None,
    )
    return Response({"sent": True}, status=201)
