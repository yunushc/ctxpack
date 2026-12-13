# Security Policy

## Supported versions

Security fixes are intended for the latest maintained version of ctxpack.

## Reporting a vulnerability

Please do not disclose an unpatched security vulnerability in a public issue.

If GitHub private vulnerability reporting is enabled for this repository, use the repository's **Security** tab to submit a private report.

If private reporting is unavailable, contact the repository maintainers privately through a verified contact method listed on the repository profile.

Do not include real credentials, private keys, or sensitive user data in reports.

## Security design

ctxpack aims to:

- Run locally without requiring an external service.
- Avoid executing scanned source code during static analysis.
- Exclude sensitive files and symlinks from project scanning.
- Avoid reading historical Git file contents during Git metadata analysis.
- Avoid modifying source files when generating context packages.

These safeguards reduce risk but do not guarantee that generated context is free of secrets. Review output before sharing it.
