# JMLR OpenReview Configuration

This repository contains JMLR's OpenReview configuration and guides for authors,
editors, reviewers, and contributors.

Contents:

- `site_config/`: OpenReview venue configuration source.
- `docs/roles/`: guides for each role in the journal.
- `docs/reference/`: public style-file and manuscript references.
- `docs/workflow/`: workflow, policy, and contributor documentation.
- `scripts/papers.py`: one command-line tool for screening, desk rejection,
  AE matching, production downloads, and assignment archiving.
- `tests/`: local validation tools and tests that do not require credentials.

Start with [docs/index.md](docs/index.md). Source changes should keep the
user-facing documentation and OpenReview configuration in sync.

This configuration requires OpenReview Journal 2.9.0 or later, including merged
PRs #3260, #3261, and #3274. The verified source revision is recorded in
[openreview_py.commit](openreview_py.commit). Use the
[operator guide](docs/workflow/operations.md) for paper operations.

Keep an official OpenReview checkout beside this repository. Install this
repository and its test dependencies once in a virtual environment:

```bash
git clone https://github.com/openreview/openreview-py.git ../openreview-py
git -C ../openreview-py checkout --detach "$(cat openreview_py.commit)"
python3 -m venv .venv
.venv/bin/python -m pip install -e "../openreview-py[test]"
.venv/bin/python -m pip install -e ".[test]"
```

Run these checks from the repository root before proposing changes:

```bash
.venv/bin/python tests/check_source_assembly.py
.venv/bin/python tests/check_docs.py
.venv/bin/python -m pytest tests/source
```
