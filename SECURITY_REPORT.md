# Security report

Self-review by the builder of this code, then a second review by a separate AI reviewer (docs/AUDIT.md), with automated tests. **No outside party has tested it.**

## What is protected, and how

| Threat | Defence | Evidence |
|---|---|---|
| Code from users or AI models | Only data is accepted. Strict schema, then core validation, then the renderer's own check | `test_hostile_storyboards`, `test_renderer_rejects_a_tampered_plan` |
| Shell and FFmpeg injection | Argument lists only, no shell. User text never becomes a filter or a path | code review |
| Path traversal | Ids are slugs, file names come from a fixed list, resolved path must stay in the store | `test_media_access_and_traversal` |
| Seeing other people's work | Owner check on every project, job and private episode; answers 404 | `test_projects_are_private_and_versioned`, `test_render_requests` |
| CSRF | `SameSite=Lax` cookie and an origin check on writes | `test_cross_origin_writes_are_refused` |
| Password guessing | scrypt, constant-time check, limits per address and per account | `test_login_is_rate_limited`, `test_password_guessing_is_limited_per_account` |
| Resource exhaustion | Body limit, tier quotas, active-job cap, engine slots, bounded scenes, render time, CPU, memory and file limits | `test_quota`, `tests/api/test_security.py` |
| Renderer reaching out | Child process without credentials, and without a network where Linux permits `unshare` | `pipeline.py` |
| SSRF | Users pick a provider name, never an address | schema |
| XSS | React escaping, no raw HTML, `nosniff` | code review |
| Uploads, SVG, zip bombs | There are no uploads | by design |
| Publishing bad content | Text screen, then a person must approve | `test_publishing_needs_review` |
| Secrets in logs | Redaction filter | `test_logs_are_redacted` |

## Found in the audit and fixed

| Severity | Finding |
|---|---|
| High | Requests without a length header skipped the body size limit |
| High | Anonymous visitors could start unlimited engine processes at the same time |
| Medium | The AI writer process received the session secret and database address |
| Medium | Login attempts were limited per address only |
| High | An account deletion could stop the render worker |
| High | A public episode could reveal the id of a private one |
| Medium | The daily producer passed server secrets to the AI writer |
| Medium | The animatic check ran outside the renderer's isolation |
| Low | A full rate limiter forgot everyone at once |
| Low | A malformed length header caused a server error |

## Remaining risks

- The renderer runs as the same system user as the worker, so its file access is limited by that user's rights. The supplied container narrows this. On a Mac there is no network isolation for it.
- The text screen is a word list. It misses things and sometimes refuses innocent ideas. Human review is the real control.
- Registering reveals whether an email is already used.
- Rate limits are per API process. Behind a proxy, set `FORWARDED_ALLOW_IPS` to the proxy's address, or all visitors count as one.
- There is no email sending, so no self-service password recovery. An operator runs `python -m chaosfactory reset-password <email>`.
- Dependencies have version ranges in Python and a lockfile in Node. There is no automated vulnerability scan in CI yet.
- The containers are built, started and used for one render in CI. They have not run in a real deployment.
