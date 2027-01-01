from django.conf import settings
from rest_framework import serializers

from .fields import PhoneField
from .models import User


class LoginCodeRequestSerializer(serializers.Serializer):
    phone = PhoneField()


class LoginCodeVerifySerializer(LoginCodeRequestSerializer):
    code = serializers.RegexField(rf"^\d{{{settings.LOGIN_CODE_LENGTH}}}$")


class UserSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "phone", "full_name", "email", "roles"]
        read_only_fields = ["id", "phone"]

    def get_roles(self, user) -> list[str]:
        return sorted(user.role_codes)
