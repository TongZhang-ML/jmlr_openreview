# JMLR Site Configuration Guide

JMLR uses the OpenReview Journal workflow. The files in [site_config](../../site_config)
choose Journal settings and add JMLR-specific forms, callbacks, and messages.
This guide compares the current source with the [pinned Journal revision](../../openreview_py.commit).
The [role guides](../index.md#roles) explain how to do each task.

## Key differences from OpenReview Journal

| What it controls | Default Journal | What JMLR configures or adds | Source |
| --- | --- | --- | --- |
| Paper access and identity | The request form defaults to public submissions, anonymous authors, named Action Editors (AEs), and reviewer identities visible to peer reviewers. | JMLR keeps paper forums private, including after acceptance. AE access follows paper assignments. Reviewers can see author names, and their own identities remain hidden from peer reviewers. | [Journal defaults][journal-defaults], [Journal readers][journal-readers], [JMLR settings][jmlr-settings] |
| Submission form and AE suggestions | Journal supplies the submission form and an AE suggestion task with a minimum of three suggestions. The request form starts with no tracks. | JMLR configures Regular, OSS, and Award tracks and fields for a code URL, cover letter, and supplement. Authors can suggest zero to three AEs after submission while assignment proceeds. | [Journal forms][journal-submission], [Journal suggestions][journal-suggestions], [JMLR settings][jmlr-settings], [JMLR suggestion callback][jmlr-suggestions] |
| Submission license | The request form defaults to CC BY-SA 4.0. | New submissions use CC BY 4.0, matching the license on published JMLR papers. | [Journal defaults][journal-defaults], [JMLR settings][jmlr-settings], [JMLR publication agreement](https://www.jmlr.org/forms/jmlr-license-agreement-2017.pdf) |
| Screening and approval | Journal keeps the handling AE anonymous to authors during screening and on an AE desk rejection. After approval for review, it shows the AE's name when AE anonymity is off. Journal supplies the EIC approval tasks. | JMLR automatically records EIC approval for AE desk rejections and decisions by default. Changing either setting requires rebuilding and reapplying the configuration. EICs handle individual approval tasks in the console. | [Journal assignment][journal-assignment], [Journal review approval][journal-screening], [Journal desk rejection][journal-desk-approval], [Journal decision approval][journal-decisions], [JMLR settings][jmlr-settings], [JMLR desk rejection callback][jmlr-screening], [JMLR decision callback][jmlr-approvals] |
| Review counts and rating | Journal uses a journal-wide review count, normally three, to start the next review stage. It supplies reviewer assignment, peer sharing, reviewer rating, and Official Recommendation. | JMLR starts at three and lets the AE or an EIC choose one, two, or three for a paper. The count controls assignment completion, peer sharing, and the start of rating. Decision opens after the first active review. JMLR uses an eight-week review period and skips Official Recommendation. | [Journal defaults][journal-defaults], [Journal review callback][journal-review], [JMLR settings][jmlr-settings], [JMLR reviewer count setup][jmlr-target], [JMLR review workflow][jmlr-workflow], [JMLR review callback][jmlr-review] |
| Decisions and linked resubmissions | Journal supplies the three decision choices and an optional major-revision checkbox. It shares eligible prior-round material with the incoming AE. | JMLR labels the checkbox **Reject with encouragement to resubmit** and requires it on an approved rejection before creating a linked submission. A private **Previous reviewers** note identifies who reviewed the preceding round. JMLR records an availability and pending-review exception for those reviewers on the new paper, including after the previous assignments are archived. The assigned AE chooses reviewers. | [Journal decision form][journal-decision-form], [Journal prior-paper sharing][journal-prior], [Journal assignment checks][journal-reviewer-assignment], [JMLR settings][jmlr-settings], [JMLR admission check][jmlr-resubmission], [JMLR previous reviewers][jmlr-prior] |
| Camera-ready material | Journal opens an author revision task and an AE verification task. The default author due date is four weeks. | JMLR asks for a final PDF and an optional PDF or ZIP supplement. It gives the author and AE paper-specific LaTeX metadata, including the handling editor and a publication month one calendar month after acceptance. Authors can still upload after the due date. OpenReview sends overdue reminders. | [Journal defaults][journal-defaults], [Journal camera-ready forms][journal-camera], [JMLR upload form][jmlr-camera], [JMLR overdue reminders][jmlr-camera-reminders], [JMLR LaTeX metadata][jmlr-latex] |
| Production handoff | Journal records final acceptance after the AE verifies the camera-ready files. | JMLR grants Production Editors access to final files and stores publication metadata privately. The script filters by final acceptance date and sorts by paper number. It exports the PDF, optional supplement, and metadata for publication on jmlr.org. | [Journal verification callback][journal-verify], [JMLR file permissions][jmlr-production-access], [JMLR publication metadata][jmlr-handoff], [Production script][jmlr-production] |

## Scripts and branding

JMLR uses Journal's browser pages. Its [operator scripts](../workflow/operations.md)
also run native operations. Use **scripts/papers.py ae_matching** for batch
matching and **scripts/papers.py production** for accepted-file exports.
JMLR's matching script normally returns a linked resubmission to its previous
AE if eligible. [Journal matching][journal-matching], [JMLR matching script][jmlr-matching]

The settings also provide JMLR names, recruitment text, and reviewer
acknowledgement wording. JMLR's annual archive reminder asks EICs to check for
completed assignments. [JMLR journal forms][jmlr-forms], [Annual reminder][jmlr-reminder]

Active JMLR forms, links, contact routes, and permission principals must not
use TMLR identity. Native comments, historical fixtures, and exact strings used
by localization adapters are not displayed policy. The upstream legacy
`Journal.update_solicit_review` utility hard-codes TMLR permission groups; JMLR
does not call it. Use the native invitation builder, not that legacy migration
utility, for JMLR reviewer invitations. Branding checks cover JMLR's sources;
venue checks must also inspect stored forms and invitation permissions.

## EIC notification settings

Journal defaults to off for routine submission and decision notifications
to Editors-in-Chief. JMLR uses those defaults and keeps required approval
notices and scheduled reminders. [Journal defaults][journal-defaults],
[JMLR settings][jmlr-settings], [Official Comment notifications](../workflow/actions/official-comment.md#readers-and-notifications)

The source checker validates template includes. The source tests cover the
remaining behaviors and ensure retired surfaces are absent. Native generated
permissions must be verified in the post-merge integration run.

[journal-defaults]: https://github.com/openreview/openreview-py/blob/0622c7ea5fe5d7bdfea8f98a0869a3dc6c6bb8cd/openreview/journal/journal_request/journal_request.py#L135-L175
[journal-readers]: https://github.com/openreview/openreview-py/blob/0622c7ea5fe5d7bdfea8f98a0869a3dc6c6bb8cd/openreview/journal/journal.py#L963-L981
[journal-submission]: https://github.com/openreview/openreview-py/blob/0622c7ea5fe5d7bdfea8f98a0869a3dc6c6bb8cd/openreview/journal/invitation.py#L905
[journal-suggestions]: https://github.com/openreview/openreview-py/blob/0622c7ea5fe5d7bdfea8f98a0869a3dc6c6bb8cd/openreview/journal/invitation.py#L3974-L3990
[journal-assignment]: https://github.com/openreview/openreview-py/blob/0622c7ea5fe5d7bdfea8f98a0869a3dc6c6bb8cd/openreview/journal/process/ae_assignment_process.py#L72-L80
[journal-screening]: https://github.com/openreview/openreview-py/blob/0622c7ea5fe5d7bdfea8f98a0869a3dc6c6bb8cd/openreview/journal/process/review_approval_process.py#L17-L49
[journal-desk-approval]: https://github.com/openreview/openreview-py/blob/0622c7ea5fe5d7bdfea8f98a0869a3dc6c6bb8cd/openreview/journal/process/desk_rejection_approval_process.py
[journal-decisions]: https://github.com/openreview/openreview-py/blob/0622c7ea5fe5d7bdfea8f98a0869a3dc6c6bb8cd/openreview/journal/process/submission_decision_process.py#L43
[journal-review]: https://github.com/openreview/openreview-py/blob/0622c7ea5fe5d7bdfea8f98a0869a3dc6c6bb8cd/openreview/journal/process/review_process.py#L34-L39
[journal-decision-form]: https://github.com/openreview/openreview-py/blob/0622c7ea5fe5d7bdfea8f98a0869a3dc6c6bb8cd/openreview/journal/invitation.py#L5718-L5765
[journal-reviewer-assignment]: https://github.com/openreview/openreview-py/blob/0622c7ea5fe5d7bdfea8f98a0869a3dc6c6bb8cd/openreview/journal/process/reviewer_assignment_pre_process.py#L43-L72
[journal-prior]: https://github.com/openreview/openreview-py/blob/0622c7ea5fe5d7bdfea8f98a0869a3dc6c6bb8cd/openreview/journal/journal.py#L468-L528
[journal-camera]: https://github.com/openreview/openreview-py/blob/0622c7ea5fe5d7bdfea8f98a0869a3dc6c6bb8cd/openreview/journal/invitation.py#L6164-L6475
[journal-verify]: https://github.com/openreview/openreview-py/blob/0622c7ea5fe5d7bdfea8f98a0869a3dc6c6bb8cd/openreview/journal/process/camera_ready_verification_process.py
[journal-matching]: https://github.com/openreview/openreview-py/blob/0622c7ea5fe5d7bdfea8f98a0869a3dc6c6bb8cd/openreview/journal/journal.py#L572
[jmlr-settings]: ../../site_config/openreview.json
[jmlr-suggestions]: ../../site_config/python_scripts/invitations/venue/submission/postprocess.py
[jmlr-screening]: ../../site_config/python_scripts/invitations/venue/review_approval/process.py
[jmlr-approvals]: ../../site_config/python_scripts/invitations/venue/decision/process.py
[jmlr-target]: ../../site_config/python_scripts/invitations/venue/reviewer_target/setup.py
[jmlr-workflow]: ../../site_config/python_scripts/invitations/venue/reviewer_target/review_workflow.py
[jmlr-review]: ../../site_config/invitations/venue/review/content_process_functions/process.py
[jmlr-resubmission]: ../../site_config/python_scripts/invitations/venue/submission/eligible_previous.py
[jmlr-prior]: ../../site_config/python_scripts/invitations/venue/submission/previous_reviewers.py
[jmlr-camera]: ../../site_config/invitations/venue/camera_ready_revision/edit/reply.json
[jmlr-camera-reminders]: ../../site_config/python_scripts/invitations/venue/camera_ready/dateprocess_reminder.py
[jmlr-latex]: ../../site_config/python_scripts/invitations/venue/camera_ready_template_fields.py
[jmlr-production-access]: ../../site_config/python_scripts/invitations/venue/production_editor_final_files.py
[jmlr-handoff]: ../../site_config/python_scripts/invitations/venue/accepted/postprocess.py
[jmlr-production]: ../../scripts/helpers/production.py
[jmlr-matching]: ../../scripts/helpers/ae_matching.py
[jmlr-forms]: ../../site_config/global_settings/journal_forms.json
[jmlr-reminder]: ../../site_config/python_scripts/invitations/venue/annual_eic_archive_reminder.py
