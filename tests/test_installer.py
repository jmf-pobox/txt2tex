"""Exercise install.sh with only temporary commands on PATH."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform == "win32" or not Path("/bin/sh").is_file(),
    reason="The macOS/Linux installer requires /bin/sh",
)

INSTALLER = Path(__file__).resolve().parents[1] / "install.sh"


def _command(path: Path, body: str) -> None:
    path.write_text(f"#!/bin/sh\nset -eu\n{body}\n")
    path.chmod(0o700)


def _python(path: Path, minor: int) -> None:
    # Run the installer's actual version check, but never forward -m pip.
    _command(
        path,
        '[ "$1" = -c ] || exit 1\n'
        f'exec "$RUNNER" -IS -c "import sys; sys.version_info = (3, {minor})\n$2"',
    )


def _run(home: Path, **extra_env: str) -> subprocess.CompletedProcess[str]:
    _python(home / "bin/python3", 12)
    return subprocess.run(  # noqa: S603 - local installer with isolated PATH
        ["/bin/sh", INSTALLER],
        cwd=home,
        env={
            "HOME": str(home),
            "PATH": str(home / "bin"),
            "RUNNER": sys.executable,
            **extra_env,
        },
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def home(tmp_path: Path) -> Path:
    (tmp_path / "bin").mkdir()
    return tmp_path


def test_rejects_python_312_alone(home: Path) -> None:
    result = _run(home)
    assert result.returncode == 1
    assert "Python 3.13+ not found" in result.stdout


@pytest.mark.parametrize("location", ["bin", "managed"])
def test_uv_selects_python_313_over_default_312(home: Path, location: str) -> None:
    python = home / location / "python3.13"
    python.parent.mkdir(exist_ok=True)
    _python(python, 13)
    _command(
        home / "bin/uv",
        'echo "$*" >> "$HOME/calls"\n'
        'if [ "$1" = python ]; then echo "$HOME/managed/python3.13"; fi',
    )
    result = _run(home)
    assert result.returncode == 0, result.stdout + result.stderr
    expected = [f"tool install --python {python} --upgrade txt2tex"]
    if location == "managed":
        expected.insert(0, "python find --managed-python --no-project >=3.13")
    assert (home / "calls").read_text().splitlines() == expected


@pytest.mark.parametrize(
    ("state", "action"),
    [
        ("absent", "install"),
        ("missing-python", "reinstall"),
        ("missing-txt2tex", "reinstall"),
        ("working", "upgrade"),
        ("working-only", "upgrade"),
    ],
)
def test_pipx_uses_reported_venvs_directory(
    home: Path, state: str, action: str
) -> None:
    python = home / "bin/python3.13"
    if state != "working-only":
        _python(python, 13)
    venv = home / "custom venvs/txt2tex"
    expected = f"{action} --python {python} txt2tex"
    if state != "absent":
        (venv / "bin").mkdir(parents=True)
    if state in {"missing-txt2tex", "working", "working-only"}:
        _python(venv / "bin/python", 13)
    if state in {"working", "working-only"}:
        _command(venv / "bin/txt2tex", '[ "$*" = --version ] && echo "txt2tex 1.0"')
        expected = "upgrade txt2tex"
    _command(
        home / "bin/pipx",
        'echo "$*" >> "$HOME/calls"\n'
        'if [ "$1" = environment ]; then echo "$HOME/custom venvs"; fi',
    )
    result = _run(home)
    assert result.returncode == 0, result.stdout + result.stderr
    assert (home / "calls").read_text().splitlines() == [
        "environment --value PIPX_LOCAL_VENVS",
        expected,
    ]


@pytest.mark.parametrize(
    ("status", "action"), [(2, "install"), (2, "reinstall"), (0, "reinstall")]
)
def test_pipx_without_venvs_report(home: Path, status: int, action: str) -> None:
    python = home / "bin/python3.13"
    _python(python, 13)
    _command(
        home / "bin/pipx",
        'echo "$*" >> "$HOME/calls"\n'
        f'if [ "$1" = environment ]; then exit {status}; fi',
    )
    env: dict[str, str] = {}
    if action == "reinstall":
        pipx_home = home / "legacy pipx"
        (pipx_home / "venvs/txt2tex").mkdir(parents=True)
        env["PIPX_HOME"] = str(pipx_home)
    result = _run(home, **env)
    assert result.returncode == 0, result.stdout + result.stderr
    assert (home / "calls").read_text().splitlines() == [
        "environment --value PIPX_LOCAL_VENVS",
        f"{action} --python {python} txt2tex",
    ]
