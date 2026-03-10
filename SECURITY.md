# Security Declaration

## Code Safety
- ✅ No malicious code or backdoors
- ✅ No hardcoded credentials or API keys
- ✅ No dangerous system operations (no child_process, subprocess, os.system)
- ✅ Standard browser automation only

## Data Handling
- User credentials: Stored locally in SQLite (encrypted)
- Session data: Local cache only, no external transmission
- No data collection or telemetry
- All data remains on user's local machine

## Local Storage Details
- Session cookies: Stored in ~/.openclaw/data/jd/auth.db
- Search cache: Stored in ~/.openclaw/data/jd/cache.db
- Price history: Stored in ~/.openclaw/data/jd/history.db
- No cloud sync or remote storage

## Dependencies
- playwright>=1.40.0 (Mozilla official)
- Standard Python libraries only
- No third-party data collection libraries

## Permissions Required
- Local file system (for cache)
- Network access (for web automation)
- Browser control (via Playwright)

## Audit
Last security scan: 2026-03-10
Scan result: PASSED
No child_process or subprocess usage detected.
