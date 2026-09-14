# Contributing

Use ordinary pull requests for JMLR OpenReview configuration and documentation
changes.

## Before Opening A Pull Request

1. Update the relevant role or workflow documentation when user-facing behavior changes.
2. Keep source changes in the matching `site_config/` feature area.
3. From the repository root, install `openreview-py` and its test dependencies,
   then run the checks from the public JMLR configuration subtree:

   ```bash
   python3 -m pip install -e ".[test]"
   cd openreview/journal_classical
   python3 scripts/check_source_assembly.py
   python3 -m pytest -c source_pyproject.toml
   ```

## Review Expectations

- A reviewer should be able to connect each behavior change to a role or workflow document.
- UI labels, form fields, status text, and permission-sensitive actions should be named explicitly in the pull request.
- Generated files, local caches, and temporary run output should not be committed.
