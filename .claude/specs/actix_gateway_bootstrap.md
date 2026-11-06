# Actix gateway bootstrap

## Overview
Replace the Cargo greeting with a runnable Actix Web server. This first slice exposes only the
already-required health endpoint; Auth controllers and the worker API have no usable contracts yet.

## Requirements
- REQ-1: `GET /health` returns HTTP 200 and JSON `{"status":"ok"}` without credentials or dependencies.
- REQ-2: Read `GATEWAY_BIND_ADDR` from the environment, defaulting to `127.0.0.1:8080`. Reject malformed,
  empty, or non-Unicode values at startup. IPv4 and bracketed IPv6 socket addresses are supported.
- REQ-3: Use Actix's server lifecycle and graceful shutdown. Log startup, failures, and request status,
  duration, and incoming `traceparent`; do not log URLs, query strings, bodies, or authorization headers.
- REQ-4: Provide an OpenAPI contract, an example environment file, a non-root Docker image, and a root
  Compose service. Container binding is `0.0.0.0:8080`; the published host port binds to loopback.
- REQ-5: Test the health contract, unsupported methods, unknown paths, and configuration parsing.
- REQ-6: No business routes, proxy forwarding, authentication implementation, database, or broker in
  this slice. No shared contract changes or automatic commit/push.

## Interface
- `GET /health`: public liveness only, not readiness of Auth or worker services.
- Unknown routes: 404. Unsupported methods on `/health`: 405.
- `GATEWAY_BIND_ADDR`: IP and port, default `127.0.0.1:8080`.
- `RUST_LOG`: logging filter, default `info`.
- Parent Compose `GATEWAY_PORT`: published host port, default `8080`; container port remains `8080`.
- `cargo run --locked`; root `docker compose up --build`.

## Behaviour
Configuration and bind failures are logged and exit nonzero. No fallback to another address after
invalid configuration. All runtime configuration comes from the environment; `.env.example` is a
reference and is not loaded implicitly. No requests are sent to Auth or worker services.

## Plan checks
- Auth bypass: only the public health route is installed; no unauthenticated forwarding exists.
- Dependency outage: health uses no external services. Do not add a placeholder broker or database.
- Secret leakage: use a restricted access-log format instead of the default request-line format.
- Container mismatch: build and run against the same Debian release; run as an unprivileged UID.
- Port collision: another local process may already own 8080. Provide a configurable Compose host
  port and verify on an unused port without stopping unrelated services.
- Rust source analogue: the service has only `src/main.rs`; use Actix's official server and test APIs,
  with a small controller module rather than unused service/repository layers.

## Test cases
- TC-1 (REQ-1): health returns the documented status, content type, and body with no credentials.
- TC-2 (REQ-5/6): POST health is rejected and an unknown path returns 404.
- TC-3 (REQ-2): accept IPv4/IPv6 addresses; reject empty, hostname-only, and invalid-port input.
- TC-4 (REQ-2/3): start the real process on a custom port, call health, and stop it with SIGTERM;
  invalid configuration and an occupied bind address fail without starting a listener.
- TC-5 (REQ-3/4): build and start the Compose container, verify health and non-root execution,
  and confirm a query-string/authorization sentinel is absent from access logs.
