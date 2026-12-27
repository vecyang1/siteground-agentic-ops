# Changelog

## Unreleased

- Align the default GoGeek inode quota with the 1,200,000 limit and parse visible renewal rows marked `Expired` with strict word boundaries.

- Harden pinned Novamira MCP runtime against ephemeral `npx` cache eviction:
  - Migrated `~/.config/siteground-ops/novamira-runtime.json` off the evicted `~/.npm/_npx/<hash>` cache path to the persistent owner directory `~/.config/siteground-ops/novamira-runtime` (`@automattic/mcp-wordpress-remote@0.3.5`).
  - Added `scripts/sync_novamira_runtime.py` (`--check` / `--force`) to provision, hash-pin, and readback-verify the persistent runtime without lifecycle scripts (`--ignore-scripts`).
  - Added `novamira_runtime_is_ephemeral` / `novamira_runtime_warnings` in `runner.py` and surfaced actionable remediation hints in `sites` warnings and `cron inspect` `safe_next_action` (`cli.py`).
  - Added regression coverage in `tests/test_novamira_runtime_sync.py`.

- Live portal statistics extraction, `quota sync`, and SSOT `quota intake` hardening:
  - Fixed OpenCLI `statistics` DOM reader in `opencli/siteground/_ui.js` (`readBodyText`) to resolve ordered SiteGround shell selectors (`.ua-app-content__page-wrapper`, `.ua-page-wrapper`, `main.sg-page-container`, `main`) rather than relying on the obsolete `.ua-page-wrapper` selector alone.
  - Hardened `parseStatisticsText` in `opencli/siteground/_schema.js` against chart Y-axis `0` false matches on `Program Executions` / `CPU Seconds` limits and added per-site `site_web_space:<domain>` (`GB`/`MB`) and `site_inodes:<domain>` extraction; re-pinned `_schema.js` and `_ui.js` SHA-256 digests in `PORTAL_PLUGIN_SOURCE_SHA256` and mapped OpenCLI `EMPTY_RESULT` to `portal_empty_result`.
  - Added `siteground-ops quota sync --plan <plan-id>` to pull live portal `statistics` via OpenCLI, convert per-site `MB` to `GB`, merge active UTC-month `cpu_seconds` ledger alerts, and persist a fresh snapshot to `~/.config/siteground-ops/quota_telemetry/<plan-id>.json`.
  - Added snapshot age tracking (`observed_age_hours`, `stale`, and >24h staleness warnings pointing to `quota sync`) to `quota check`.
  - Fixed `quota intake` persistence ordering in `cli.py` so alerts matched via `sites.json` or `PlanQuotaSnapshot` write their resolved `plan_id` into `quota_ledger.db` (making `quota ledger list --plan <plan-id>` accurate) and `--auto-triage` probes sibling sites matched via `snapshot.site_shares`.
  - Verified with 36/36 Node tests, 247/247 pytest tests, and live portal `statistics` + `quota sync` reads.

- Isolate test SQLite ledger to `tmp_path` across all pytest test suites:
  - Added autouse fixture in `tests/conftest.py` setting `OPS_QUOTA_LEDGER_PATH` to temporary database in `tmp_path`, preventing test runs from polluting user production database `~/.config/siteground-ops/quota_ledger.db` with mock `test-site` and `SHARED_PLAN_1` triage records.
  - Purged 108 test pollution rows from production `quota_ledger.db`.

- Harden OpenCLI portal `renewals` read and align browser profile in `siteground-ops`:
  - Filtered out page-bottom Payment Summary and Terms of Service consent checkboxes from `readRenewalCards` in `opencli/siteground/_ui.js` by requiring `Expires\s+` in the identity column, preventing false positive card extraction and `EMPTY_RESULT` parsing failures on `/billing/renew`.
  - Re-pinned integrity digest in `PORTAL_PLUGIN_SOURCE_SHA256` in `portal.py`.
  - Fixed `opencli_profile` in `~/.config/siteground-ops/sites.json` to active Chrome default profile `wg7phej7`.


- Fix Novamira MCP config discovery to include skill-scoped registries (`~/.config/novamira-ops/sites.json` and `novamira-ops/.mcp.json`):
  - Added `~/.config/novamira-ops/sites.json` and `internal-docs` to `NOVAMIRA_CONFIG_PATHS` in `runner.py`, aligning with global MCP hygiene (zero global MCP in `mcp_config.json`) and `wp_ops.py`'s `CONFIG_PATHS`.
  - Resolves `novamira_server_credentials` missing transport error during unattended `cron inspect` and `doctor` runs without needing manual `NOVAMIRA_MCP_CONFIG` environment exports.

- Extend `quota intake` to scan Spark Desktop SQLite (`messages.sqlite`) and parse `dos_attack` and `service_expiration` alerts:
  - Added `find_default_spark_db()` and `scan_spark_mail_threads()` so `scan_mail_threads()` automatically ingests SiteGround alerts from Spark Desktop when Apple Mail `Envelope Index` is absent or alongside it.
  - Added `dos_attack` alert detection (`QuotaSeverity.EXHAUSTED`) with support ticket URL extraction (`https://my.siteground.com/support/history/ticket/<id>`) and provider-domain filtering (`PROVIDER_DOMAINS`) across body and `searchLinks`.
  - Added `service_expiration` auto-renewal warning detection (`QuotaSeverity.WARNING`) and `QuotaStore` snapshot `plan_name` matching in `match_alert_to_config()`.

- Harden `cron inspect` against false-positive timeout storms on decoupled WordPress sites:
  - Extended Novamira `wp_remote_get` loopback probe timeout from 10s to 30s to accommodate accumulated queue processing spikes on decoupled sites.
  - Added automatic 0.5s backoff retry for transient execution bursts, ensuring stable verification receipts.
  - Exposed structured `cron_error` diagnostics for transparent observability into underlying `WP_Error` failures.


- Add `cron` subcommands (`inspect`, `decouple`, `rollback`) for safe Virtual WP-Cron decoupling and execution storm prevention:
  - Guarded decoupling: injects `define( 'DISABLE_WP_CRON', true );` before WordPress stop markers across both Novamira MCP and SSH/WP-CLI transports.
  - Fail-closed safety: enforces `--confirm-target <site_id>` and `--recovery-receipt <reason>` for any mutation; supports `--dry-run` inspection.
  - Atomic backups & auto-rollback: creates timestamped `wp-config.php.bak.<timestamp>` snapshots prior to edit; automatically rolls back if live HTTP readback verification fails.
  - Dedicated rollback command: `siteground-ops cron rollback <target>` allows instantaneous 1-second restoration to prior snapshots.
  - Pioneer canary deployed and verified on `vectory44-siteground`: Virtual WP-Cron successfully decoupled with HTTP 200 readback, direct `wp-cron.php` execution endpoint responsive (276ms latency), and remediation recorded in SQLite ledger.
  - 242 automated unit and integration tests passing green.

- Add `quota intake` and `quota ledger` subcommands with mail thread alert ingestion and SSOT SQLite persistence:
  - High-speed mail intake engine querying macOS Mail.app `Envelope Index` (<5ms) to scan for SiteGround hosting quota alert emails.
  - Multi-pattern alert metadata extraction: parses monthly CPU seconds exhaustion (100% limited / critical), 90%/100% Inode limits, program execution spikes, and performance reports.
  - Robust body parsing: extracts hosting plan name, base64 plan id (e.g. `TFEvK1ozb1BKUT09`), official SiteGround statistics and upgrade URLs, and affected sibling websites, handling clean HTML extraction when plain text parts are empty and stripping style/script blocks.
  - Persistent SQLite SSOT ledger (`~/.config/siteground-ops/quota_ledger.db`): stores `quota_alerts`, `triage_snapshots`, and `remediation_records` with conflict deduplication and querying CLI (`siteground-ops quota ledger {list,show,history}`).
  - Automated triage trigger: `--auto-triage` automatically initiates deep multi-site diagnostics across sibling sites matching the detected plan upon alert intake.
  - Registered verified daily cadence card `CAD-20260914-siteground-quota-sentinel` (72/72 cards passing `--strict`).
  - 237 automated unit and contract tests passing 100% green with 0 public hygiene leaks.

- Add `quota` subcommands (`check`, `diagnose`, `triage`, `clean`, `record`) with
  first-principles diagnostic and remediation engine:
  - Multi-channel telemetry parsing SiteGround portal statistics (inodes, web space,
    hourly executions peak, CPU seconds alert).
  - In-depth Novamira MCP and SSH site probing (identifying `upgrade-temp-backup` stale
    inodes, `wp-staging` directories, top plugin consumers, `/home/customer/.opcache`,
    virtual `wp-cron` avalanches with heavy hook frequency, dynamic cache configuration,
    unauthenticated XML-RPC exposure, and crawler/facet query storms via access logs).
  - Holistic multi-site plan triage synthesis: automatically discovers and probes all
    configured sites sharing a hosting plan, detecting orphaned staging sites
    (`staging2.*`), cumulative inode consumers, and generating prioritized remediation
    strategies (`BOT_SCRAPER_DEFENSE`, `INODES_RECLAMATION`, `CRON_STABILIZATION`,
    `SECURITY_HARDENING`).
  - Safe closed-loop remediation (`quota clean`): strictly restricted to allowed
    subdirectories (`upgrade-temp-backup`, `wp-staging`, `cache`), supports `--dry-run`
    inspection, and fails closed without `--confirm-target` and `--recovery-receipt`.
    Implements recursive PHP deletion via Novamira MCP and robust `find -delete` over SSH.
  - Public repository hygiene: enforced strict placeholder hostnames across all test
    fixtures, protecting public tree from real domain leaks.

- Standardize `siteground-ops` skill documentation with `## Skill Metadata` and
  `## Gotchas`. Add gotcha warning that staging targets (`*.sg-host.com`) are
  mutable scratchpads that must never have their current identity inferred from
  historical task logs (e.g. `vectory43.sg-host.com` serving as Bokksu's `design-md`
  mock page). Enforce live runtime probing per `starting-with-readiness` and
  `skill-creator` principles. Update staging profile labels in `sites.json`.

- Add `onboard` and `cache-status` subcommands, plus Novamira transport support
  for `cache-purge`. Enables full agentic diagnostics and readiness verification
  for newly provisioned SiteGround sites without requiring immediate SSH access.
  Fix `CACHE_PURGE_PHP` void return handling for `sg_cachepress_purge_everything()`,
  enforce fail-closed validation on purge outcomes, capture HTTP error headers
  in `probe_public_cache_headers()`, and synchronize `SKILL.md` command documentation.

- Stop the oversized-bridge-stream test from racing a wall clock. It pinned
  `NOVAMIRA_TIMEOUT_SECONDS` to 0.5s while the happy path measures 0.26-0.35s,
  so the byte guard and the deadline were in a 1.5x race and the deadline
  sometimes won -- reporting `TimeoutExpired` where the test demanded
  `output limit`. It failed about one isolated run in six and both parameters
  under full-suite load, which is the worst kind of gate: red often enough to
  train a reader to scroll past `FAILED`, green often enough to survive review.
  The product code was never wrong. Note what the budget was actually racing:
  the `[stderr]` case trips its 64 KB limit on the *first* read and failed too,
  so the cost is child interpreter startup, not the read loop, and no amount of
  tightening the loop would have helped. The budget is now 10s with the
  reasoning recorded beside it, because the next reader's instinct will be to
  tighten it again. The child still sleeps well past the trip, so the guard is
  the only thing that can raise, and a regression still fails -- as DID NOT
  RAISE rather than as a wrong error. Mutation-checked both directions:
  disabling the guard turns both parameters red, restoring it turns them green,
  and the fixed test passed 10 consecutive isolated runs plus two full suites.

- Fix the candidate sandbox, which could never execute the CLI it was built to
  grade. `profile_inventory` and `offline_doctor` run the entry point under
  `sandbox-exec`, and the profile allowed `process-exec` on Bun only, while the
  entry point is a symlink into `node_modules`. Every `apply` would have refused
  with `profile_inventory_failed`; nothing caught it because the fakes stand in
  for the sandbox and the version pin meant `apply` had never once run for real.
  Three rules were missing: exec on the path the CLI is *called* by as well as
  the one it resolves to, `file-read-metadata` on each directory between HOME
  and an allowed path (Node realpaths its main module and lstats every
  component, which EPERMs under a blanket HOME deny), and read access to the
  package's own declared dependencies. Content denies, the sensitive-path
  denies, and `(deny network*)` are unchanged.
- Review and adopt `@novamira/cli` 1.1.0 (published 2026-08-11); the reviewed
  pin moves from 1.0.3. Evidence: npm SRI and signature/provenance both verify;
  no new dependencies (`commander ^14` only), no install scripts, `node >=22`
  unchanged; the only network host in `dist/` is still the npm registry; the
  required Novamira server version is unchanged at 1.11.1. It adds an OAuth
  device grant, and profiles gain an *optional* `clientGrant` field that older
  profiles are explicitly documented to omit -- so adopting it migrates nothing.
  The one-way note: a profile written by 1.1.0 carries a key 1.0.3's validator
  rejects, so a downgrade after a profile write would need the profile rewritten.
- Grade the installed package against the versions review has cleared, not
  against the registry's latest. Once upstream shipped 1.1.0 the check reported
  `installed_version_requires_review:1.0.3` about a package that had been
  reviewed and verified -- a blocker that named the wrong thing and could only
  appear when a second, real blocker was already firing.
- Treat an unreachable npm registry as *no verdict*, not as a failed check. Five
  of fifteen daily runs had failed on the resolver rather than on the package
  (`urlopen error [Errno 8]`, and a 120s npm timeout), and the lane reported
  both as `check failed`. The registry read now retries a transport failure
  three times with backoff -- never an HTTP status, which is an answer -- and an
  exhausted retry exits `75` (EX_TEMPFAIL) with `novamira_registry_unreachable`.
  The lane exits 0 on it and records `no_verdict_streak`, so a dropped lookup
  stays quiet while a real outage becomes a number that climbs.
- `_verify_npm_signatures` raises on a timeout instead of returning `False`. The
  same `False` means "this release has no provenance", and a slow link is not
  evidence about a signature.
- Carry OpenCLI's own failure condition into the portal receipt. Every portal
  failure reported `portal_read_failed` with a remedy naming the SiteGround
  login, while the live failure was a disconnected browser bridge -- a correct
  remedy sitting one line below a wrong diagnosis. `PortalError` now carries the
  condition, and only conditions with an observed adapter sample are mapped.
- Close the last gap between the portal inventory and the local profiles: the
  one remaining unprofiled site is now registered as `portal_only`, so its
  Site Tools links and `wp-admin` work while it has no read transport. It has
  none because it answers 404 on `/wp-json/mcp/novamira` and sits on a different
  hosting account from the one SSH-enabled profile -- measured by listing that
  account's document roots, not assumed from the shared-hosting layout, which
  turns out to expose exactly one site plus its staging copy per account.
  Giving it a read transport needs the Novamira MCP plugin installed or its own
  SSH credential; both are provider-side writes and neither is this tool's call.
- `belovedpals-siteground` moves from `portal_only` to `novamira_mcp`. Its MCP
  server and credential already existed and the site answers
  `/wp-json/mcp/novamira`; the profile was simply stale, so the site had been
  listed as unreadable while `doctor` and `inventory` both work against it.

- Relicense from MIT to AGPL-3.0-or-later. The realistic way an ops tool gets
  taken proprietary is a hosted dashboard running a modified copy, which
  distributes nothing and so never triggers plain GPL; AGPL section 13 covers
  it. Dependencies stay compatible and unvendored -- OpenCLI is Apache-2.0,
  `paramiko` is LGPL-2.1-or-later, both one-way compatible into AGPL-3.0.
  Commits already published under MIT remain MIT for anyone who fetched them;
  the change binds from here forward.
- `gnu.org` and `fsf.org` join the public-repo hostname allowlist, because the
  license text names them. Allowlisting beats excluding LICENSE from the scan:
  a carve-out is how a gate stops grading the tree it claims to cover.
- Add `siteground-ops wp-admin <site-id-or-domain>`: signs into one exact
  WordPress application through SiteGround's own single-use autologin API
  (`/v1/auth/wordpress/autologin/<site-id>/<app-id>`), the mechanism behind the
  portal's "WordPress Admin" button. No WordPress password is involved or stored.
- Add read command `opencli siteground wp-apps` and the plugin's first write
  command `opencli siteground wp-login`. Access is now declared per command and
  the readiness gate checks it, so a command that drifts from read to write
  cannot keep passing.
- The minted autologin URL is a working administrator credential. It is fetched,
  validated for host/scheme/shape, and consumed inside the browser, so it never
  reaches the CLI process, stdout, or a receipt. A contract test asserts no
  command declares it as an output column, and there is no flag to print it.
- Follow the login in a new tab rather than navigating the bound portal tab.
  The adapter session is bound to `siteground.com`, so navigating it to the
  customer domain detached the target mid-flight.
- Refuse ambiguity instead of guessing: the WordPress application id is read
  from the portal (it is not always `1`), a site with a staging copy is refused
  until `--app` names one, and `admin_host` is tracked separately because every
  application reports the *site's* domain.
- Distinguish outcomes: `refused` (nothing minted, exit 2), clean failure
  (exit 1), and `unknown` (exit 3, do not repeat — a login may exist). Reads
  retry once on a dropped browser bridge; `wp-login` never retries.
- The login tab opens in the background by default; `--foreground` raises it.
- Surface OpenCLI's own refusal text instead of a generic non-zero status, by
  reading both its JSON and YAML error envelopes.
- Fix a stale `PORTAL_PLUGIN_SOURCE_SHA256` pin for `_ui.js` and `renewals.js`
  that had been reporting the registered plugin as `source_invalid` and was
  failing six registration tests.
- Fix a stale `_ui.test.mjs` selector expectation.
- Fix `renewals`, which had been reporting every card with an empty term, rate,
  and total. The cause was the card boundary, not the labels: the checkbox's
  nearest matching ancestor spans only the identity column, while SiteGround
  renders the offered term and the displayed total in two sibling columns of the
  same row. The page now returns the three column texts verbatim and `_ui.js`
  parses them, so the parsing is covered by tests against captured page text
  instead of living in an evaluate() string no test can run.
- Restore the renewal completeness guard on top of that fix, scoped so it cannot
  invert the account's posture: an unticked card is a complete, valid reading,
  never an incomplete one. This account deliberately renews nothing and starts a
  new plan at BFCM for the discount, so an all-`false` page is the expected
  steady state. Only a genuinely unreadable card is refused, and the refusal
  names the missing fields and states that it is a read failure, not a renewal
  setting.
- Refuse an unreadable selection instead of reporting it as `false`. If a card's
  `aria-checked` and its underlying input disagree, the row is refused, because
  reporting `false` would claim "nothing renews" without having read it.
- Give `wp-login` a browser budget that fits a real login. OpenCLI caps a browser
  command at 60s by default, under the 30-40s a healthy login takes, so the
  command aborted mid-flight on a slower site and reported `wordpress_login_failed`.
  The adapter command exposes no `--timeout` flag -- OpenCLI's own timeout hint
  names one that does not parse -- so the budget is set through
  `OPENCLI_BROWSER_COMMAND_TIMEOUT`, and the subprocess budget is derived from it
  plus the browser connect allowance so the two cannot race.
- Treat OpenCLI's own timeout on a write as `unknown`, not a clean failure.
  It exits non-zero like any refusal, so it was reported as
  `wordpress_login_failed` / `not_applicable` with a `safe_next_action` that
  invited a retry -- and a retry mints a second single-use administrator
  credential. A timeout is now detected from the error envelope's `TIMEOUT` code
  and surfaces as `mutation_state: unknown`, exit 3, "do not repeat".
- Extend the timeout-budget invariant to every portal command, not just
  `wp-login`. The wrapper's default 45s sat *below* OpenCLI's 60s browser cap,
  so for the eight ordinary reads the wrapper always fired first and an
  attributable timeout arrived as an opaque "did not complete". The subprocess
  budget is now derived from the browser budget inside `_run`, so the two cannot
  be set independently, and the test grades all nine commands.
- Add `scripts/e2e-wp-admin.py`: a gated live check that signs in for real and
  measures the login against the configured budget. That margin is the thing no
  offline test can see, and its erosion is what caused the abort above.
- Add `tests/test_public_repo_hygiene.py`. This repository is public, so a
  fixture naming a real customer site is a permanent disclosure that looks
  exactly like a fixture naming a fake one. The gate inverts the question --
  every hostname must be in an allowlist -- rather than listing the real domains
  it defends against, which would republish them and would only catch today's
  list. It found one real domain that a name-by-name scan had missed.

## [2026-11-07] - 2026-11-07

### Maintenance
- Auto-sanitize privacy files and local paths (`4b32b58`)

## [2026-10-04] - 2026-10-04

### Fixes
- Update _wp.js sha256 lock digest (`70ae6c9`)

### Documentation
- Add .env.example and mark mock domain annotations (`08e1360`)

## [2026-09-22] - 2026-09-22

### Documentation
- Add sg-cachepress lazyload bypass gotcha citing Choosing the Rung (`edaed41`)

## [2026-09-14] - 2026-09-14

### Documentation
- Add virtual wp-cron decoupling and stabilization runbook (`9b0fd33`)

## 0.2.0 - 2026-08-09

- Added exact-site Novamira MCP fallback for read-only `doctor` and `inventory`, including Novamira-only profiles when SSH keys are unavailable.
- Added explicit `--transport auto|ssh|novamira`, visible transport receipts, fixed read-only PHP programs, bounded bridge execution, and mandatory `home_url()` parity.
- Pinned the Novamira bridge to a locally verified `mcp-wordpress-remote@0.3.5` runtime receipt instead of its generic `@latest` fallback; runtime, bridge, and exact-server readiness now fail closed.
- Enforced stdout/stderr limits while streaming, terminated the bridge process group on overflow, and converted malformed SSH owner files into structured fallback readiness.
- Normalized inventory with stable plugin/theme `id` fields and separate core/plugin/theme cached-update timestamps; left unproven WP-CLI cache availability as `null` instead of false.
- Preflighted explicit SSH selection and stopped Novamira-primary profiles from advertising optional SSH fields as a usable transport.
- Kept cache purge and every mutation SSH/WP-CLI-only; runtime SSH failures never trigger hidden cross-transport retries.

## 0.1.1 - 2026-08-09

- Refreshed the Novamira owner baseline only after successful post-update readback and included it in rollback verification, preventing the updater from flagging its own manifest/lock changes as user edits.
- Missing owner baselines now fail closed; a one-time explicit baseline command is required before unattended updates on a new machine.

## 0.1.0 - 2026-08-09

- Added the configuration-driven `siteground-ops` CLI for strict SiteGround SSH/WP-CLI diagnostics and guarded cache operations.
- Added JSON receipts, explicit target/recovery gates, redacted diagnostics, and fail-closed unknown mutation handling.
- Added provenance-aware Novamira CLI checks and updates with staged offline doctor validation, exact Bun command enforcement, profile preservation, and owner-file rollback readback.
- Added runtime symlink discovery and a symlink-safe launcher without storing credential values.
- Hardened Novamira updates with npm signature/provenance verification, pinned artifact installation, exact package-tree rollback, topology validation, fail-closed doctor parsing, scrubbed sandboxed candidate checks, and a process lock.
- Added the reviewed-release-only LaunchAgent lane (`com.vec.siteground-novamira-cli-updater`) with JSON status receipts; local `novamira-ops` edits remain untouched.
- Hardened SiteGround readback and receipts: HTTPS-only public URLs, target-bound cache identity checks, dot-path rejection, explicit update-check failures, and key-aware secret redaction.
