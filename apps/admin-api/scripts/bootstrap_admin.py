"""최초 관리자 생성 스크립트. 관리자가 0명일 때 한 번만 실행합니다.

API 엔드포인트로 만들지 않는 이유: 공개된 "최초 관리자 생성" 경로는 그 자체로
보안 구멍입니다. 인프라 접근 권한이 있는 사람만 실행할 수 있게 CLI로 둡니다.

    uv run --package admin-api python scripts/bootstrap_admin.py
"""

import os
import sys

from sqlalchemy import select

from admin_api.auth.security import hash_password
from database.entities.admin import Admin
from database.session import session_scope


def main() -> int:
    email = os.environ.get("ADMIN_BOOTSTRAP_EMAIL")
    password = os.environ.get("ADMIN_BOOTSTRAP_PASSWORD")
    if not email or not password:
        print(
            "ADMIN_BOOTSTRAP_EMAIL, ADMIN_BOOTSTRAP_PASSWORD 환경변수가 필요합니다.",
            file=sys.stderr,
        )
        return 2

    with session_scope() as session:
        existing = session.scalar(select(Admin).limit(1))
        if existing is not None:
            print(
                "이미 관리자가 존재합니다. 부트스트랩은 최초 1회만 실행합니다.",
                file=sys.stderr,
            )
            return 1

        session.add(Admin(email=email, password_hash=hash_password(password)))

    print(f"관리자 계정을 생성했습니다: {email}")
    print("TOTP는 이 계정으로 로그인한 뒤 직접 등록하세요.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
