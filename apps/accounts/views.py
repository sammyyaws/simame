from django.conf import settings
from django.contrib.auth import login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.generics import UpdateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from common.api import InputMixin

from .models import Address, User
from .permissions import IsAdministrator, IsSuperAdministrator
from .serializers import (
    AddressSerializer,
    AdministratorSerializer,
    LoginCodeRequestSerializer,
    LoginCodeVerifySerializer,
    UserSerializer,
)
from .services import send_login_code, set_administrator, verify_login_code


def session_payload(user):
    return {"user": UserSerializer(user).data if user.is_authenticated else None}


class LoginCodeView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login_code"

    @extend_schema(request=LoginCodeRequestSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        serializer = LoginCodeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data["phone"]
        send_login_code(phone)
        return Response(
            {
                "phone": phone,
                "code_length": settings.LOGIN_CODE_LENGTH,
                "resend_after": settings.LOGIN_CODE_RESEND_SECONDS,
            }
        )


@method_decorator(ensure_csrf_cookie, name="dispatch")
@method_decorator(csrf_protect, name="dispatch")
class SessionView(APIView):
    """GET who is signed in, POST a code to sign in, DELETE to sign out."""

    permission_classes = [AllowAny]
    throttle_scope = "login_verify"

    def get_throttles(self):
        return [ScopedRateThrottle()] if self.request.method == "POST" else []

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        return Response(session_payload(request.user))

    @extend_schema(request=LoginCodeVerifySerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        serializer = LoginCodeVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = verify_login_code(**serializer.validated_data)
        login(request, user, backend=settings.AUTHENTICATION_BACKENDS[0])
        return Response(session_payload(user))

    @extend_schema(responses={204: None})
    def delete(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(UpdateAPIView):
    serializer_class = UserSerializer
    http_method_names = ["patch", "options"]

    def get_object(self):
        return self.request.user


class AddressViewSet(viewsets.ModelViewSet):
    pagination_class = None
    serializer_class = AddressSerializer
    queryset = Address.objects.all()

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user.pk)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class AdministratorView(InputMixin, APIView):
    """A super administrator chooses who is in the admin team."""

    permission_classes = [IsSuperAdministrator]

    @extend_schema(responses=UserSerializer(many=True))
    def get(self, request):
        team = User.objects.filter(roles__code__in=IsAdministrator.roles).distinct()
        return Response(UserSerializer(team.prefetch_related("roles"), many=True).data)

    @extend_schema(request=AdministratorSerializer, responses=UserSerializer(many=True))
    def post(self, request):
        set_administrator(**self.read(AdministratorSerializer), actor=request.user)
        return self.get(request)
