# Release Audit Prompt

Use the fuck-my-shit-mountain skill in **release mode**.

Shared setup, coverage, report template, HTML, and lint rules live in `references/report-format.md`; load that reference before producing the report.

Focus on whether this project can be safely released, installed, upgraded, and rolled back.

## Audit Areas (see principles 9.1–9.3: Configuration & Environment)

### CI/CD Pipeline
- What checks run in CI? (lint, typecheck, test, build, security scan)
- Are there gates before merge? Before release?
- Build matrix (OS, architecture, language version)
- Artifact caching and reproducibility
- CI speed — does it discourage frequent releases?

### Versioning
- Version scheme (semver, date-based, commit-based)
- Version defined where and how
- Pre-release handling (alpha, beta, rc)
- Version bump automation
- Breaking change detection
- Changelog generation

### Build & Artifacts
- Build script correctness and determinism
- Dependency vendoring or lockfile
- Artifact naming and storage
- Checksum / signature generation
- SBOM generation
- Binary / package provenance

### Repository Hygiene and Temporary Artifacts
- Inventory tracked paths with `git ls-files -z` before filtering generated/build/dependency directories. Check status for new files and `git ls-files -ci --exclude-standard -z` for tracked files that also match ignore rules; an ignored tracked file is a lead, not proof that it should be removed.
- Look for abandoned probe/debug scripts, raw logs, transient screenshots, caches, local environment files, dependency installs, redundant report copies, and reproducible build output accidentally tracked or staged. Distinguish current task output from pre-existing files.
- Trace each candidate's consumers in tests, build/release commands, documentation, packaging, and CI. Confirm whether it is reproducible, has an intentional retention policy, or is required for offline/distribution workflows.
- Preserve purposeful fixtures, regression snapshots/golden files, migrations, lockfiles, documentation images, vendored code, and intentionally shipped prebuilt assets. Directory names, file extensions, generated origin, or being unreferenced by source imports alone do not establish clutter.
- Check ignore rules against outputs tools actually produce. Missing ignore coverage and already tracked unwanted output are different problems; adding `.gitignore` alone cannot resolve the latter.
- Report concrete cost or risk, such as clone/package size, noisy diffs, conflicting copies, accidental local configuration, or sensitive data exposure. Use observed sizes/records where available; do not invent measurements or escalate severity based on file count alone.
- Recommend narrowly scoped removal/untracking, ignore patterns, or an output/retention policy, naming the files and coverage/assets to preserve. Inspect staged scope when implementation is requested; do not remove existing assets during an audit.

### Installation
- Install script safety (no curl-bash without verification)
- Package manager registration (npm, cargo, pip, docker)
- Minimum supported version documentation
- Dependency resolution and conflicts
- First-run experience

### Upgrade Path
- Data migration (schema, config, state format)
- Backward compatibility period
- Deprecation policy
- Config file format migration
- State / database migration rollback

### Rollback
- Can a release be rolled back?
- Is the previous artifact available?
- Data migration reversibility
- Config migration reversibility
- Rollback testing

### Deployment
- Dockerfile quality (multi-stage, layer caching, non-root user)
- Service definition (systemd, launchd, kubernetes)
- Environment variable configuration
- Health check endpoint
- Startup probe, readiness probe, liveness probe
- Resource limits

### Compatibility
- API versioning strategy
- Breaking change communication
- Documentation of compatibility guarantees
- Deprecation notice period

## Rules

1. Focus on practical release risks, not hypothetical edge cases.
2. For each issue, include the user impact and a specific validation step.

## Finding Format

Use the common fields in `templates/issue-card.md` and the format rules in `references/report-format.md`. Specialized evidence supplements those fields; it does not replace them.

Include these additional details when they help substantiate a finding:

- Release risk:
- User impact:
- Better release process:
- Validation step:
