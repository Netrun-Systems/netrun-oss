"""Run scripts/test_all_packages.py against throwaway packages in tmp_path."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "test_all_packages.py"

PASSING = "def test_ok():\n    pass\n"
FAILING = "def test_bad():\n    assert 1 == 2\n"


def make_package(packages, name, tests=None, config="", module="", src_layout=False):
    """`tests` maps file names under tests/ to contents; None means no tests/."""
    package = packages / name
    package.mkdir(parents=True)
    (package / "pyproject.toml").write_text(
        f'[project]\nname = "{name}"\nversion = "0"\n\n[tool.pytest.ini_options]\n'
        f'testpaths = ["tests"]\n{config}\n', encoding="utf-8")
    if module:
        code = package / ("src/netrun" if src_layout else "netrun") / name
        code.mkdir(parents=True)
        (code / "__init__.py").write_text(module, encoding="utf-8")
    if tests is not None:
        (package / "tests").mkdir()
        for file_name, text in tests.items():
            (package / "tests" / file_name).write_text(text, encoding="utf-8")
    return package


def run(packages, *args, **extra_env):
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--packages-dir", str(packages), *args],
        capture_output=True, env={**os.environ, **extra_env}, timeout=300,
    )
    output = (done.stdout + done.stderr).decode("ascii")  # raises if not plain ASCII
    return done.returncode, output


def line_for(output, name):
    lines = [ln for ln in output.splitlines() if re.match(re.escape(name) + r"\s{2,}", ln)]
    assert len(lines) == 1, f"expected one line for {name} in:\n{output}"
    return lines[0]


def files_under(directory):
    return {p.relative_to(directory): p.read_bytes() for p in directory.rglob("*") if p.is_file()}


def assert_status(packages, name, status, code, *args, **extra_env):
    actual, output = run(packages, *args, **extra_env)
    line = line_for(output, name)
    assert line[len(name):].strip().startswith(status), line
    assert actual == code, output
    return line


def test_passing_package(tmp_path):
    make_package(tmp_path, "good", {"test_a.py": PASSING})
    line = assert_status(tmp_path, "good", "PASS", 0)
    assert "1 passed" in line and "0 failed" in line and "0 skipped" in line


def test_failing_test(tmp_path):
    make_package(tmp_path, "bad", {"test_a.py": PASSING + FAILING})
    line = assert_status(tmp_path, "bad", "FAIL", 1)
    assert "1 passed" in line and "1 failed" in line and "test_bad" in line


@pytest.mark.parametrize("file_name", ["test_a.py", "conftest.py"])
def test_missing_module_is_named(tmp_path, file_name):
    make_package(tmp_path, "needy", {"test_b.py": PASSING, file_name: "import no_such_lib.part\n"})
    line = assert_status(tmp_path, "needy", "COULD NOT RUN", 1)
    assert "missing module: no_such_lib" in line


def test_missing_module_of_the_package_itself_is_a_failure(tmp_path):
    make_package(tmp_path, "own", {"test_a.py": "import netrun.own.gone\n"}, module="x = 1\n")
    assert_status(tmp_path, "own", "FAIL", 1)


def test_real_collection_error_is_not_hidden_by_a_missing_module(tmp_path):
    make_package(tmp_path, "both", {"test_a.py": "import no_such_lib\n", "test_b.py": "1 / 0\n"})
    line = assert_status(tmp_path, "both", "FAIL", 1)
    assert "2 error" in line


def test_package_without_tests_does_not_fail_the_run(tmp_path):
    make_package(tmp_path, "bare")
    assert_status(tmp_path, "bare", "NO TESTS", 0)


def test_nothing_collected_is_a_failure(tmp_path):
    make_package(tmp_path, "empty", {"helper.py": "x = 1\n"})
    line = assert_status(tmp_path, "empty", "FAIL", 1)
    assert "collected nothing" in line


def test_everything_skipped_is_not_a_pass(tmp_path):
    make_package(tmp_path, "idle", {
        "test_a.py": "import pytest\n\n@pytest.mark.skip\ndef test_x():\n    pass\n"})
    line = assert_status(tmp_path, "idle", "COULD NOT RUN", 1)
    assert "1 skipped" in line


def test_timeout_kills_the_suite(tmp_path):
    make_package(tmp_path, "slow", {"test_a.py": "import time\n\ndef test_x():\n    time.sleep(120)\n"})
    line = assert_status(tmp_path, "slow", "COULD NOT RUN", 1, "--timeout", "3")
    assert "timeout after 3 s" in line
    assert float(re.search(r"([\d.]+) s  timeout", line).group(1)) < 60


def test_missed_coverage_gate_fails_although_pytest_exits_zero(tmp_path):
    # Prints what pytest-cov prints when the total rounds up to the gate.
    conftest = (
        "def pytest_terminal_summary(terminalreporter):\n"
        "    terminalreporter.write_line('FAIL Required test coverage of 90% not reached. "
        "Total coverage: 89.87%')\n")
    package = make_package(tmp_path, "gate", {"conftest.py": conftest, "test_a.py": PASSING})
    plain = subprocess.run([sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider"],
                           cwd=package, capture_output=True)
    assert plain.returncode == 0

    line = assert_status(tmp_path, "gate", "FAIL", 1)
    assert "89.87%" in line


def test_missed_coverage_gate_with_real_pytest_cov(tmp_path):
    pytest.importorskip("pytest_cov")
    # 899 of 999 statements run: 89.99%, which rounds up to the 90% gate.
    body = ("def f(x):\n    if x:\n" + "        x += 1\n" * 100
            + "    x += 1\n" * 896 + "    return x\n")
    make_package(tmp_path, "cov", {"test_a.py": "from netrun.cov import f\n\ndef test_x():\n    f(0)\n"},
                 config='addopts = ["--cov=netrun.cov", "--cov-fail-under=90", "--cov-report=html"]',
                 module=body)
    line = assert_status(tmp_path, "cov", "FAIL", 1)
    assert "Required test coverage of 90% not reached" in line


def test_every_package_is_listed_and_totals_add_up(tmp_path):
    make_package(tmp_path, "a-good", {"test_a.py": PASSING})
    make_package(tmp_path, "b-bad", {"test_a.py": FAILING})
    make_package(tmp_path, "c-needy", {"test_a.py": "import no_such_lib\n"})
    make_package(tmp_path, "d-bare")
    (tmp_path / "e-js").mkdir()
    (tmp_path / "e-js" / "package.json").write_text("{}", encoding="utf-8")
    (tmp_path / "f-not-a-package").mkdir()

    code, output = run(tmp_path)

    assert code == 1
    for name in ("a-good", "b-bad", "c-needy", "d-bare", "e-js"):
        line_for(output, name)
    assert "f-not-a-package" not in output
    assert "5 discovered" in output
    assert "5 tested or checked = 1 PASS + 1 FAIL + 1 COULD NOT RUN + 2 NO TESTS" in output
    assert sys.executable in output


def test_js_test_script_is_not_reported_as_no_tests(tmp_path):
    (tmp_path / "js").mkdir()
    (tmp_path / "js" / "package.json").write_text('{"scripts": {"test": "vitest"}}', encoding="utf-8")
    assert_status(tmp_path, "js", "COULD NOT RUN", 1)


def test_filter_names_what_it_left_out(tmp_path):
    make_package(tmp_path, "good", {"test_a.py": PASSING})
    make_package(tmp_path, "bad", {"test_a.py": FAILING})
    code, output = run(tmp_path, "good")
    assert code == 0
    assert "Left out by the filter (1 of 2): bad" in output
    assert run(tmp_path, "typo")[0] == 2


@pytest.mark.parametrize("src_layout", [False, True])
def test_code_under_test_comes_from_the_tree_not_from_pythonpath(tmp_path, src_layout):
    other = make_package(tmp_path / "other", "mine", module="where = 'elsewhere'\n")
    packages = tmp_path / "packages"
    make_package(packages, "mine", {
        "test_a.py": "from netrun.mine import where\n\ndef test_x():\n    assert where == 'tree'\n"},
        module="where = 'tree'\n", src_layout=src_layout)
    assert_status(packages, "mine", "PASS", 0, PYTHONPATH=str(other))


def test_code_resolving_outside_the_tree_is_reported(tmp_path):
    # sitecustomize stands in for an installed copy that shadows the checkout.
    packages = tmp_path / "packages"
    package = make_package(packages, "mine", {"test_a.py": PASSING}, module="x = 1\n")
    elsewhere = make_package(tmp_path / "other", "mine", module="x = 2\n")
    (package / "sitecustomize.py").write_text(
        f"import sys\nsys.path.insert(0, {str(elsewhere)!r})\n"
        "import netrun.mine\n", encoding="utf-8")
    line = assert_status(packages, "mine", "COULD NOT RUN", 1)
    assert "resolves outside the tree under test" in line


def test_leftover_directory_that_cannot_be_imported_is_ignored(tmp_path):
    package = make_package(tmp_path, "mine", {"test_a.py": PASSING}, module="x = 1\n")
    (package / "netrun_mine.bak").mkdir()
    (package / "netrun_mine.bak" / "__init__.py").write_text("", encoding="utf-8")
    assert_status(tmp_path, "mine", "PASS", 0)


def test_checkout_is_left_untouched(tmp_path):
    pytest.importorskip("pytest_cov")
    make_package(tmp_path, "tidy", {
        "test_a.py": "import netrun.tidy\n\ndef test_x():\n    open('litter.txt', 'w').close()\n"},
        config='addopts = ["--cov=netrun.tidy", "--cov-report=html", "--cov-report=xml"]',
        module="x = 1\n")
    before = files_under(tmp_path)
    assert_status(tmp_path, "tidy", "PASS", 0)
    assert files_under(tmp_path) == before


def test_each_package_gets_its_own_temp_directory(tmp_path):
    text = ("import tempfile\n\ndef test_x(tmp_path):\n"
            "    assert 'test-all-packages-' in tempfile.gettempdir()\n"
            "    assert {name!r} in tempfile.gettempdir()\n"
            "    assert {name!r} in str(tmp_path)\n")
    for name in ("one", "two"):
        make_package(tmp_path, name, {"test_a.py": text.format(name=name)})
    assert_status(tmp_path, "one", "PASS", 0)
    assert_status(tmp_path, "two", "PASS", 0)


def test_non_ascii_child_output_and_caller_options(tmp_path):
    make_package(tmp_path, "uni", {
        "test_a.py": "def test_x():\n    print('\\u2713')\n    assert False, '\\u2713'\n"})
    assert_status(tmp_path, "uni", "FAIL", 1, PYTEST_ADDOPTS="-k nothing_matches")


def test_files_outside_tests_are_listed_not_run(tmp_path):
    package = make_package(tmp_path, "good", {"test_a.py": PASSING})
    (package / "test_live.py").write_text("raise SystemExit('must not run')\n", encoding="utf-8")
    code, output = run(tmp_path)
    assert code == 0
    assert "  good/test_live.py" in output
    assert "good/tests/test_a.py" not in output


@pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib needs Python 3.11")
def test_print_requirements_skips_netrun_packages(tmp_path):
    for name, tests in (("good", {"test_a.py": PASSING}), ("bare", None)):
        package = make_package(tmp_path, name, tests)
        (package / "pyproject.toml").write_text(
            f'[project]\ndependencies = ["netrun-core>=2.0.0", "lib-{name}>=1"]\n'
            '[project.optional-dependencies]\ndev = ["pytest"]\nextra = ["huge"]\n', encoding="utf-8")
    code, output = run(tmp_path, "--print-requirements")
    assert code == 0
    assert output.split() == ["lib-good>=1", "pytest"]


def test_help_states_the_no_tests_choice():
    done = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True)
    assert done.returncode == 0
    assert "NO TESTS is printed and counted but does not fail the run" in done.stdout
    assert "--print-requirements" in done.stdout
