#!/usr/bin/env python3
"""Test every package under packages/ and report one line per package.

    python scripts/test_all_packages.py

Packages are discovered from disk (a directory holding pyproject.toml or
package.json). Each one is copied to a temporary directory and its pytest suite
runs there in its own process, so coverage reports and bytecode never reach the
checkout. Only the standard library is needed by this script itself.

Statuses:
  PASS           the suite ran, something passed, nothing failed, and any
                 coverage gate was met
  FAIL           a test or collection error, a missed coverage gate, or a
                 tests/ directory from which pytest collected nothing
  COULD NOT RUN  a missing module (named), a timeout, every test skipped, or
                 netrun.* code resolving outside the tree under test
  NO TESTS       the package has no tests/ directory

Exit code: 0 when there is no FAIL and no COULD NOT RUN, otherwise 1; 2 for a
usage error. NO TESTS is printed and counted but does not fail the run.

Preparing an interpreter (needs Python 3.11+). Nothing is ever installed by
this script; --print-requirements lists the third-party requirements (runtime
plus the dev, test and azure extras) of every package that has tests. netrun-*
requirements are left out because the code under test comes from this checkout.

  Windows:
    python -m venv C:\\path\\to\\venv
    python scripts/test_all_packages.py --print-requirements > C:\\path\\to\\reqs.txt
    C:\\path\\to\\venv\\Scripts\\python -m pip install -r C:\\path\\to\\reqs.txt
    C:\\path\\to\\venv\\Scripts\\python scripts/test_all_packages.py

  Linux / macOS:
    python3 -m venv /path/to/venv
    python3 scripts/test_all_packages.py --print-requirements > /path/to/reqs.txt
    /path/to/venv/bin/python -m pip install -r /path/to/reqs.txt
    /path/to/venv/bin/python scripts/test_all_packages.py
"""

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path

PASS = "PASS"
FAIL = "FAIL"
COULD_NOT_RUN = "COULD NOT RUN"
NO_TESTS = "NO TESTS"
STATUSES = (PASS, FAIL, COULD_NOT_RUN, NO_TESTS)

DEFAULT_PACKAGES_DIR = Path(__file__).resolve().parent.parent / "packages"
PROBE_TIMEOUT = 120

# Generated or vendored directories: not source, so neither copied nor searched.
GENERATED_DIRS = (
    "__pycache__", ".git", ".venv", "venv", "node_modules", "dist", "build",
    "site", "htmlcov", ".pytest_cache", ".mypy_cache", ".ruff_cache",
)
GENERATED_FILES = ("*.pyc", ".coverage", ".coverage.*", "coverage.xml")

# "azure" because netrun-auth's tests import msal, which its dev extra omits.
# Not every extra: the rest pull in torch and make pip backtrack for minutes.
TEST_EXTRAS = ("dev", "test", "tests", "testing", "azure")

# Runs in the child interpreter: where does each module name resolve?
PROBE = """
import importlib.util, json, sys
found = {}
for name in sys.argv[1:]:
    try:
        spec = importlib.util.find_spec(name)
    except ImportError:
        spec = None
    if spec is None:
        found[name] = None
    else:
        found[name] = spec.origin or list(spec.submodule_search_locations)[0]
print(json.dumps(found))
"""

COVERAGE_GATE_RE = re.compile(r"^.*FAIL Required test coverage of .*$", re.MULTILINE)
SUMMARY_RE = re.compile(r"^=*\s*(\S.*) in [\d.]+s(?: \([\d:]+\))?\s*=*\s*$", re.MULTILINE)
COUNT_RE = re.compile(r"(\d+) (passed|failed|skipped|error|xfailed|xpassed|deselected)")
NO_MODULE_RE = re.compile(r"No module named '([^']+)'")

_running = set()


@dataclass
class Result:
    name: str
    status: str
    detail: str = ""
    counts: dict = field(default_factory=dict)
    seconds: float = 0.0


def say(text=""):
    """Print plain ASCII: Windows consoles often cannot encode anything else."""
    print(text.encode("ascii", "backslashreplace").decode("ascii"), flush=True)


def discover(packages_dir):
    return sorted(
        path for path in packages_dir.iterdir()
        if (path / "pyproject.toml").is_file() or (path / "package.json").is_file()
    )


def source_root(package):
    src = package / "src"
    return src if (src / "netrun").is_dir() else package


def owned_modules(package):
    """Importable netrun names that this package itself provides."""
    root = source_root(package)
    inner = [p.parent.name for p in (root / "netrun").glob("*/__init__.py")]
    inner += [p.stem for p in (root / "netrun").glob("*.py") if p.stem != "__init__"]
    legacy = [p.parent.name for p in root.glob("netrun_*/__init__.py")]
    # isidentifier() skips leftovers such as netrun_errors.bak, which cannot be imported.
    return sorted(["netrun." + name for name in inner if name.isidentifier()]
                  + [name for name in legacy if name.isidentifier()])


def unrun_test_files(packages_dir):
    """Test files that no package's tests/ directory contains."""
    found = []
    for current, dirs, files in os.walk(packages_dir):
        here = Path(current)
        dirs[:] = sorted(d for d in dirs if d not in GENERATED_DIRS)
        if here.parent == packages_dir and here in discover(packages_dir):
            dirs[:] = [d for d in dirs if d != "tests"]
        found += [
            (here / name).relative_to(packages_dir).as_posix()
            for name in sorted(files)
            if name.endswith(".py") and (name.startswith("test_") or name.endswith("_test.py"))
        ]
    return found


def requirements(packages):
    """Third-party requirements of every package that has tests."""
    import tomllib  # Python 3.11+, and only this option needs it

    wanted = set()
    for package in packages:
        if not (package / "tests").is_dir() or not (package / "pyproject.toml").is_file():
            continue
        with open(package / "pyproject.toml", "rb") as handle:
            project = tomllib.load(handle).get("project", {})
        wanted.update(project.get("dependencies", []))
        for extra in TEST_EXTRAS:
            wanted.update(project.get("optional-dependencies", {}).get(extra, []))
    return sorted(r for r in wanted if not re.match(r"netrun[-_.]", r, re.IGNORECASE))


def child_env(python_path, scratch):
    env = {
        key: value for key, value in os.environ.items()
        if not key.startswith(("PYTEST_", "COV_", "COVERAGE_"))
    }
    # A temp directory of its own: pytest prunes old tmp_path directories in the
    # shared one, which breaks a suite running at the same time.
    temp = scratch / "tmp"
    temp.mkdir(exist_ok=True)
    env.update(dict.fromkeys(("TMPDIR", "TEMP", "TMP"), str(temp)))
    env.update(
        PYTHONPATH=str(python_path),
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONIOENCODING="utf-8",
        COVERAGE_FILE=str(scratch / ".coverage"),
    )
    return env


def kill_tree(process):
    if os.name == "nt":
        # A venv's python.exe is a launcher, so killing it alone orphans the tests.
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(process.pid)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.wait()


def run_to_file(command, cwd, env, log, timeout):
    """Return the exit code, or None on timeout. Output goes to a file because a
    surviving grandchild would keep a pipe open past the timeout."""
    with open(log, "wb") as output:
        process = subprocess.Popen(
            command, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=output,
            stderr=subprocess.STDOUT, start_new_session=os.name != "nt",
        )
        _running.add(process)
        try:
            return process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            kill_tree(process)
            return None
        finally:
            _running.discard(process)


def probe(names, cwd, env):
    done = subprocess.run(
        [sys.executable, "-c", PROBE, *names], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
        capture_output=True, encoding="utf-8", errors="replace", timeout=PROBE_TIMEOUT,
    )
    if done.returncode != 0:
        raise RuntimeError("import probe failed: " + (done.stderr.strip().splitlines() or ["?"])[-1])
    return json.loads(done.stdout.strip().splitlines()[-1])


def is_inside(path, directory):
    return Path(path).resolve().is_relative_to(directory.resolve())


def preflight(package, env):
    """Return why the suite cannot run, or None."""
    config = ""
    if (package / "pyproject.toml").is_file():
        config = (package / "pyproject.toml").read_text(encoding="utf-8")
    needed = ["pytest"]
    if "--cov" in config:
        needed.append("pytest_cov")
    if "asyncio_mode" in config:
        needed.append("pytest_asyncio")
    owned = owned_modules(package)
    found = probe(needed + owned, package, env)

    missing = [name for name in needed if found[name] is None]
    if missing:
        return "missing module: " + ", ".join(missing)
    for name in owned:
        if found[name] is None or not is_inside(found[name], package):
            return f"{name} resolves outside the tree under test: {found[name]}"
    return None


def missing_modules(text, package):
    """Absent third-party modules. A missing module of the package's own is a
    defect in the package, not in the environment, so it is not listed."""
    owned = tuple(name + "." for name in owned_modules(package))
    local = {p.stem for d in (package, package / "tests", source_root(package)) if d.is_dir()
             for p in d.iterdir()} - {"netrun"}
    return sorted({
        name for name in NO_MODULE_RE.findall(text)
        if not name.startswith(owned) and name.split(".")[0] not in local
    })


def classify(package, code, output):
    """Turn a finished pytest run into (status, detail, counts)."""
    summaries = SUMMARY_RE.findall(output)
    counts = {}
    if summaries:
        counts = {kind: int(n) for n, kind in COUNT_RE.findall(summaries[-1])}
    body = re.split(r"^=+ short test summary info", output, flags=re.MULTILINE)[0]

    if code in (2, 3, 4):
        # Collection errors, or pytest could not start (a broken conftest.py).
        sections = re.split(r"^_+ ERROR collecting .*$", body, flags=re.MULTILINE)
        sections = sections[1:] or sections
        missing = [missing_modules(section, package) for section in sections]
        if all(missing):
            names = sorted({name for group in missing for name in group})
            return COULD_NOT_RUN, "missing module: " + ", ".join(names), counts
        errors = re.findall(r"^(?:E  |ERROR:?) +(.+)$", body, flags=re.MULTILINE)
        reason = errors[0] if errors else "no reason given"
        return FAIL, f"pytest exit {code}: {reason}", counts

    problems = []
    failed = counts.get("failed", 0) + counts.get("error", 0)
    if failed:
        first = re.search(r"^(?:FAILED|ERROR) (\S+)", output, flags=re.MULTILINE)
        problems.append(f"{failed} failed or errored" + (f", first: {first.group(1)}" if first else ""))
    # pytest can print this line and still exit 0: the total is compared after
    # rounding, so 89.87% satisfies a 90% gate.
    gate = COVERAGE_GATE_RE.search(output)
    if gate:
        problems.append(gate.group(0).strip().replace("FAIL ", "", 1))
    if code == 5 or not any(n for kind, n in counts.items() if kind != "deselected"):
        problems.append("tests/ exists but pytest collected nothing"
                        if summaries else "no pytest summary in the output")
    if code not in (0, 5) and not problems:
        problems.append(f"pytest exit {code}")
    if problems:
        return FAIL, "; ".join(problems), counts
    if not counts.get("passed"):
        return COULD_NOT_RUN, "no test passed (all skipped or expected to fail)", counts
    return PASS, "", counts


def test_package(package, scratch, timeout, log_dir):
    if not (package / "tests").is_dir():
        manifest = package / "package.json"
        if manifest.is_file():
            scripts = json.loads(manifest.read_text(encoding="utf-8")).get("scripts", {})
            if "test" in scripts:
                return Result(package.name, COULD_NOT_RUN,
                              "package.json has a test script; this command runs only pytest")
        return Result(package.name, NO_TESTS, "no tests/ directory")

    copy = scratch / "packages" / package.name
    shutil.copytree(package, copy, ignore=shutil.ignore_patterns(*GENERATED_DIRS, *GENERATED_FILES))
    own_scratch = scratch / "run" / package.name
    own_scratch.mkdir(parents=True)
    env = child_env(source_root(copy), own_scratch)
    blocked = preflight(copy, env)
    if blocked:
        return Result(package.name, COULD_NOT_RUN, blocked)

    log = (log_dir or own_scratch) / f"{package.name}.log"
    code = run_to_file([sys.executable, "-m", "pytest", "--color=no"], copy, env, log, timeout)
    if code is None:
        return Result(package.name, COULD_NOT_RUN, f"timeout after {timeout:g} s")
    output = log.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    return Result(package.name, *classify(copy, code, output))


# Imported test modules must not mistake this for a test.
test_package.__test__ = False


def run_one(package, scratch, timeout, log_dir):
    start = time.monotonic()
    try:
        result = test_package(package, scratch, timeout, log_dir)
    except Exception as error:  # every package must get its line
        result = Result(package.name, COULD_NOT_RUN, f"{type(error).__name__}: {error}")
    result.seconds = time.monotonic() - start
    return result


def format_result(result, width):
    counts = result.counts
    line = (f"{result.name:<{width}}  {result.status:<13}  {counts.get('passed', 0):>5} passed "
            f"{counts.get('failed', 0):>4} failed {counts.get('skipped', 0):>4} skipped  {result.seconds:>6.1f} s")
    notes = [f"{counts[kind]} {kind}" for kind in ("error", "xfailed", "xpassed", "deselected")
             if counts.get(kind)]
    if result.detail:
        notes.insert(0, " ".join(result.detail.split()))
    return line + ("  " + "; ".join(notes) if notes else "")


def outside_siblings(packages, packages_dir, scratch):
    """netrun modules of this checkout that the interpreter would import from
    somewhere else, so a package using a sibling tests against that other copy."""
    names = sorted({name for package in packages for name in owned_modules(package)})
    neutral = scratch / "neutral"
    neutral.mkdir()
    found = probe(names, neutral, child_env("", scratch)) if names else {}
    return {name: origin for name, origin in found.items()
            if origin and not is_inside(origin, packages_dir)}


def positive(kind):
    def parse(text):
        value = kind(text)
        if value <= 0:
            raise argparse.ArgumentTypeError("must be greater than zero")
        return value
    parse.__name__ = kind.__name__
    return parse


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("packages", nargs="*", metavar="PACKAGE",
                        help="test only these packages; the ones left out are listed")
    parser.add_argument("--jobs", type=positive(int), default=4,
                        help="packages tested at once (default: %(default)s)")
    parser.add_argument("--timeout", type=positive(float), default=900,
                        help="seconds allowed per package (default: %(default)s)")
    parser.add_argument("--log-dir", type=Path,
                        help="keep the full pytest output here, one file per package")
    parser.add_argument("--packages-dir", type=Path, default=DEFAULT_PACKAGES_DIR,
                        help="directory holding the packages (default: this checkout's)")
    parser.add_argument("--print-requirements", action="store_true",
                        help="print the pip requirements described above and exit")
    args = parser.parse_args(argv)
    args.packages_dir = args.packages_dir.resolve()
    if not args.packages_dir.is_dir():
        parser.error(f"not a directory: {args.packages_dir}")
    args.discovered = discover(args.packages_dir)
    if not args.discovered:
        parser.error(f"no packages found in {args.packages_dir}")
    unknown = set(args.packages) - {p.name for p in args.discovered}
    if unknown:
        parser.error("unknown package: " + ", ".join(sorted(unknown)))
    return args


def main(argv=None):
    args = parse_args(argv)
    if args.print_requirements:
        for requirement in requirements(args.discovered):
            say(requirement)
        return 0

    selected = [p for p in args.discovered if not args.packages or p.name in args.packages]
    left_out = [p.name for p in args.discovered if p not in selected]
    if args.log_dir:
        args.log_dir = args.log_dir.resolve()
        args.log_dir.mkdir(parents=True, exist_ok=True)

    say(f"Interpreter: {sys.executable} (Python {sys.version.split()[0]})")
    say(f"Packages:    {args.packages_dir} ({len(args.discovered)} discovered)")
    say()

    width = max(len(p.name) for p in selected)
    results = []
    with tempfile.TemporaryDirectory(prefix="test-all-packages-", ignore_cleanup_errors=True) as tmp:
        scratch = Path(tmp).resolve()
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            futures = [pool.submit(run_one, p, scratch, args.timeout, args.log_dir)
                       for p in selected]
            try:
                for future in as_completed(futures):
                    results.append(future.result())
                    say(format_result(results[-1], width))
            except KeyboardInterrupt:
                pool.shutdown(wait=False, cancel_futures=True)
                for process in list(_running):
                    kill_tree(process)
                raise
        siblings = outside_siblings(args.discovered, args.packages_dir, scratch)

    totals = {status: sum(r.status == status for r in results) for status in STATUSES}
    say()
    say(f"Totals: {len(results)} tested or checked = "
        + " + ".join(f"{totals[status]} {status}" for status in STATUSES))
    if left_out:
        say(f"Left out by the filter ({len(left_out)} of {len(args.discovered)}): "
            + ", ".join(left_out))
    unrun = unrun_test_files(args.packages_dir)
    if unrun:
        say()
        say("Information: test files outside a package's tests/ directory, not run:")
        for path in unrun:
            say("  " + path)
    if siblings:
        say()
        say("Information: this interpreter has its own copy of these modules; a package that")
        say("imports one as a dependency was tested against that copy, not this checkout:")
        for name, origin in siblings.items():
            say(f"  {name} -> {origin}")
    if args.log_dir:
        say()
        say(f"Full output: {args.log_dir}")

    code = 1 if totals[FAIL] or totals[COULD_NOT_RUN] else 0
    say()
    say(f"Result: {'FAILED' if code else 'OK'} (exit {code})")
    return code


if __name__ == "__main__":
    sys.exit(main())
