from django.conf import settings
from rest_framework import serializers

from .fields import PhoneField
from .models import Address, User


class LoginCodeRequestSerializer(serializers.Serializer):
    phone = PhoneField()


class LoginCodeVerifySerializer(LoginCodeRequestSerializer):
    code = serializers.RegexField(rf"^\d{{{settings.LOGIN_CODE_LENGTH}}}$")


class AddressSerializer(serializers.ModelSerializer):
    phone = PhoneField()

    class Meta:
        model = Address
        fields = ["id", "label", "phone", "address", "landmark", "latitude", "longitude"]


class UserSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "phone", "full_name", "email", "roles"]
        read_only_fields = ["id", "phone"]

    def get_roles(self, user) -> list[str]:
        return sorted(user.role_codes)


class AdministratorSerializer(serializers.Serializer):
    phone = PhoneField()
    is_administrator = serializers.BooleanField()
