from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.views import exception_handler as drf_exception_handler


class BusinessRuleError(APIException):
    """A valid request that a business rule does not allow right now."""

    status_code = status.HTTP_409_CONFLICT
    default_code = "conflict"

    def __init__(self, message, code=None):
        super().__init__(message, code)


class ServiceUnavailableError(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_code = "service_unavailable"


def exception_handler(exc, context):
    """
    Give every API error the same shape:
    {"error": {"code": str, "message": str, "fields": {name: [messages]}}}
    """
    response = drf_exception_handler(exc, context)
    if response is None:
        return None

    fields = {}
    if isinstance(exc, ValidationError):
        code, message = "invalid", "Check the highlighted fields."
        if isinstance(exc.detail, dict):
            fields = dict(exc.detail)
            general = fields.pop("non_field_errors", None)
            if general:
                message = " ".join(str(item) for item in general)
        else:
            message = " ".join(str(item) for item in exc.detail)
    else:
        detail = getattr(exc, "detail", None) or response.data.get("detail", "")
        code, message = getattr(detail, "code", "error"), str(detail)

    response.data = {"error": {"code": code, "message": message, "fields": fields}}
    return response
