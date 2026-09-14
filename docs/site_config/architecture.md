# JMLR Site Configuration Guide

JMLR is a small layer over native OpenReview Journal. Its settings and forms
live in `site_config/openreview.json`; [lifecycle](../workflow/lifecycle.md)
and [script operations](../workflow/operations.md) own the workflow.

## Ownership

The [lifecycle role map](../workflow/lifecycle.md#roles) links the operating
instructions for authors, reviewers, AEs, EICs, and PEs. The
[EIC guide](../roles/editors-in-chief.md#paper-visibility) owns the distinction
between journal-wide EIC oversight and assigned-only AE access.

| Area | JMLR owner | Native Journal responsibility |
| --- | --- | --- |
| Visibility, tracks, resubmission access | Native settings in openreview.json | PRs #3260, #3261, #3274; paper readers and linked-paper sharing |
| Linked-resubmission admission | submission/preprocess.py; Submission preprocess overlay | Native previous-link validation and approved decision records; author Revision retains Journal defaults |
| AE matching | scripts/papers.py ae_matching | Quotas, matching configuration, score invitations, matcher service, assignment callbacks |
| Optional AE recommendations | submission/postprocess.py and ae_recommendation/preprocess.py; [author guide](../roles/authors.md#optional-ae-recommendations) | Native recommendation page, author permissions, preference edges and assignment eligibility checks |
| Assignment archive guard | scripts/papers.py archive; [operations](../workflow/operations.md#assignment-archiving) | Native assignment archive copies and score cleanup |
| Production downloads | scripts/papers.py production | Accepted root and attachment APIs |
| Screening and desk rejection | scripts/papers.py screening / deskreject; helpers/screening.py and helpers/deskreject.py | Native paper access, assignment records and Desk Rejection invitations |
| Production access | accepted/postprocess.py and production_editor_final_files.py | Native acceptance and EIC Revision |
| Publication metadata | camera_ready_template_fields.py and Publication_Metadata edge | Normal note and edge storage |
| Review threshold | review/content_process_functions/process.py | Review processing and decision invitation builder |
| Approval policy | decision/process.py, review_approval/process.py, automatic_eic_approval.py | Standard approval records and lifecycle callbacks |
| JMLR wording and camera-ready guidance | email_templates, message_templates, camera-ready callbacks | Native tasks, forms, delivery, deadlines |
| Reviewer onboarding wording | global_settings/journal_forms.json; reviewers/responsibility_acknowledgement overlay | Native form records, acknowledgement tasks and permissions |
| Annual EIC reminder | annual_eic_archive_reminder invitation, callback and email template; [EIC guide](../roles/editors-in-chief.md#annual-email-reminder) | Server-side cron execution and message delivery |

There are no JMLR browser pages, track registry, track eligibility callbacks,
batch-preparation invitation, or prior-round group
membership helper. Ordinary AE and reviewer assignment callbacks belong to
Journal; the matching script's returning-AE exception is described in
[assignment rules](../workflow/assignment-pages.md#returning-resubmissions).

Active JMLR forms, links, contact routes, and permission principals must not
use TMLR identity. Native comments, historical fixtures, and exact strings used
by localization adapters are not displayed policy. The upstream legacy
`Journal.update_solicit_review` utility hard-codes TMLR permission groups; JMLR
does not call it. Use the native invitation builder, not that legacy migration
utility, for JMLR reviewer invitations. Branding checks cover owned sources;
venue checks must also inspect stored forms and invitation permissions.

## Retained callbacks

Routine EIC submission and decision FYI emails stay off through Journal's
existing `eic_submission_notification` and `eic_decision_notification` settings
(the latter defaults to false). Required EIC action/approval notices and
explicitly designed reminders remain enabled. [Official Comment](../workflow/actions/official-comment.md#readers-and-notifications)
owns comment notifications and EIC visibility; no separate notification system
is used. Source checks and DEV settings readback verify these opt-outs without
sending test emails.

Each retained callback implements a JMLR requirement that is not a native
setting: optional zero-to-three AE recommendations, linked-resubmission admission, review threshold, approval automation, private decision wording,
encouragement-to-resubmit email wording, camera-ready materials and guidance,
or production access and metadata. Shared helpers contain only the calculations
and asynchronous waits required by those callbacks.

The source checker validates template includes. The source tests cover the
remaining behaviors and ensure retired surfaces are absent. Native generated
permissions must be verified in the post-merge integration run.
