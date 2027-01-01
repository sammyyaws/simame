from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import AdminGarmentTypeViewSet, AdminServiceViewSet, CatalogueView

admin_router = SimpleRouter()
admin_router.register("services", AdminServiceViewSet, basename="admin-service")
admin_router.register("garment-types", AdminGarmentTypeViewSet, basename="admin-garment-type")

urlpatterns = [
    path("catalogue/", CatalogueView.as_view(), name="catalogue"),
    path("admin/", include(admin_router.urls)),
]
