"""로컬 개발 서버 실행기: uv run --package admin-api admin-dev

.deps 레이어를 최신으로 만든 뒤 sam local start-api를 실행합니다.
추가 인자는 sam에 그대로 전달됩니다. 구조와 갱신 규칙은 docs/conventions.md 참조.

api의 dev.py와 같은 구조이며, 앱 디렉터리/패키지 이름/포트/env-vars 파일만 다릅니다.
"""

import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

# src/admin_api/dev.py 기준으로 리포지토리 루트를 찾습니다.
REPO_ROOT = Path(__file__).resolve().parents[4]
API_DIR = REPO_ROOT / "apps" / "admin-api"
DEPS_DIR = API_DIR / ".deps"
REQUIREMENTS = DEPS_DIR / "requirements.txt"
PYTHON_TARGET = DEPS_DIR / "python"
PACKAGES_MANIFEST = DEPS_DIR / "packages-manifest.json"
LAYER_PLATFORM = DEPS_DIR / "layer-platform"
LOCKFILE = REPO_ROOT / "uv.lock"
PACKAGES_DIR = REPO_ROOT / "packages"

# platform.machine()이 아키텍처마다 다른 이름을 내므로 Lambda 이름으로 정규화합니다.
_LAMBDA_ARCHITECTURES = {
    "arm64": "arm64",
    "aarch64": "arm64",
    "x86_64": "x86_64",
    "amd64": "x86_64",
}


def _host_architecture() -> str:
    """호스트에 대응하는 Lambda 아키텍처 이름."""
    machine = platform.machine().lower()
    architecture = _LAMBDA_ARCHITECTURES.get(machine)
    if architecture is None:
        print(
            f"Unsupported host architecture: {platform.machine()}. "
            "sam local can emulate arm64 and x86_64 only.",
            file=sys.stderr,
        )
        raise SystemExit(1)
    return architecture


def _wheel_platform(architecture: str) -> str:
    """레이어를 만들 uv --python-platform 값 (배경은 docs/decisions/0007)."""
    prefix = "aarch64" if architecture == "arm64" else "x86_64"
    return f"{prefix}-manylinux_2_34"


def _deps_stale(wheel_platform: str) -> str | None:
    """서드파티 레이어를 다시 만들어야 하면 그 이유를, 최신이면 None을 반환합니다."""
    if not PYTHON_TARGET.is_dir() or not REQUIREMENTS.is_file():
        return "no existing layer"
    if not LAYER_PLATFORM.is_file():
        return "layer platform unknown"
    if LAYER_PLATFORM.read_text(encoding="utf-8").strip() != wheel_platform:
        return f"host platform is now {wheel_platform}"
    if LOCKFILE.stat().st_mtime > REQUIREMENTS.stat().st_mtime:
        return "uv.lock changed"
    return None


def _packages_snapshot() -> dict[str, int]:
    """packages/*/src 아래 파일의 상대 경로 -> mtime(ns) 스냅샷."""
    snapshot: dict[str, int] = {}
    for path in PACKAGES_DIR.glob("*/src/**/*"):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        snapshot[str(path.relative_to(PACKAGES_DIR))] = path.stat().st_mtime_ns
    return snapshot


def _packages_stale(snapshot: dict[str, int]) -> bool:
    """워크스페이스 패키지 복사본이 manifest와 다르면 True (삭제/이름 변경 포함)."""
    if not PACKAGES_MANIFEST.is_file():
        return True
    try:
        recorded: object = json.loads(PACKAGES_MANIFEST.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return True
    return recorded != snapshot


def _rebuild_deps(reason: str, wheel_platform: str) -> None:
    print(f"Rebuilding the .deps dependency layer for {wheel_platform} ({reason})...")
    DEPS_DIR.mkdir(exist_ok=True)
    if PYTHON_TARGET.exists():
        # 삭제된 패키지가 남지 않도록 비우고 시작합니다
        # (docs/decisions/0009-requirements-txt-commit-after-install.md).
        shutil.rmtree(PYTHON_TARGET)
    # 설치가 성공한 뒤에만 제자리로 옮깁니다
    # (docs/decisions/0009-requirements-txt-commit-after-install.md).
    tmp_requirements = DEPS_DIR / "requirements.txt.tmp"
    subprocess.run(
        [
            "uv",
            "export",
            "--package",
            "admin-api",
            "--frozen",
            "--no-emit-workspace",
            "--no-dev",
            "--no-editable",
            "-o",
            str(tmp_requirements),
        ],
        check=True,
        cwd=REPO_ROOT,
    )
    subprocess.run(
        [
            "uv",
            "pip",
            "install",
            "-r",
            str(tmp_requirements),
            "--target",
            str(PYTHON_TARGET),
            "--python-version",
            "3.14",
            "--python-platform",
            wheel_platform,
        ],
        check=True,
        cwd=REPO_ROOT,
    )
    tmp_requirements.replace(REQUIREMENTS)
    # 무엇으로 만든 레이어인지 남겨야 아키텍처가 바뀐 것을 다음 실행이 알아챕니다.
    LAYER_PLATFORM.write_text(wheel_platform, encoding="utf-8")


def _previous_layer_modules() -> set[str]:
    """직전 manifest에 기록된 최상위 모듈 이름들 (키 형식: pkg/src/<이름>/...)."""
    if not PACKAGES_MANIFEST.is_file():
        return set()
    try:
        recorded: object = json.loads(PACKAGES_MANIFEST.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return set()
    if not isinstance(recorded, dict):
        return set()
    names: set[str] = set()
    for key in recorded:
        parts = Path(str(key)).parts
        if len(parts) >= 3:
            names.add(parts[2])
    return names


def _remove_layer_entry(dest: Path) -> None:
    if dest.is_dir():
        shutil.rmtree(dest)
    elif dest.exists():
        dest.unlink()


def _copy_workspace_packages(snapshot: dict[str, int]) -> None:
    """packages/*/src의 공유 패키지를 레이어에 복사하고 스냅샷을 기록합니다."""
    entries = [path for path in PACKAGES_DIR.glob("*/src/*") if path.name != "__pycache__"]
    # 이름 변경/삭제로 사라진 모듈은 레이어 복사본도 치웁니다.
    current_names = {path.name for path in entries}
    for name in _previous_layer_modules() - current_names:
        _remove_layer_entry(PYTHON_TARGET / name)
    for src_pkg in entries:
        dest = PYTHON_TARGET / src_pkg.name
        _remove_layer_entry(dest)
        if src_pkg.is_dir():
            shutil.copytree(src_pkg, dest, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy2(src_pkg, dest)
    PACKAGES_MANIFEST.write_text(json.dumps(snapshot), encoding="utf-8")


def _parse_env_file(path: Path) -> dict[str, str]:
    """단순 KEY=VALUE 형식의 .env 파서 (규칙은 docs/decisions/0010-minimal-env-parser.md 참조)."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        # 셸에서 복사한 "export KEY=VALUE" 형식도 받아들입니다.
        key = key.strip().removeprefix("export ").strip()
        value = value.strip()
        if value and value[0] in "'\"":
            # 닫는 따옴표까지가 값이고, 그 뒤(인라인 주석 등)는 버립니다.
            closing = value.find(value[0], 1)
            if closing != -1:
                value = value[1:closing]
        else:
            # 따옴표 없는 값에서는 공백 뒤의 #부터 인라인 주석으로 봅니다.
            comment = re.search(r"\s#", value)
            if comment:
                value = value[: comment.start()].rstrip()
        values[key] = value
    return values


def _env_vars_args() -> list[str]:
    """apps/admin-api/.env를 sam local --env-vars 형식 파일로 변환합니다."""
    values = _parse_env_file(API_DIR / ".env")
    if not values:
        return []
    # api의 dev와 동시에 띄울 수 있어야 하므로 파일 이름을 앱별로 나눕니다.
    env_file = REPO_ROOT / ".aws-sam" / "env-vars.admin.local.json"
    env_file.parent.mkdir(exist_ok=True)
    env_file.write_text(json.dumps({"AdminApiFunction": values}), encoding="utf-8")
    return ["--env-vars", str(env_file)]


def main() -> None:
    architecture = _host_architecture()
    wheel_platform = _wheel_platform(architecture)
    rebuild_reason = _deps_stale(wheel_platform)
    if rebuild_reason is not None:
        _rebuild_deps(rebuild_reason, wheel_platform)
    packages_snapshot = _packages_snapshot()
    layer_changed = rebuild_reason is not None or _packages_stale(packages_snapshot)
    if layer_changed:
        _copy_workspace_packages(packages_snapshot)

    print(
        "Note: edits under apps/admin-api/src apply live; "
        "edits under packages/ need a dev server restart."
    )

    args = [
        "sam",
        "local",
        "start-api",
        "--template",
        str(API_DIR / "template.local.yaml"),
        # api의 dev가 8000을 쓰므로 둘을 동시에 띄울 수 있도록 8001을 씁니다.
        "--port",
        "8001",
        "--warm-containers",
        "lazy",
        # 템플릿에 기본값이 없습니다. 아키텍처를 정하는 곳은 여기 하나입니다.
        "--parameter-overrides",
        f"FunctionArchitecture={architecture}",
    ]
    if layer_changed:
        args.append("--force-image-build")
    args.extend(_env_vars_args())
    args.extend(sys.argv[1:])

    os.chdir(REPO_ROOT)
    try:
        # 프로세스를 sam으로 교체해 Ctrl+C 등 시그널이 그대로 전달되게 합니다.
        os.execvp(args[0], args)
    except FileNotFoundError:
        print(
            "sam CLI not found. See the required tools section in the README.",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
