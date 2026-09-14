# Checks

Use these checks when changing configuration, scripts, or documentation. They
run locally without venue credentials or access to a live OpenReview venue.

## Commands

Follow the [installation instructions](../../README.md), then run these commands
from the repository root.

The checks use `../openreview-py` by default. Set `JMLR_OPENREVIEW_PY_ROOT` to
the root of another official checkout when the repositories are not siblings.

| Command | Checks |
| --- | --- |
| `.venv/bin/python tests/check_source_assembly.py` | Checks required `site_config/` files and template references, including references to Journal source. |
| `.venv/bin/python tests/check_docs.py` | Checks that local links in Markdown point to existing files. |
| `.venv/bin/python -m pytest tests/source` | Runs the local configuration and script tests. |

## Source assembly

The source tree uses build-time placeholders such as:

| Placeholder | Expected Target |
| --- | --- |
| `{{MESSAGE_TEMPLATE_JSON:path}}` | `site_config/message_templates/path` |
| `{{WEB_FRAGMENT_JSON:path}}` | `site_config/web_fragments/path` |
| `{{EMAIL_TEMPLATE_JSON:path}}` | `site_config/email_templates/path` |
| `{{PYTHON_SCRIPT_JSON:path}}` | `site_config/python_scripts/path` |
| `{{PYTHON_SCRIPT_FILE:path}}` | `site_config/python_scripts/path` |
| `{{PYTHON_SCRIPT_CHUNK_FILE:path:start:end}}` | `site_config/python_scripts/path` |
| `{{NATIVE_JOURNAL_CALLBACK:process/path.py:callback:rendered}}` | `openreview/journal/process/path.py` in the pinned Journal checkout, containing exactly one function named `callback`; the build includes it as `rendered`. |
| `{{GLOBAL_SETTING_JS_JSON:path}}` | `site_config/global_settings/path` |
| `{{GLOBAL_SETTING_JS_FILE:path}}` | `site_config/global_settings/path` |

The source assembly check verifies that referenced files exist. It rejects
unknown placeholder kinds, malformed native callback declarations, and missing
or ambiguous native callback functions. It does not apply configuration to an
OpenReview venue.

## Where notification text lives

JMLR-authored notification subjects and bodies belong in
`site_config/email_templates/`. Keep scheduling, recipient selection, state
handling, and API calls in the callbacks. Use `EMAIL_TEMPLATE_JSON` to include
the email text when building the configuration. Standalone UI text may use
`site_config/message_templates/` when moving the text does not change behavior.
Browser code belongs in `site_config/web_fragments/` and uses
`WEB_FRAGMENT_JSON`; keep it separate from message text.

`tests/source/test_message_content_extraction.py` checks template rendering and
the assembled callbacks. A UI file may keep short labels beside the action they
describe when moving them would make the code harder to follow.

## Before review

Run all three commands above before requesting review.
Update docs when a source change affects visible role behavior, form fields,
buttons, status text, or permissions.

Script tests simulate API responses without contacting OpenReview. Compatibility
tests also run the installed Journal's form builders, permission helpers, and
resubmission-sharing code, recording API calls instead of sending them. These
tests require Journal 2.9.0 or later. JMLR-specific server permissions and matching
integrations need DEV evidence when safe execution is available. Unchanged native
Journal features are not standalone JMLR test obligations. Keep upstream library
tests and local adapter regressions; native transitions belong in the JMLR
integration journeys, not an additional comprehensive native feature matrix.
