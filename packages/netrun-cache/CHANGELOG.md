# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.1] - 2026-12-03

### Fixed
- `CacheManager.increment()` / `decrement()` no longer reset the counter when Redis
  is unavailable. L1 is now invalidated only when the L2 (Redis) increment path is
  taken; in L1-only mode the counter is incremented in place, so `increment(10)`
  followed by `decrement(3)` returns 7 instead of -3.

## [1.0.0]

- Initial stable release.
