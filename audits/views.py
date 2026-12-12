import logging
import os

from django.http import JsonResponse
from django.views.decorators.http import require_GET
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.throttling import AnonRateThrottle

from .models import SiteReport
from .scanner import run_scan

logger = logging.getLogger(__name__)


class ScanThrottle(AnonRateThrottle):
    rate = os.environ.get("API_RATE_LIMIT", "5/hour")


@require_GET
def health(request):
    return JsonResponse({"status": "ok", "service": "sitecairn-api"})


@api_view(["POST"])
@throttle_classes([ScanThrottle])
def create_scan(request):
    try:
        result = run_scan(request.data.get("url", ""))
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except Exception:
        logger.exception("Unexpected website scan failure")
        return JsonResponse(
            {
                "error": "The website could not be checked. It may be unavailable or blocking automated requests."
            },
            status=422,
        )
    report = SiteReport.objects.create(
        target_host=result["host"], score=result["score"], result=result
    )
    return JsonResponse({"id": str(report.id), "report": result}, status=201)


@require_GET
def report_detail(request, report_id):
    try:
        report = SiteReport.objects.get(id=report_id)
    except SiteReport.DoesNotExist:
        return JsonResponse({"error": "Report not found."}, status=404)
    return JsonResponse(
        {
            "id": str(report.id),
            "created_at": report.created_at.isoformat(),
            "report": report.result,
        }
    )
