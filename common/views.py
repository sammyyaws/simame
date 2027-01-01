from pathlib import Path

from django.db import connection
from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.generics import RetrieveUpdateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdministrator

from .audit import AuditedModelMixin
from .models import PlatformSettings
from .private_files import open_private_file
from .uploads import PHOTO_SIGNATURES


class HealthView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return Response({"status": "ok"})


class PlatformSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlatformSettings
        exclude = ["id", "last_payout_on"]
        extra_kwargs = {
            **{
                field.name: {"min_value": 1}
                for field in PlatformSettings._meta.fields
                if field.name.endswith(("_hours", "_minutes", "_ahead", "_bookings"))
            },
            "payout_weekday": {"min_value": 0, "max_value": 6},
        }


class PlatformSettingsView(AuditedModelMixin, RetrieveUpdateAPIView):
    permission_classes = [IsAdministrator]
    http_method_names = ["get", "patch", "options"]
    serializer_class = PlatformSettingsSerializer

    def get_object(self):
        return PlatformSettings.load()


class PrivateFileView(APIView):
    """The signed, expiring token is the permission; it is only issued to allowed users."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(responses=OpenApiTypes.BINARY)
    def get(self, request, token):
        stored = open_private_file(token)
        if stored is None:
            raise NotFound("This link has expired. Go back and open the file again.")
        # Photos open in the page; other documents are downloaded.
        is_photo = Path(stored.name).suffix in PHOTO_SIGNATURES
        response = FileResponse(
            stored.open("rb"), as_attachment=not is_photo, filename=Path(stored.name).name
        )
        response["Cache-Control"] = "private, no-store"
        return response
