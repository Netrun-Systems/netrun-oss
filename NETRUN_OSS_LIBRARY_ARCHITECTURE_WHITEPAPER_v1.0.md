# netrun-oss: A Unified Python Foundation for FastAPI Applications

## Technical Whitepaper v1.2

**Date**: 2026-12-31 (v1.2 revision)
**Author**: Daniel Garza, Founder and CEO, Netrun Systems
**Platform**: PyPI (19 packages, one project page each)
**Repository**: https://github.com/Netrun-Systems/netrun-oss (checked at `main` `f180e1c`)
**Status**: All 19 packages are on PyPI. The repository is ahead of PyPI for 9 of them, and some install paths from PyPI do not work today (see §3)

---

## Version Notes

### v1.2 — 2026-12-31
- Separated repository versions from the versions published on PyPI, and recorded the install problems caused by the unpublished `netrun-core` 2.0.0
- Recorded the 2.1.0 work in five packages and the later fixes, none of it published
- Replaced the April 2026 test figures with a test run of the current repository
- Corrected the namespace mechanism, the `netrun-dee` description, the logging-extra consumers and the Python version range
- Removed claims and figures that could not be supported, and a comparison column for a product that could not be confirmed

### v1.1 — 2026-05-26
- Added §3A Portfolio Adoption Status with verified metrics from May 2026 code-reusability audit
- Added §3B Package Health Summary from April 2026 revival audit (87-day stall, 11 packages repaired)
- Corrected Executive Summary "every package exercised" claim: ~5 packages have meaningful portfolio adoption; ~14 are proof-of-concept as of May 2026
- Corrected §3 Production State "Active consumers" row to reflect actual adoption state
- Added known open issues (netrun-auth casbin async bug HIGH; 3 MEDIUM/LOW) with actionable descriptions
- Package count verified: 19 Python packages + 1 TypeScript package (20 total directories)

### v1.0 — 2026-05-01
- Initial whitepaper documenting PEP 420 namespace architecture, package inventory, differentiation, and limitations

---

## Executive Summary

Every FastAPI shop that grows past a single service faces the same invisible tax: reimplementing auth, config loading, structured logging, error handling, and database pooling from scratch in each new service. The patterns are well understood, but the cost of reinventing them — and of keeping three divergent implementations in sync — accumulates quietly until a security patch or breaking dependency forces a painful multi-repo scramble.

`netrun-oss` is Netrun Systems' answer to that tax. It is a collection of 19 Python packages under the unified `netrun.*` namespace, covering authentication, configuration, logging, error handling, CORS, database pooling, rate limiting, RBAC, caching, resilience patterns, validation, WebSocket management, LLM orchestration, environment validation, OAuth adapters, pytest fixtures, integration testing, and emotion detection. The packages were extracted from Netrun services.

**Repository and PyPI differ today.** All 19 packages have releases on PyPI, but the repository has moved ahead for nine of them, and `netrun-core` 2.0.0, which several of them require, has not been published. §3 gives both versions and the effect on installation.

**A note on portfolio adoption:** a May 2026 internal audit found adoption concentrated in a few packages, with `netrun-logging` the most used; most packages were not in live services at that time. It has not been re-measured. See §3A.

The v2.0.0 release (December 2025) unified all imports under a single namespace: `from netrun.auth import JWTManager` replaces `from netrun_auth import JWTManager`. The old flat imports continue to work but emit deprecation warnings; v3.0.0 is planned to remove them. The namespace root package, `netrun-core`, carries no runtime dependencies and exists to claim and define the `netrun` namespace.

The 19th package, `netrun-dee`, was added May 1, 2026 as the Python deliverable of DEE Layer A (Digital Emotion Equivalents). It provides emotion detection, ECI scoring, and emotional trajectory analysis for AI-generated text.

---

## Table of Contents

1. The Problem
2. API and Module Overview
   - 2.1 The PEP 420 Namespace Structure
   - 2.2 Package Inventory (All 19)
   - 2.3 Inter-Package Dependency Graph
   - 2.4 The netrun-dee Addition (DEE Layer A)
3. Production State (PyPI)
3A. Portfolio Adoption Status (added v1.1)
3B. Package Health Summary (added v1.1)
4. Differentiation
5. Limitations and Future Work
6. References

---

## 1. The Problem

### 1.1 The Foundation Tax on Multi-Service FastAPI Shops

A FastAPI application has predictable infrastructure needs from day one: a way to load secrets, a way to log structured output, a way to handle and serialize errors consistently, a way to authenticate requests, and eventually a way to pool database connections, rate-limit callers, and isolate tenants. None of this is the application's differentiating logic, but all of it must exist before the application can ship.

When a team builds one service, writing this infrastructure inline is acceptable. When that team builds a second service — or when a consulting organization like Netrun ships a new platform product every few months — the math changes. Each reimplementation introduces:

- **Behavioral drift**: Three services with three slightly different error serialization formats means three different client SDKs or fragile string-parsing in consumers.
- **Security surface divergence**: A JWT validation fix applied to Service A must be manually ported to Services B and C. In practice it often isn't, not immediately.
- **Upgrade friction**: When a dependency releases a breaking change (e.g., Pydantic v1 → v2), each standalone implementation must be migrated independently, on its own schedule, with its own test debt.

The Netrun portfolio grew to cover several FastAPI services (business intelligence, content streaming, CRM with LLM integrations, a voice assistant), and the same auth middleware and logging configuration were being written more than once. This is the problem `netrun-oss` was built to solve.

### 1.2 Import Sprawl Before PEP 420

The pre-v2.0.0 library used flat package names: `netrun_auth`, `netrun_config`, `netrun_logging`. This created two friction points.

First, PyPI flat names carry no structural signal — `netrun_auth` and `netrun_auth_enterprise` look like peers rather than members of the same family. Second, import statements scattered across a codebase (`from netrun_auth import ...`, `from netrun_config import ...`, `from netrun_llm import ...`) have no visual grouping. A developer reading an unfamiliar service cannot immediately identify "this is using the Netrun foundation layer" — they must check each import individually.

PEP 420 namespace packages solve this by allowing multiple installable packages to contribute modules into the same top-level namespace without a single coordinating `__init__.py`. After `pip install netrun-core netrun-auth netrun-config`, the following all resolve correctly:

```python
from netrun.auth import JWTManager
from netrun.config import SecretCache
from netrun.logging import get_logger
```

The `netrun` prefix in import statements now unambiguously marks foundation-layer code. This is the core structural improvement in v2.0.0.

### 1.3 The Cost of DIY Multi-Tenant RBAC and Isolation

Multi-tenant access control is consistently the most under-engineered component in new SaaS services. Teams implement a basic role check, ship, and discover 18 months later that their SQL queries have no tenant filter on 40% of endpoints — meaning Tenant B can potentially see Tenant A's data if they craft the right request.

The `netrun-rbac` package addresses this with a `TenantEscapePathScanner` that statically analyzes a Python codebase for SQL queries missing tenant filters, and a `TenantTestContext` for contract tests that check isolation holds in the actual database. A static scan and tests reduce the risk; they do not prove that no unfiltered path exists.

---

## 2. API and Module Overview

### 2.1 The PEP 420 Namespace Structure

PEP 420 (implicit namespace packages) allows a Python namespace (`netrun` in this case) to be contributed to by multiple installed packages. In this library six packages (`netrun-core`, `-cache`, `-dee`, `-resilience`, `-validation`, `-websocket`) also ship a small `netrun/__init__.py` that calls `pkgutil.extend_path`, so it is a mix of implicit and `pkgutil`-style namespace packaging. Each package contributes its subtree:

```
netrun-auth       → netrun/auth/
netrun-cache      → netrun/cache/
netrun-config     → netrun/config/
netrun-core       → netrun/           (namespace root only; no submodules)
netrun-cors       → netrun/cors/      (see note below)
netrun-db-pool    → netrun/db/
netrun-dee        → netrun/dee/
netrun-dogfood    → netrun/dogfood/
netrun-env        → netrun/env/
netrun-errors     → netrun/errors/
netrun-llm        → netrun/llm/
netrun-logging    → netrun/logging/
netrun-oauth      → netrun/oauth/
netrun-pytest-fixtures → netrun/testing/
netrun-ratelimit  → netrun/ratelimit/
netrun-rbac       → netrun/rbac/
netrun-resilience → netrun/resilience/
netrun-validation → netrun/validation/
netrun-websocket  → netrun/websocket/
```

The `netrun-core` package (`packages/netrun-core/pyproject.toml`) exists to register the `netrun` namespace. It has zero runtime dependencies.

**Note on `netrun-cors`:** the source tree contains `netrun/cors/`, but the wheel target in `packages/netrun-cors/pyproject.toml` is `netrun_cors` only, and the published 2.1.0 wheel contains no `netrun/cors`. Until that is changed, import it as `netrun_cors`.

**Migration from v1.x:**

```python
# Before (v1.x — still works, emits DeprecationWarning)
from netrun_auth import JWTManager
from netrun_config import SecretCache
from netrun_llm import LLMFallbackChain

# After (v2.x — recommended)
from netrun.auth import JWTManager
from netrun.config import SecretCache
from netrun.llm import LLMFallbackChain
```

Old flat-package names (`netrun_auth`, `netrun_config`, etc.) continue to be importable in v2.x for backward compatibility. They are planned for removal in v3.0.0.

### 2.2 Package Inventory (All 19)

**Verified package count**: `ls packages/ | grep "^netrun-" | wc -l` returns 20, but `netrun-touch-ui` is a TypeScript/React npm package (`packages/netrun-touch-ui/package.json`, not a `pyproject.toml`) and is not a PyPI-published Python package. The 19 Python packages are as follows. "Repo" is the version in `pyproject.toml` at `f180e1c`; "PyPI" is the latest release returned by `https://pypi.org/pypi/<name>/json` on December 31, 2026.

Source: `packages/<pkg>/pyproject.toml` for each entry below.

| Package | Repo | PyPI | Purpose | Primary Dependencies |
|---------|------|------|---------|---------------------|
| **netrun-core** | 2.0.0 | [1.0.0](https://pypi.org/project/netrun-core/) | Namespace root; establishes the `netrun.*` namespace | (none) |
| **netrun-auth** | 2.1.0 | [2.0.0](https://pypi.org/project/netrun-auth/) | JWT, OAuth2, Azure AD, Azure AD B2C, MFA, Casbin RBAC; opt-in platform-JWT path (repo 2.1.0) | netrun-core, pyjwt, cryptography, redis, pwdlib, casbin |
| **netrun-cache** | 1.0.2 | [1.0.0](https://pypi.org/project/netrun-cache/) | Redis and in-memory caching with decorators and TTL | pydantic; optional: redis[asyncio] |
| **netrun-config** | 2.1.0 | [2.0.0](https://pypi.org/project/netrun-config/) | Configuration management; Azure Key Vault integration; TTL caching; GCP Secret Manager provider (repo 2.1.0) | pydantic, pydantic-settings; optional: azure-identity, azure-keyvault-secrets, GCP client |
| **netrun-cors** | 2.1.0 | [2.1.0](https://pypi.org/project/netrun-cors/) | Enterprise CORS middleware presets for FastAPI | netrun-core, fastapi, pydantic, starlette |
| **netrun-db-pool** | 2.0.0 | [2.0.0](https://pypi.org/project/netrun-db-pool/) | Async PostgreSQL connection pooling with tenant isolation | netrun-core, sqlalchemy[asyncio], asyncpg, pydantic |
| **netrun-dee** | 1.0.1 | [1.0.0](https://pypi.org/project/netrun-dee/) | Digital Emotion Equivalents — emotion detection, ECI scoring, emotional trajectory | (none core); optional: google-generativeai, asyncpg, pgvector, torch |
| **netrun-dogfood** | 2.0.0 | [2.0.0](https://pypi.org/project/netrun-dogfood/) | MCP server providing unified API access to all Netrun products (internal integration testing) | netrun-core, netrun-auth[azure], mcp, pydantic, httpx |
| **netrun-env** | 2.1.0 | [2.1.0](https://pypi.org/project/netrun-env/) | Schema-based environment variable validator with security checks; CLI tool | netrun-core, click, pydantic, python-dotenv |
| **netrun-errors** | 2.1.0 | [2.0.0](https://pypi.org/project/netrun-errors/) | Unified error handling, exception hierarchy, correlation IDs, HTTP status mapping for FastAPI | netrun-core, fastapi, starlette |
| **netrun-llm** | 2.1.0 | [2.0.0](https://pypi.org/project/netrun-llm/) | Multi-provider LLM orchestration (Claude, OpenAI, Azure OpenAI, Gemini, Ollama); fallback chains; per-tenant policy enforcement; cost/latency telemetry; long-context escalation, off by default (repo 2.1.0) | netrun-core, requests; optional: anthropic, openai, azure-identity, google-generativeai |
| **netrun-logging** | 2.0.0 | [2.0.0](https://pypi.org/project/netrun-logging/) | Structured logging via structlog; Azure App Insights/OpenTelemetry integration; correlation ID middleware | structlog, azure-monitor-opentelemetry, python-json-logger, fastapi |
| **netrun-oauth** | 2.0.0 | [2.0.0](https://pypi.org/project/netrun-oauth/) | Reusable OAuth 2.0 adapters for 12+ providers; multi-tenant SaaS patterns | netrun-core, httpx, cryptography; optional: azure-identity |
| **netrun-pytest-fixtures** | 2.1.1 | [2.1.0](https://pypi.org/project/netrun-pytest-fixtures/) | Unified pytest fixtures; async FastAPI test client, SQLAlchemy session, Redis mock, JWT test tokens | netrun-core, pytest, pytest-asyncio, cryptography |
| **netrun-ratelimit** | 2.1.0 | [2.0.0](https://pypi.org/project/netrun-ratelimit/) | Distributed rate limiting; token bucket algorithm; Redis backend; FastAPI middleware; tier-based limits (repo 2.1.0) | netrun-core, pydantic; optional: redis, fastapi, starlette |
| **netrun-rbac** | 3.0.0 | [3.0.0](https://pypi.org/project/netrun-rbac/) | Multi-tenant RBAC; hierarchical teams; PostgreSQL RLS + application-level hybrid isolation; `TenantEscapePathScanner` for CI; contract testing via `TenantTestContext` | netrun-core, fastapi, sqlalchemy, pydantic, starlette |
| **netrun-resilience** | 1.0.0 | [1.0.0](https://pypi.org/project/netrun-resilience/) | Resilience patterns: retry with backoff, circuit breaker, timeout decorator, bulkhead | (none — zero dependencies) |
| **netrun-validation** | 1.0.0 | [1.0.0](https://pypi.org/project/netrun-validation/) | Pydantic validators for network addresses, security tokens, datetime ranges, custom types (`SafeEmail`, `StrongPassword`) | pydantic, email-validator |
| **netrun-websocket** | 1.0.0 | [1.0.0](https://pypi.org/project/netrun-websocket/) | Production WebSocket connection management; Redis session persistence; JWT authentication; heartbeat and reconnection logic | fastapi, starlette, pydantic; optional: redis[asyncio], python-jose |

**Source references:**
- `packages/netrun-core/pyproject.toml` — name and version
- `packages/netrun-auth/pyproject.toml` — name, version, dependencies
- `packages/netrun-dee/pyproject.toml` — name, version, dependencies
- `packages/netrun-resilience/pyproject.toml` — zero runtime dependencies
- `packages/netrun-touch-ui/package.json` — TypeScript npm package, not a PyPI Python package; excluded from count (not found on the public npm registry, December 31, 2026)

### 2.3 Inter-Package Dependency Graph

The following describes which packages depend on which others at runtime (optional extras excluded):

```
netrun-core (namespace root — no dependencies)
    └── consumed by: netrun-auth, netrun-cors, netrun-db-pool, netrun-dogfood,
                     netrun-env, netrun-errors, netrun-llm, netrun-oauth,
                     netrun-pytest-fixtures, netrun-ratelimit, netrun-rbac

netrun-errors
    └── optional consumer: netrun-config[errors], netrun-logging[errors]

netrun-logging
    └── optional consumer: netrun-auth[logging], netrun-config[logging],
                           netrun-cors[logging], netrun-db-pool[logging],
                           netrun-env[logging], netrun-errors[logging],
                           netrun-llm[logging], netrun-pytest-fixtures[logging]

netrun-auth
    └── hard consumer: netrun-dogfood (requires netrun-auth[azure])
    └── optional consumer: netrun-logging[auth]

netrun-config
    └── optional consumer: netrun-logging[config]
```

**Dependency-free leaf packages** (zero runtime dependencies): `netrun-resilience`, `netrun-dee` (core layer; embedding/classifier modes add optional deps).

**Dependency-free optional packages**: `netrun-cache` (pydantic only in core; redis is optional), `netrun-validation` (pydantic + email-validator only).

**Practical installation profiles** (package names; see §3 for what PyPI resolves today):

```bash
# Minimal FastAPI service (auth + config + logging + errors)
pip install netrun-core netrun-auth netrun-config netrun-logging netrun-errors

# Add database and rate limiting
pip install netrun-db-pool netrun-ratelimit

# Full multi-tenant SaaS (adds RBAC + CORS + caching + resilience)
pip install netrun-rbac netrun-cors netrun-cache netrun-resilience

# LLM-enabled service
pip install netrun-llm[all]

# AI-emotion-aware service (DEE Layer A)
pip install netrun-dee[embedding]

# Testing infrastructure
pip install netrun-pytest-fixtures[all]
```

### 2.4 The netrun-dee Addition (DEE Layer A)

`netrun-dee 1.0.0` was published to PyPI on May 1, 2026, as the Python deliverable of the DEE (Digital Emotion Equivalents) Layer A initiative.

**What DEE is:** A lexicon-based emotion detection system for AI-generated text, built on a taxonomy of 39 emotional profiles in valence-arousal-dominance space. It needs no ML classifier in lexicon mode. The ECI (Emotional Configuration Index) is a six-factor estimate of how likely an AI configuration is to produce emotionally charged output. The trajectory module tracks how emotion shifts across multi-turn conversations. An optional embedding mode uses Gemini embeddings and pgvector.

**What DEE is not:** It is not a general-purpose sentiment analysis library. It is optimized for AI assistant output.

**Published 1.0.0 is defective.** The 1.0.0 wheel does not contain the taxonomy file; on an ordinary install it falls back to zeroed coordinates and empty variants. Repository version 1.0.1 (`3ce6af7`, December 2, 2026) bundles the taxonomy and raises an error if it is missing. 1.0.1 has not been published.

**Build system:** `netrun-dee` uses hatchling (`packages/netrun-dee/pyproject.toml`), with `packages = ["src/netrun"]` as the wheel target and `force-include` entries for `prompt-templates.json` and, from 1.0.1, the taxonomy JSON.

**DEE PyPI URL:** https://pypi.org/project/netrun-dee/

---

## 3. Production State (PyPI)

| Aspect | State |
|--------|-------|
| Registry | PyPI (https://pypi.org) |
| Minimum Python | 3.8 to 3.11, varies by package |
| License | MIT (package metadata) |
| Build backend | Hatchling (18 packages); setuptools (`netrun-resilience` only) |
| Total packages published | 19 |
| Latest major milestone | v2.0.0 (December 2025) namespace release; `netrun-rbac` 3.0.0 (December 2025) |
| Newest package | netrun-dee 1.0.0 (May 1, 2026) |
| Repo ahead of PyPI | 9 packages: core, auth, cache, config, dee, errors, llm, pytest-fixtures, ratelimit |
| GitHub releases | none cut |
| Publishing workflow | `.github/workflows/publish.yml` (PyPI Trusted Publishing, five packages, triggered by a release); no release has triggered it |
| CI | `.github/workflows/test.yml` exists; its recent GitHub runs show failure, so it is not a working gate. `scripts/test_all_packages.py` runs every suite locally |

**What `pip install` does today.** `netrun-core` on PyPI is 1.0.0, while the published `netrun-cors`, `netrun-env`, `netrun-ratelimit`, `netrun-pytest-fixtures`, `netrun-oauth` and `netrun-dogfood` releases at their latest versions require `netrun-core>=2.0.0`. A dry run of `pip install` on December 31, 2026 showed:

| Command | Result |
|---|---|
| `pip install netrun-oauth`, `pip install netrun-dogfood` | fails: no `netrun-core>=2.0.0` to satisfy it |
| `pip install netrun-cors` | resolves to 1.1.0, not 2.1.0 |
| `pip install netrun-env` / `netrun-ratelimit` / `netrun-pytest-fixtures` | resolves to 1.0.0 |
| `pip install netrun-auth` / `netrun-errors` | resolves to 2.0.0 |

Publishing `netrun-core` 2.0.0 is the step that unblocks these.

**Repository work not yet on PyPI:** the 2.1.0 releases of `netrun-errors`, `netrun-config`, `netrun-auth`, `netrun-ratelimit` and `netrun-llm` (`RELEASE_NOTES_v2.1.0.md`, September 2026); `netrun-cache` 1.0.2; `netrun-dee` 1.0.1; `netrun-pytest-fixtures` 2.1.1. To use them, install from the repository.

**Download statistics:** Not collected. Omitted per anti-fabrication policy.

---

## 3A. Portfolio Adoption Status

**Source**: May 2026 code-reusability audit across the Netrun service portfolio. Dated; not re-measured for this revision.

| Package | Adoption at May 2026 |
|---------|----------------------|
| **netrun-logging** | Highest adoption by a wide margin |
| **netrun-cors** | Used in FastAPI services requiring cross-origin policy |
| **netrun-dee** | In use for AI response shaping |
| **netrun-pytest-fixtures** | Partial adoption |
| **netrun-db-pool** | Partial adoption |

The other packages (`netrun-auth`, `netrun-cache`, `netrun-config`, `netrun-env`, `netrun-errors`, `netrun-llm`, `netrun-oauth`, `netrun-ratelimit`, `netrun-rbac`, `netrun-resilience`, `netrun-validation`, `netrun-websocket`, `netrun-core` (structural) and `netrun-dogfood` (internal tooling)) had not been pulled into live Netrun services at that date.

---

## 3B. Package Health Summary

**Source**: `python scripts/test_all_packages.py` on a clean export of `f180e1c`, Python 3.13.9, December 31, 2026. It tests repository code, not the published releases. The GitHub test workflow targets Python 3.10 to 3.12; those versions were not run.

| Result | Count | Packages |
|--------|-------|----------|
| PASS | 16 | cache, config, core, cors, db-pool, dee, env, llm, logging, oauth, pytest-fixtures, ratelimit, rbac, resilience, validation, websocket |
| FAIL (coverage gate only, no failing test) | 2 | netrun-errors (89.87% against a 90% gate); netrun-auth (59.70% against 80%, with 173 tests skipped) |
| NO TESTS | 2 | netrun-dogfood, netrun-touch-ui |

Across the suites 1,826 tests passed, none failed and 233 were skipped. The reasons for the skips were not examined, so skipped paths (173 of them in `netrun-auth`) are untested by this run.

The April 2026 audit's main open issue, `await` on synchronous Casbin enforcer calls in `netrun-auth`, is no longer present in `rbac_casbin.py`. The audit's other four low and medium items were not re-checked one by one.

---

## 4. Differentiation

### 4.1 Comparison Table

The `netrun-oss` column describes the repository; see §3 for what is published.

| Capability | netrun-oss | DIY Per-Project | FastAPI-Users | Cookiecutter-FastAPI |
|------------|-----------|-----------------|---------------|---------------------|
| Unified namespace (`netrun.*`) | Yes | No | No | No |
| Auth: JWT + OAuth2 + Azure AD + MFA | Yes (`netrun-auth`) | Build it | Partly (FastAPI-Users scope) | Starter code only |
| Multi-tenant RBAC + RLS | Yes (`netrun-rbac` 3.0.0) | Build it | No | No |
| Tenant isolation test tooling | Yes (`TenantTestContext`, `TenantEscapePathScanner`) | Rarely written | No | No |
| LLM orchestration + policy enforcement | Yes (`netrun-llm`) | Build it | No | No |
| Emotion detection for AI text | Yes (`netrun-dee`) | Research project | No | No |
| Structured logging + Azure App Insights | Yes (`netrun-logging`) | Build it | No | No |
| Upgradeable across services | Yes (package upgrade) | Manual per service | Yes (auth only) | No (one-shot) |
| MIT license | Yes | N/A | Yes | Yes |
| Zero-dependency resilience patterns | Yes (`netrun-resilience`) | Build it | No | No |
| Test fixture library | Yes (`netrun-pytest-fixtures`) | Build it | No | No |

### 4.2 vs. DIY Foundation

Writing auth, config, logging, and error handling inline in each service is appropriate for a one-service company. For a consulting organization running several product platforms, as Netrun does, the DIY approach creates maintenance overhead that compounds with every new service. With a shared library a dependency migration is done once and consumers pick it up by upgrading.

`netrun-pytest-fixtures` applies the same idea to tests: common async client, database session, Redis mock and JWT fixtures live in one place.

### 4.3 vs. FastAPI-Users

FastAPI-Users is a well-maintained authentication library for FastAPI. It covers user registration, JWT, OAuth2, and some database integrations. It is the right tool if authentication is the only infrastructure concern.

`netrun-auth` overlaps with FastAPI-Users in JWT and OAuth2 but goes further with Azure AD / Azure AD B2C integration, Casbin RBAC policy evaluation, and MFA flows. More importantly, authentication is one of 19 concerns in `netrun-oss`. The library does not position itself as an auth replacement for FastAPI-Users: if an existing project uses FastAPI-Users for auth and only needs LLM orchestration or multi-tenant RBAC, `netrun-llm` and `netrun-rbac` can be installed independently without touching the auth layer.

### 4.4 vs. Cookiecutter / Project Templates

Cookiecutter-FastAPI and similar scaffolding tools generate a project with opinionated defaults baked in. The generated code is immediately owned by the consuming team, which means there is no upgrade path. If a flaw is found in generated JWT validation code six months after a project is scaffolded, every scaffolded project must be patched by hand. With a library the fix is a package version bump that each consumer picks up, provided the fixed version has been published.

Templates also cannot carry cross-cutting concerns. A template can stub out logging; it cannot ship a logging package that other packages integrate with.

---

## 5. Limitations and Future Work

### 5.1 Build System Heterogeneity

Not all 19 packages use Hatchling. `netrun-resilience` (`packages/netrun-resilience/pyproject.toml`) uses `setuptools` with `setuptools.build_meta` as its build backend. This means its wheel is generated via a different code path, and the namespace package configuration uses `[tool.setuptools.packages.find]` with `namespaces = true` rather than `[tool.hatch.build.targets.wheel]`. This is functionally correct but inconsistent with the rest of the library.

Migration of `netrun-resilience` to Hatchling is the next build-system cleanup task. There is no blocking technical reason for the delay; it simply has not been prioritized above feature work.

### 5.2 netrun-dee Is in Beta Classification

`netrun-dee 1.0.0` carries a PyPI classifier of `"Development Status :: 4 - Beta"` (`packages/netrun-dee/pyproject.toml`). The embedding mode (Google Generative AI + pgvector) is early-access. A `classifier` extra is declared (PyTorch), but the source tree has no classifier module. See §2.4 for the defect in the published 1.0.0.

### 5.3 The TypeScript Counterpart Is a Separate Repository

`netrun-oss` is primarily Python. Netrun's TypeScript shared packages are maintained separately and privately and are not co-versioned with these.

Additionally, `netrun-touch-ui` — a touch-first React/TypeScript component library (`packages/netrun-touch-ui/package.json`) — lives inside the `netrun-oss` repository directory but is not a Python package and is not published to PyPI. It was committed to this repo as a UI companion and is listed in the README table; it was not found on the public npm registry on December 31, 2026.

### 5.4 No Unified Documentation Site

Each package currently links to its GitHub path for documentation. There is no centralized `docs.netrunsystems.com/oss` portal that aggregates API references across all 19 packages. The README serves as the index; individual package READMEs provide usage documentation. A unified documentation site (Sphinx with autodoc, or MkDocs with mkdocstrings) is a planned future milestone with no committed timeline.

### 5.5 LLM Package Model Defaults Age

`netrun-llm` was updated (commit `b79fb79`) from Gemini 2.0 to Gemini 2.5 Flash after Gemini 2.0 reached retirement. Model names and provider SDKs keep changing; the repository's 2.1.0 adds an operator tool that polls for model-registry drift. Users of the provider extras should check current model availability.

### 5.6 v3.0.0 Deprecation Removal Timeline

The backward-compatible flat-package import aliases (`from netrun_auth import ...`) are planned for removal in v3.0.0. No date is committed. Deprecation warnings are emitted when the old import path is used in v2.x.

### 5.7 Release Work Outstanding

Planned, not done: publish `netrun-core` 2.0.0 and then the other unpublished versions; fix the `netrun-cors` wheel target; cut GitHub releases; get the test workflow or another CI gate passing.

---

## 6. References

**Source code citations** (paths at `f180e1c`):

- `packages/<name>/pyproject.toml` for each of the 19 packages: version, dependencies, build backend, Python floor, classifiers
- `packages/netrun-cors/pyproject.toml`: wheel target `netrun_cors`
- `packages/netrun-core/netrun/__init__.py` and the `netrun/__init__.py` files in cache, dee, resilience, validation and websocket: `pkgutil.extend_path`
- `packages/netrun-rbac/netrun/rbac/__init__.py`: exports `TenantTestContext`, `TenantEscapePathScanner`
- `packages/netrun-touch-ui/package.json`: TypeScript npm package
- `README.md`: package table and install commands (its versions and some import examples lag the source)
- `RELEASE_NOTES_v2.1.0.md`; `scripts/test_all_packages.py`; `.github/workflows/publish.yml`, `test.yml`
- `packages/INTEGRATION_ARCHITECTURE_v1.0.md`: original dependency hierarchy (pre-v2.0.0)

**Published artifacts:** `https://pypi.org/pypi/<name>/json` and the published wheels, read December 31, 2026.

**Git history:**

- `3ce6af7` — `netrun-dee` 1.0.1: bundle the taxonomy inside the package
- `f180e1c` — `netrun-cache` 1.0.2
- `1bf7882` — `netrun-core` 2.0.0 consistency and tests
- `684416b` — `scripts/test_all_packages.py`
- `ee4bf9f` — `netrun-dee` to hatchling and the `netrun.dee` namespace, 1.0.0
- `b79fb79` — Gemini 2.0 to 2.5 Flash
- `9ebe2a2`, `fe71a7e` — release materials and `netrun-rbac` 3.0.0
- `f73c64b` — v2.0.0 namespace migration

**External references:**

- PEP 420 — Implicit Namespace Packages: https://peps.python.org/pep-0420/
- Hatchling build system: https://hatch.pypa.io/latest/
- FastAPI official documentation: https://fastapi.tiangolo.com/
- Casbin RBAC policy engine: https://casbin.org/
- structlog: https://www.structlog.org/
- PyPI: https://pypi.org/

**Internal cross-references:**

- `packages/INTEGRATION_ARCHITECTURE_v1.0.md` — inter-package integration contracts
- `packages/NAMESPACE_MIGRATION_GUIDE.md` — v1.x to v2.0.0 migration runbook
- `packages/CHANGELOG_v2.0.0.md` — complete change log for the namespace migration release

---

## Appendix A: Glossary

**PEP 420 / Namespace Package**: A Python packaging mechanism that allows multiple installed packages to contribute submodules into the same top-level namespace (e.g., `netrun`) without any single package owning a root `__init__.py`. Enables `from netrun.auth import ...` and `from netrun.config import ...` to coexist after separate `pip install` commands.

**Hatchling**: The build backend for the Hatch project management tool, recommended by PyPA for modern Python packages. Replaces `setuptools` for packages using `pyproject.toml`-native configuration.

**ECI (Emotional Configuration Index)**: A `netrun-dee` six-factor estimate of how likely an AI system configuration is to produce emotionally charged output.

**DEE (Digital Emotion Equivalents)**: Netrun's framework for representing, detecting, and producing emotional patterns in AI text. `netrun-dee` is its Python lexicon library.

**TenantEscapePathScanner**: A static analysis tool in `netrun-rbac` that scans Python source for SQLAlchemy queries missing tenant-filter predicates, producing findings suitable for CI/CD gating.

**TenantTestContext**: A `netrun-rbac` async context manager for writing contract tests that check cross-tenant data access is blocked at the database query level.

**MCP (Model Context Protocol)**: The protocol used by `netrun-dogfood` to expose Netrun product APIs to AI development environments (e.g., Claude Code).

_Last reviewed: 2026-12-31_
