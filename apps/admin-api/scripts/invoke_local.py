"""로컬 디버그용 핸들러 실행기.

VS Code의 admin-api Lambda 핸들러 디버그 구성이 편집기에서 열어 둔 이벤트 JSON을
인자로 이 파일을 실행합니다. handler.py에 중단점을 걸고 F5를 누르면 그대로 멈춥니다.

src/ 밖에 있으므로 배포 이미지(uv_build의 module-root = src)에는 포함되지 않습니다.

    uv run python apps/admin-api/scripts/invoke_local.py apps/admin-api/events/http-api-health.json
"""

import json
import sys
from pathlib import Path
from typing import Any

from aws_lambda_powertools.utilities.typing import LambdaContext

from admin_api.handler import lambda_handler


def build_context() -> LambdaContext:
    """Lambda가 주입하는 context를 로컬에서 흉내 냅니다."""
    ctx = LambdaContext()
    ctx._function_name = "admin-api-local"
    ctx._memory_limit_in_mb = 512
    ctx._invoked_function_arn = (
        "arn:aws:lambda:ap-northeast-2:123456789012:function:admin-api-local"
    )
    ctx._aws_request_id = "5f8e9c1b-0000-4000-8000-000000000000"
    return ctx


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"usage: {Path(argv[0]).name} <event.json>", file=sys.stderr)
        return 2

    event_path = Path(argv[1])
    if not event_path.is_file():
        print(f"Event file not found: {event_path}", file=sys.stderr)
        return 2

    event: dict[str, Any] = json.loads(event_path.read_text(encoding="utf-8"))
    response = lambda_handler(event, build_context())

    print(json.dumps(response, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
