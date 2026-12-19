# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [v0.8.0] - 2026-12-19

### Feat

- sync url with filter state so pages are shareable
- allow email settings to be customised per host via YAML config

## v0.7.0 (2026-11-22)

### Feat

- **config**: load settings from YAML file and .env

## v0.6.0 (2026-11-20)

### Feat

- add per-job alert cooldown to prevent email flooding

## v0.5.1 (2026-11-20)

### Fix

- drop min python version back down to 3.12

## v0.5.0 (2026-11-20)

### Feat

- replace requests with httpx2
- send failure-alert email on job failure
- add failures-only mode and upgrade to Python 3.14

### Fix

- move root_path to ASGI server level
- add SMTP timeout and warn on ssl+starttls conflict
- correct has_stdout/has_stderr off-by-one threshold
- correct misleading cleanup log messages and stale docstring
- preserve stdout/stderr link visibility in htmx partial updates

### Refactor

- ruff formatting changes
- extract shared table HTML into partial and URL-encode pagination

## [v0.4.0] - 2026-05-19

### Feat

- clean up old jobs in db automatically

### Fix

- do not show stdout or stderr buttons if there is no content
- long commands make the page unreadable

## [v0.3.0] - 2026-04-23

### Feat

- infer the name of the job automatically if not provided

### Fix

- revert how static files are served

### Refactor

- move css to sep file

## [v0.2.2] - 2026-04-23

### Fix

- use root_path-relative URL for htmx static asset behind reverse proxy

## [v0.2.1] - 2026-04-23

### Fix

- make all URLs reverse-proxy-safe and serve htmx locally

## [v0.2.0] - 2026-04-23

### Feat

- live filter updates via htmx partial reload
- server-side filtering, lazy output fetch, GET /jobs/{id}/output
- SIONCRONAICH_ENDPOINT and SIONCRONAICH_ROOT_PATH env vars

### Fix

- do not allow stdin
- dropdown text unreadable

## [v0.1.2] - 2026-04-22

## [v0.1.1] - 2026-04-22

### Fix

- **script**: execute commands via system shell

## [v0.1.0] - 2026-04-22

### Feat
- initial commit / a chiad oidhirp
### Fix
- **script**: execute commands via system shell
