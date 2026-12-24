# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.2] - 2026-12-23

### Fixed
- `MemoryCache.increment()` / `decrement()` now treat an expired entry as absent, as
  `get()` and `exists()` already did. They never checked the expiry, so a counter set
  to 10 with `ttl=1` and incremented after it expired returned 11 instead of 1 and
  kept the expiry that had already passed, so the next `get()` returned `None`. The
  stale entry is now removed and the counter starts again from `amount` with a fresh
  `default_ttl`. `CacheManager` counters use the same code when Redis is unavailable.
- An expired non-integer entry is treated the same way: `increment()` returns `amount`
  instead of logging an error and returning `None`. A live non-integer entry still
  returns `None`, and a live counter still increments in place and keeps its expiry.

## [1.0.1] - 2026-12-03

### Fixed
- `CacheManager.increment()` / `decrement()` no longer reset the counter when Redis
  is unavailable. L1 is now invalidated only when the L2 (Redis) increment path is
  taken; in L1-only mode the counter is incremented in place, so `increment(10)`
  followed by `decrement(3)` returns 7 instead of -3.

## [1.0.0]

- Initial stable release.
