"""Infrastructure views that are not part of any user-facing app."""
from django.db import connection
from django.db.utils import DatabaseError
from django.http import HttpResponse


def healthz(request):
    """Health check for container orchestration.

    Without parameters it is a liveness check that only proves the process
    answers. With ``?ready=1`` it also checks the database, so a pod that cannot
    reach it is taken out of the Service.
    """
    if request.GET.get("ready"):
        try:
            connection.ensure_connection()
        except DatabaseError:
            return HttpResponse("database unavailable", status=503, content_type="text/plain")
    return HttpResponse("ok", content_type="text/plain")
