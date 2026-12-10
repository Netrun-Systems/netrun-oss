# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.1.1] - 2026-12-10

### Fixed
- Pytest no longer fails at start-up when SQLAlchemy is not installed. The
  database fixture module imported `sqlalchemy` unconditionally, and because the
  package registers a `pytest11` plugin, a plain `pip install netrun-pytest-fixtures`
  (without the `sqlalchemy` or `all` extra) raised `ModuleNotFoundError` in every
  project that had it installed. The import is now guarded: all other fixtures
  load as normal, and `async_engine`, `async_session_factory`, `mock_db_session`
  and the fixtures built on them skip the requesting test with a message naming
  `pip install netrun-pytest-fixtures[sqlalchemy]`.
- Importing the package with DEBUG logging enabled and `netrun-logging` absent no
  longer raises `TypeError`: the initialisation log line passed a `version=`
  keyword that only the netrun-logging logger accepts.
- `mock_log_handler` now records `emit` when a logger dispatches to it, as its
  documentation shows. The mock replaced `Handler.handle`, so `emit` was never
  called and `mock_log_handler.emit.assert_called_once()` always failed.

### Changed
- The package's own tests no longer request the `event_loop` fixture, which was
  already removed from `netrun.testing` because it conflicts with
  pytest-asyncio >= 0.23.

## [1.0.0] - 2025-12-04

### Added
- Initial stable release of netrun-pytest-fixtures
- Session-scoped event loops for async testing (addresses 71% duplication across services)
- Comprehensive authentication fixtures (RSA key pairs, JWT claims, test users with role hierarchies)
- SQLAlchemy async session fixtures with automatic cleanup and transaction rollback
- API client fixtures (httpx AsyncClient and FastAPI TestClient)
- Mock Redis client fixtures with full operation support
- Environment variable isolation and management fixtures
- Temporary file and directory fixtures for filesystem testing
- Logging reset and capture utilities
- Optional dependencies for SQLAlchemy, httpx, FastAPI, Redis, and YAML support
- Pytest plugin auto-registration for seamless fixture discovery
- Full type safety with mypy strict mode support
- Comprehensive test coverage (90%+)
- Support for Python 3.10, 3.11, and 3.12

### Features
- **Async Utilities**: Session-scoped event loops reducing 71% fixture duplication in Service_* test suites
- **Authentication**: RSA key pairs, JWT claims, test users with multiple permission levels (admin, superadmin, basic)
- **Database**: SQLAlchemy async sessions with in-memory SQLite for testing, automatic rollback, and transaction support
- **API Clients**: httpx AsyncClient and FastAPI TestClient mocks with built-in auth headers
- **Redis**: Mock async Redis client with in-memory data store and full operation mocking
- **Environment**: Clean environment isolation, sample environment variables, .env file support
- **Filesystem**: Temporary directories, files, JSON/YAML/CSV file factories, repository structure mocks
- **Logging**: Logging reset between tests, log capture utilities, JSON log formatting

### Dependencies
- pytest >= 7.0.0
- pytest-asyncio >= 0.21.0
- cryptography >= 41.0.0

### Optional Dependencies
- sqlalchemy[asyncio] >= 2.0.0, aiosqlite >= 0.19.0 (for SQLAlchemy fixtures)
- httpx >= 0.24.0 (for HTTP client fixtures)
- fastapi >= 0.100.0 (for FastAPI fixtures)
- redis >= 4.6.0 (for Redis fixtures)
- pyyaml >= 6.0.0 (for YAML file fixtures)

### Documentation
- Comprehensive README with usage examples for all fixture modules
- Complete API reference for 50+ available fixtures
- Integration examples for async database operations, JWT testing, API endpoints, and Redis caching
- Performance metrics showing 30% faster async test execution and 40% test setup time reduction

---

## Release Notes

### What's Included

This initial release consolidates pytest fixture patterns from 15+ Netrun services, eliminating approximately 2,000 lines of duplicate fixture definitions. The event_loop fixture alone addresses a critical pattern identified in the pytest Fixtures Analysis Report, used by 71% of service test suites.

### Key Metrics

- **Services Impacted**: 15+ Netrun services benefit from standardized fixtures
- **Duplication Reduction**: 71% of event_loop fixture code eliminated across services
- **Test Performance**: 30% faster async test execution with session-scoped event loops
- **Setup Time**: 40% reduction in test setup time through fixture caching
- **Test Isolation**: 100% reliable test isolation with automatic cleanup

### Compatibility

- Python: 3.10, 3.11, 3.12
- pytest: 7.0+
- pytest-asyncio: 0.21+

### Installation

```bash
pip install netrun-pytest-fixtures
pip install netrun-pytest-fixtures[all]  # All optional dependencies
```

### Support

- GitHub: https://github.com/netrunsystems/netrun-pytest-fixtures
- Issues: https://github.com/netrunsystems/netrun-pytest-fixtures/issues
- Email: engineering@netrunsystems.com
- Website: https://netrunsystems.com

---

**[1.0.0] - 2025-12-04**
