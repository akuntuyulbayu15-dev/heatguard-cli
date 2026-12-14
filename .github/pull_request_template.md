## Summary

What does this pull request change, and why?

## Related issue

Closes #

## Changes

-

## Safety / source notes

If this changes formulas, risk bands, or guidance values, cite the
source here (NOAA, OSHA, NIOSH, etc.) and explain why the new values
are at least as conservative.

## Checklist

- [ ] Tests pass: `PYTHONPATH=src python3 -m unittest discover -s tests -v`
- [ ] Compile check passes: `python3 -m compileall -q src tests`
- [ ] New behaviour is covered by tests, including invalid-input cases
- [ ] No new runtime dependencies (standard library only)
- [ ] No network access, no dynamic code execution, no shelling out
- [ ] README / CHANGELOG updated if user-facing behaviour changed
