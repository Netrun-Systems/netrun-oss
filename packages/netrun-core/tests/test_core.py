"""Tests for the netrun-core namespace foundation."""

import re
import subprocess
import sys
from pathlib import Path

import netrun

PACKAGE_ROOT = Path(__file__).resolve().parent.parent


def pyproject_version():
    text = (PACKAGE_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, re.MULTILINE)
    assert match is not None, "No version found in pyproject.toml"
    return match.group(1)


def test_imported_from_this_tree():
    assert Path(netrun.__file__).resolve().parent == PACKAGE_ROOT / "netrun"


def test_version_matches_pyproject():
    assert netrun.__version__ == pyproject_version()


def test_metadata_attributes():
    assert netrun.__author__ == "Netrun Systems"
    assert netrun.__email__ == "dev@netrunsystems.com"
    assert "Netrun Systems" in netrun.__doc__


def test_sibling_namespace_package_imports_alongside(tmp_path):
    # A sibling distribution such as netrun-errors ships netrun/<name>/ with no
    # netrun/__init__.py of its own (PEP 420). core's extend_path must pick it up.
    sibling = tmp_path / "netrun" / "sibling_probe"
    sibling.mkdir(parents=True)
    (sibling / "__init__.py").write_text("VALUE = 42\n", encoding="utf-8")

    code = (
        "import sys; sys.path[:0] = sys.argv[1:3]; "
        "import netrun, netrun.sibling_probe; "
        "print(netrun.__file__); print(netrun.sibling_probe.VALUE)"
    )
    done = subprocess.run(
        [sys.executable, "-B", "-c", code, str(PACKAGE_ROOT), str(tmp_path)],
        capture_output=True, text=True, timeout=60,
    )
    assert done.returncode == 0, done.stderr
    core_file, value = done.stdout.split()
    assert Path(core_file).resolve().parent == PACKAGE_ROOT / "netrun"
    assert value == "42"
