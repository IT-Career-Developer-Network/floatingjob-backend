import json
from typing import Any

import pytest
from aws_lambda_powertools.utilities.typing import LambdaContext

from admin_api.handler import lambda_handler


@pytest.fixture
def context() -> LambdaContext:
    ctx = LambdaContext()
    ctx._function_name = "admin-api-test"
    ctx._memory_limit_in_mb = 512
    ctx._invoked_function_arn = "arn:aws:lambda:ap-northeast-2:123456789012:function:admin-api-test"
    ctx._aws_request_id = "5f8e9c1b-0000-4000-8000-000000000000"
    return ctx


def build_event(method: str, path: str) -> dict[str, Any]:
    """API Gateway HTTP API payload v2.0 이벤트를 만듭니다."""
    return {
        "version": "2.0",
        "routeKey": f"{method} {path}",
        "rawPath": path,
        "rawQueryString": "",
        "headers": {"host": "example.execute-api.ap-northeast-2.amazonaws.com"},
        "requestContext": {
            "accountId": "123456789012",
            "apiId": "abc123",
            "domainName": "example.execute-api.ap-northeast-2.amazonaws.com",
            "domainPrefix": "example",
            "requestId": "5f8e9c1b-0000-4000-8000-000000000000",
            "routeKey": f"{method} {path}",
            "stage": "$default",
            "time": "01/Jan/2026:00:00:00 +0000",
            "timeEpoch": 1767225600000,
            "http": {
                "method": method,
                "path": path,
                "protocol": "HTTP/1.1",
                "sourceIp": "1.2.3.4",
                "userAgent": "pytest",
            },
        },
        "isBase64Encoded": False,
    }


def test_health_returns_ok(context: LambdaContext) -> None:
    response = lambda_handler(build_event("GET", "/health"), context)

    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {"status": "ok"}
