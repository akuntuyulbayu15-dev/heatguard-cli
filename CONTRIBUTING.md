# Contributing to HeatGuard CLI

Thanks for your interest in improving HeatGuard. This project aims to
stay small, offline, dependency-free, and safe to run anywhere.

## Ground rules

- **Standard library only.** No new runtime dependencies. If a feature
  seems to need one, open an issue to discuss it first.
- **No network access.** The tool must keep working fully offline and
  must never send user data anywhere.
- **Safety first.** Changes to formulas, risk bands, or guidance tables
  need a cited source (for example NOAA, OSHA, or NIOSH publications)
  in the pull request description. When in doubt, choose the more
  conservative guidance.
- **Validate inputs.** Every new input needs range/type validation and
  a test for the invalid case.
- Be kind and constructive; see our [Code of Conduct](CODE_OF_CONDUCT.md).

## Development setup

Python 3.10 or newer is all you need:

```bash
git clone https://github.com/akuntuyulbayu15-dev/heatguard-cli.git
cd heatguard-cli
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

To try the CLI from the source tree:

```bash
PYTHONPATH=src python3 -m heatguard assess --temp-c 35 --humidity 60
```

Or install it in editable mode:

```bash
python3 -m pip install -e .
heatguard --help
```

## Making a change

1. Fork the repository and create a branch from `main`.
2. Make your change, keeping the `src/` layout:
   - `src/heatguard/core.py` — calculations and guidance (no I/O).
   - `src/heatguard/cli.py` — argument parsing, CSV reading, output.
3. Add or update tests in `tests/`. Formula changes need known-value
   tests (for example from the NOAA heat index chart).
4. Run the full test suite and a compile check:

   ```bash
   PYTHONPATH=src python3 -m unittest discover -s tests -v
   python3 -m compileall -q src tests
   ```

5. Update `CHANGELOG.md` under `[Unreleased]` and the README if the
   user-facing behaviour changed.
6. Open a pull request using the template. Describe what changed, why,
   and how you tested it.

## Reporting bugs and requesting features

Use the issue templates. For a wrong heat-index value, include the
exact command, the output you got, the value you expected, and the
source for the expected value.

## Security issues

Please do not report vulnerabilities in public issues. See
[SECURITY.md](SECURITY.md).
