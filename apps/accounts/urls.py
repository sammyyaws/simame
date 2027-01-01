from django.urls import path

from .views import LoginCodeView, MeView, SessionView

urlpatterns = [
    path("auth/code/", LoginCodeView.as_view(), name="login-code"),
    path("auth/session/", SessionView.as_view(), name="session"),
    path("me/", MeView.as_view(), name="me"),
]
