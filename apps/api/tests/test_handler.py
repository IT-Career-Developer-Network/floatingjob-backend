import json

from apps.api.tests.http_event import build_event
from aws_lambda_powertools.utilities.typing import LambdaContext

from api.handler import lambda_handler


def test_health_returns_ok(context: LambdaContext) -> None:
    response = lambda_handler(build_event("GET", "/health"), context)

    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {"status": "ok"}
