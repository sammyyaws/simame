from pathlib import Path

from django.db import connection
from django.http import FileResponse
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .private_files import open_private_file


class HealthView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return Response({"status": "ok"})


class PrivateFileView(APIView):
    """The signed, expiring token is the permission; it is only issued to allowed users."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, token):
        stored = open_private_file(token)
        if stored is None:
            raise NotFound("This link has expired. Go back and open the file again.")
        response = FileResponse(
            stored.open("rb"), as_attachment=True, filename=Path(stored.name).name
        )
        response["Cache-Control"] = "private, no-store"
        return response
