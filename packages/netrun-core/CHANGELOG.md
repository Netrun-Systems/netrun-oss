# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.0] - Unreleased

### Fixed
- `netrun.__version__` now reports `2.0.0`, matching `pyproject.toml`. It still
  said `1.0.0`, so a 2.0.0 wheel would have reported the wrong version.
- `verify_package.py` reads the expected version from `pyproject.toml` instead
  of hard-coding `1.0.0`.

### Added
- `tests/test_core.py`: the version matches `pyproject.toml`, and a sibling
  PEP 420 package (`netrun/<name>/` with no `netrun/__init__.py`) imports
  alongside core through `pkgutil.extend_path`.

## [1.0.0]

### Added
- Initial release of the `netrun` namespace foundation.
