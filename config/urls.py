from django.conf import settings
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from common.views import HealthView, PrivateFileView

v1 = [
    path("health/", HealthView.as_view(), name="health"),
    path("files/<str:token>/", PrivateFileView.as_view(), name="private-file"),
    path("", include("apps.accounts.urls")),
    path("", include("apps.locations.urls")),
    path("", include("apps.catalogue.urls")),
    path("", include("apps.partners.urls")),
]

if settings.API_DOCS_ENABLED:
    v1 += [
        path("schema/", SpectacularAPIView.as_view(), name="schema"),
        path("docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
    ]

urlpatterns = [path("api/v1/", include(v1))]
