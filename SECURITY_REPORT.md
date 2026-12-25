# Security report

Audit date: 25 December 2026.

## Result

`PASS` for the text artifacts scanned by `scripts/security_scan.py`.

- 182 text files scanned.
- No OpenAI or Anthropic key pattern found.
- No generic credential assignment found.
- No bearer token found.
- No Roblox asset ID found in the public source pack.
- No personal user directory path found in the portfolio files.
- The text scanner excludes `.git` and does not claim to audit Git history.

Machine-readable output is in [reports/security_scan.json](reports/security_scan.json).

## Scope limits

The scanner excludes binary images, videos, Blender files, caches and virtual environments. These are not included in the public portfolio copy currently. If screenshots, videos or binary assets are added later, inspect their pixels and metadata before publication.

The audit did not rotate credentials. The source archives contained hardcoded credentials before redaction. Those credentials should be rotated if they were ever active outside the local archive.
