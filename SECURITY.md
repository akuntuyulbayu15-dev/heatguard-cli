# Security Policy

## Supported versions

| Version | Supported |
| --- | --- |
| 0.1.x   | Yes       |
| < 0.1   | No        |

Only the latest release receives security fixes.

## Reporting a vulnerability

Please report security vulnerabilities privately through GitHub's
**private vulnerability reporting** for this repository
(Security tab → "Report a vulnerability"). Do not open a public issue
for a security problem.

Please include:

- A description of the issue and its potential impact.
- Steps to reproduce it (exact command and input, if applicable).
- The HeatGuard version (`heatguard --version`) and Python version.

You can expect an initial response within a few days. Once a fix is
available, we will coordinate disclosure with you and credit you in the
release notes if you wish.

## Design notes

HeatGuard is designed to minimise attack surface:

- Python standard library only; no third-party dependencies.
- No network access of any kind.
- No dynamic code execution (`eval`/`exec`), no shelling out.
- The only file read is the CSV path the user explicitly passes to
  `heatguard batch`; output goes to stdout only.
- All numeric inputs are range-validated before use.

If you find a way around any of these properties, that is exactly the
kind of report we want to receive privately.
