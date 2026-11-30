# Configuration Source Guide

The public repository contains JMLR settings, form overrides, wording, and
small operational scripts.

| Path | Contains |
| --- | --- |
| site_config/openreview.json | Native Journal settings and JMLR form fields |
| site_config/global_settings/groups/production_editors.json | Private Production Editor role |
| site_config/invitations | JMLR review, approval, camera-ready, and publication metadata overrides |
| site_config/python_scripts | Shared JMLR callback helpers |
| site_config/email_templates and message_templates | JMLR wording |
| scripts/papers.py ae_matching | Native matching operation |
| scripts/papers.py production | Accepted-file and metadata exports |
| scripts/papers.py screening / deskreject / archive | EIC screening, reviewed desk rejections, and assignment archiving |

[Architecture](architecture.md) describes the remaining differences from Journal.
[Script operations](../workflow/operations.md) explains command usage.

Build-time includes resolve local templates and scripts. Native callback includes
resolve the sibling openreview-py checkout. For a Git checkout, the builder reads
the committed source at the pinned revision. Uploaded callbacks contain the
rendered source and run independently of the local checkout.
The build keeps Journal's review notifications and counters, and omits its
journal-wide release trigger. JMLR's paper-specific request starts release
at the expected reviewer count.

Run the [source checks](../workflow/checks.md) before handoff. Deployment builds
require Journal 2.9.0 or later with merged PRs #3260, #3261, and #3274. The
[verified revision](../../openreview_py.commit) records the tested source.
