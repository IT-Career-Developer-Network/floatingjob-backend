# floatingjob

uv 워크스페이스 기반 Python 모노레포입니다.

각 멤버가 무엇을 담당하는지와, 코드에 다 드러나지 않는 제약과 설계 배경은 [docs/README.md](docs/README.md)에 문서별로 정리되어 있습니다.

## 필수 도구

| 도구 | 용도 | 설치 |
|---|---|---|
| [uv](https://docs.astral.sh/uv/) | 의존성 관리, 가상환경, 실행 | [공식 설치 문서](https://docs.astral.sh/uv/getting-started/installation/) |
| Docker | api 로컬 서버가 Lambda 컨테이너를 실행 | Docker Desktop 등 |
| [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html) | api 로컬 서버 (`sam local`) | AWS 공식 설치 관리자 사용 (macOS: pkg, Windows: MSI). 왼쪽 링크의 설치 문서 참조 |
| VS Code | 권장 에디터. 설정이 `.vscode/`에 커밋되어 있음 | - |

Python은 따로 설치할 필요 없습니다. `.python-version`에 적힌 버전을 uv가 자동으로 받아 옵니다.

## 최초 설정

```sh
uv sync
```

`uv sync`가 워크스페이스 루트에 `.venv`를 만들고 전체 멤버와 dev 도구를 설치합니다.

### VS Code

1. 확장 설치: Python(`ms-python.python`), Ruff(`charliermarsh.ruff`), Mypy Type Checker(`ms-python.mypy-type-checker`)
2. 인터프리터:
   - macOS / Linux: `.vscode/settings.json`의 기본값이 `.venv`를 가리키므로 할 일이 없습니다.
   - Windows: 기본값 경로가 macOS / Linux 기준이라 해석되지 않으므로, 최초 1회 명령 팔레트에서 "Python: Select Interpreter"를 실행해 `.venv\Scripts\python.exe`를 선택합니다. 선택은 머신별로 저장되므로 `settings.json`을 고칠 필요는 없습니다.

포맷(저장 시 ruff), 린트, mypy, Test Explorer 설정은 모두 `.vscode/settings.json`에 들어 있어 별도 설정이 필요 없습니다.

### 구성 확인

```sh
uv run pytest
```

전체 테스트가 통과하면 환경 구성이 끝난 것입니다.

## 일상 명령

모두 저장소 루트에서 실행합니다.

```sh
uv run pytest          # 전체 테스트 + 커버리지
uv run ruff format .   # 포맷
uv run ruff check .    # 린트
uv run mypy            # 타입 검사 (strict)
uv sync                # pull 후 의존성 변경 반영
```

의존성은 pyproject.toml을 직접 고치지 말고 uv CLI로 관리합니다. 특정 멤버에 추가할 때는 `--package`를 씁니다.

```sh
uv add --package api <패키지>    # api 앱에 런타임 의존성 추가
uv add --dev <패키지>            # 워크스페이스 공용 dev 도구 추가
```

## 새 워크스페이스 멤버 추가

`apps/*`와 `packages/*`는 멤버로 자동 인식되고 ruff, pytest, coverage 설정도 glob이라 손댈 곳이 없습니다. 루트 `pyproject.toml`에서 mypy 설정만 수동입니다.

- `mypy_path`에 새 멤버의 `src`를 추가합니다. 빠뜨리면 mypy가 그 패키지를 모듈 검색 경로에 올리지 못해, 다른 멤버에서의 import가 해석되지 않습니다.
- `packages/*`에 첫 테스트를 만들었다면 `files`에 `packages/*/tests/**/*.py`를 추가합니다. 매칭이 0건인 패턴은 mypy가 건너뛰지 않고 패턴 문자열 자체를 파일 이름으로 취급해 Duplicate module 에러를 내므로, 미리 넣어둘 수 없습니다.

## 로컬 서버

일반 사용자용 `api`와 admin용 `admin-api`는 각각 별도의 Lambda와 HTTP API입니다. 명령도 따로이고 포트가 달라 동시에 띄울 수 있습니다.

```sh
uv run --package api api-dev          # http://127.0.0.1:8000
uv run --package admin-api admin-dev  # http://127.0.0.1:8001
```

- 확인: `curl http://127.0.0.1:8000/health`, `curl http://127.0.0.1:8001/health`
- 명령 이름에 앱 이름이 들어가는 것은 워크스페이스 멤버가 `.venv/bin`을 공유하기 때문입니다. 둘 다 `dev`로 두면 한쪽이 다른 쪽을 덮어씁니다.

## 디버깅 (VS Code)

`.vscode/launch.json`에 구성이 준비되어 있습니다.

- `api: Lambda 핸들러 (열린 event 파일)` / `admin-api: Lambda 핸들러 (열린 event 파일)`: 해당 앱의 `handler.py`에 중단점을 걸고, 그 앱 `events/`의 이벤트 JSON을 편집기에서 연 상태로 F5. 열려 있는 파일을 이벤트로 사용해 핸들러를 직접 호출합니다.
- `pytest: 현재 파일` / `pytest: 전체`: 테스트를 디버거로 실행합니다. Test Explorer에서도 같은 설정으로 디버그할 수 있습니다.
