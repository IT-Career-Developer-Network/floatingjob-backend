"""API Gateway 요청을 인증·게시물 Router로 전달하는 전체 API 진입점."""

from typing import Any

from aws_lambda_powertools import Logger
from aws_lambda_powertools.event_handler import APIGatewayHttpResolver
from aws_lambda_powertools.logging import correlation_paths
from aws_lambda_powertools.utilities.typing import LambdaContext

from api.auth import controller as auth_controller
from api.auth.problems import register_exception_handlers
from api.posts import controller as posts_controller

logger = Logger()
# 타입 힌트로 요청을 검증한 뒤, 아래에 등록된 Router에서 경로를 찾습니다.
app = APIGatewayHttpResolver(enable_validation=True)
app.include_router(auth_controller.router)
# Service의 인증 예외가 500이 아니라 약속된 401·409 응답이 되도록 앱에 등록합니다.
register_exception_handlers(app)
app.include_router(posts_controller.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
def lambda_handler(event: dict[str, Any], context: LambdaContext) -> dict[str, Any]:
    """Lambda가 받은 API Gateway 이벤트를 Resolver에 넘겨 해당 경로를 실행합니다."""
    return app.resolve(event, context)
