from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from apps.common.exceptions import GatePassError


def exception_handler(exc, context):
    if isinstance(exc, GatePassError):
        return Response({"error": exc.message}, status=exc.status)

    response = drf_exception_handler(exc, context)
    if response is not None:
        data = response.data
        if isinstance(data, dict) and "detail" in data and len(data) == 1:
            return Response({"error": str(data["detail"])}, status=response.status_code)
        return Response({"error": "Request failed", "details": data}, status=response.status_code)

    return Response(
        {"error": "Unexpected server error"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
    )
