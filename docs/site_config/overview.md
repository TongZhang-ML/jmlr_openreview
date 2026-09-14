# Configuration Source Guide

The `site_config/` directory contains the public JMLR settings, pages, messages,
and workflow additions. Environment builds and deployment steps are kept in
the private development repository.

See the [JMLR Site Configuration Guide](architecture.md) for a short description
of each feature area, its size, and its Python and JavaScript files.

## Source Areas

| Path | Purpose |
| --- | --- |
| `site_config/openreview.json` | Venue-level settings, request fields, and global configuration values. |
| `site_config/global_settings/` | JMLR venue landing, EIC landing, Production Editor worklist, and JMLR group data. |
| `site_config/invitations/` | JMLR form, assignment, and workflow changes. |
| `site_config/email_templates/` | Reachable JMLR policy messages and recruitment defaults. |
| `site_config/message_templates/` | Reusable non-email text and HTML inserted into workflow scripts or webfields. |
| `site_config/web_fragments/` | Executable JMLR browser fragments assembled into configured webfields. |
| `site_config/python_scripts/` | Python helpers included in OpenReview workflow scripts. |

## Invitation Paths

Invitation source paths use this shape:

```text
site_config/invitations/<group>/<invitation_name>/<section>/<file>
```

Common examples:

| Source prefix | OpenReview invitation |
| --- | --- |
| `site_config/invitations/venue/submission/` | `JMLR/-/Submission` |
| `site_config/invitations/venue/review/` | `JMLR/-/Review` |
| `site_config/invitations/venue/decision/` | `JMLR/-/Decision` |
| `site_config/invitations/reviewers/assignment/` | `JMLR/Reviewers/-/Assignment` |
| `site_config/invitations/action_editors/assignment/` | Checked JMLR Action Editor assignment behavior. |

Common section files:

| Source file | OpenReview section |
| --- | --- |
| `edit/reply.json` | Form schema, readers, writers, signatures, and instructions. |
| `edge/edge.json` | Edge invitation definition. |
| `process_functions/preprocess.py` | Validation before an edit is accepted. |
| `process_functions/process.py` | Actions after an edit is accepted. |
| `content_process_functions/process.py` | Meta-invitation content process script. |

## Global Settings And Templates

`site_config/global_settings/` contains JMLR-specific data and pages. OpenReview
provides the Author, Reviewer, Action Editor, and ordinary venue role consoles.
Important JMLR files are:

- The venue homepage uses the pinned native Journal webfield.
- `jmlr_eic_compatibility_landing.js`: five-tab EIC landing page.
- `production_editor_console_webfield.js`: manual jmlr.org publication worklist and authenticated row downloads.
- `groups/tracks.json`: ordered managed-track registry.
- `groups/production_editors.json`: private production-handoff role data.

`site_config/email_templates/` stores configurable workflow email bodies, grouped by recipient role:

- `author/*.txt`
- `ae/*.txt`
- `journal_request/*.txt`

`site_config/message_templates/` stores reusable non-email text inserted into workflow scripts.

## Venue Settings

`site_config/openreview.json` contains non-secret venue settings. The build
helper uses them when generating forms, pages, and workflow scripts.

| Setting | Current value |
| --- | --- |
| `official_venue_name` | Configured full JMLR venue name. |
| `abbreviated_venue_name` | `JMLR` |
| `request_form.submission_public` | `false` |
| `request_form.author_anonymity` | `false` |
| `request_form.AE_anonymity` | `true` |
| `request_form.submission_license` | `CC BY-SA 4.0` |
| `request_form.number_of_reviewers` | `3` |
| `request_form.action_editors_max_papers` | `9` concurrent active papers |
| `request_form.reviewers_max_papers` | `2` (`3` on dev as a test fixture) |
| assignment / review / discussion / recommendation / decision periods | `1 / 8 / 2 / 2 / 1` weeks |
| camera-ready / verification periods | `4 / 1` weeks |
| archived Action Editors / reviewers | `true / true` |
| expert / external reviewers | `true / true` |
| expertise model | `specter+mfr` |

`tests/source/test_settings_contracts.py` validates these defaults and the
intentional dev-only reviewer fixture override.

## Build-Time Includes

Invitation templates can include placeholders rendered by the private
integration repository's `scripts/build/site_config.py`.

Common placeholders:

- `{{DEV_JOURNAL_ID}}` and `{{PROD_JOURNAL_ID}}`
- `{{SITE_URL}}`
- `{{REVIEWERS_MAX_PAPERS}}`
- `{{MESSAGE_TEMPLATE_JSON:path/to/template.txt}}`
- `{{PYTHON_SCRIPT_JSON:path/to/script.py}}`
- `{{PYTHON_SCRIPT_FILE:path/to/script.py}}`
- `{{NATIVE_JOURNAL_CALLBACK:process/path.py:callback_name:rendered_name}}`

Build-time include targets must stay inside their corresponding `site_config/`
areas. `NATIVE_JOURNAL_CALLBACK` is the exception: it resolves a process file
inside the sibling pinned `openreview/journal/` package, requires exactly one
named callback, and embeds it under the supplied rendered name. Uploaded
OpenReview code uses the generated script text and cannot read files from this
repository later.

Deployment builds resolve the environment-specific support-request note id in
the private repository. Public-source validation must not require private ids or
an ignored local builder copy.

## Source Review Rules

- Keep user-facing labels, form fields, and side effects aligned with the workflow and role docs.
- Prefer focused source files for focused UI surfaces or process helpers.
- Keep policy-sensitive text in easy-to-find template or configuration files.
- Do not edit generated output as source; update the editable files in `site_config/`.
- Keep build-time include targets in the tree when adding template, Python, or JavaScript placeholders.
- Public source must not contain credentials, private support-request IDs, or local operator secrets.

## Validation

Run these checks after documentation or source changes:

```bash
python3 scripts/check_source_assembly.py
python3 -m pytest -c source_pyproject.toml tests/source
```

`scripts/check_source_assembly.py` verifies required source areas, placeholder
targets, and source-layout rules. The pytest command runs public source checks.
The private repository separately validates rendered builds,
environment configuration, apply plans, and private documentation links.
