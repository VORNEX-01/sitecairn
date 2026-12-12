from django.contrib import admin
from django.urls import path

from audits.views import create_scan, health, report_detail

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health),
    path("api/scan/", create_scan),
    path("api/reports/<uuid:report_id>/", report_detail),
]
