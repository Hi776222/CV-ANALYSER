from django.contrib import admin
from django.urls import path

urlpatterns = [
    path("admin/", admin.site.urls),
    # Ajouter les routes versionnées sous /api/v1/ au fur et à mesure.
]
