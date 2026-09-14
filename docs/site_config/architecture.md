# JMLR Site Configuration Guide

The `site_config/` directory contains the parts of the OpenReview setup that
are specific to JMLR. Normal submission, review, decision, and camera-ready
behavior comes from the standard Journal code used by TMLR and similar venues.

This page gives a quick description of the JMLR additions and shows where the
Python and JavaScript files are located. Detailed user workflows are in the
[workflow guide](../workflow/lifecycle.md).

AE means Action Editor. EIC means Editor in Chief.

## What JMLR adds

| Area | Files | What it does | Main sources |
| --- | ---: | --- | --- |
| Multi-track | 10 | Lets EICs create ordered tracks, open or close them manually, classify AEs by track preference, and edit the AE roster used by those controls. Authors select an open track when submitting. | Track settings, track page, recommendation checks, and the Edit Action Editors page. |
| Native AE batch preparation | 3 | Lets an EIC prepare complete binary track scores and a native Journal matching configuration; Journal owns matching and deployment. | Prepare invitation callbacks and one preparation helper; [operator workflow](../workflow/assignment-pages.md#periodic-action-editor-batch). |
| Publication-ready | 11 | Adds JMLR-private decision-approval wording and guidance after either automatic or manual acceptance, computes one shared paper identity payload, releases peer reviews to assigned reviewers, grants Production Editors private access, and tracks the manual website handoff with one labeled private state edge. | Decision-approval bridge, camera-ready identity and guidance, accepted-review access, private metadata handoff, accepted-file access, publication state, and Production Editor console. |
| Resubmission and continuity | 10 | Validates an author's previous-paper URL on the native New Submission form. It links the two rounds, attempts immediate previous-AE assignment, helps editors find previous reviewers without assigning them automatically, and selects continuity-specific assignment messages. | Rejection email, native submission validation, one shared previous-round resolver, prior-round AE access, prior-reviewer policy, and AE/reviewer assignment validation and delivery. |
| Reviewer-assignment safety | 1 | Enforces shared assignment permissions and active-paper state, delegates the submitted-review removal rule to Journal, and retains JMLR's checked candidate-conflict, membership, availability, pending-review, external-reviewer, and previous-reviewer addition rules. Acting editors follow Journal/TMLR recusal policy. | Reviewer assignment check with one generated native removal callback. |
| Review lifecycle processing | 3 | Delegates Under Review and review processing to Journal, then preserves paper-scoped private readership and makes Decision available after the unified one-review threshold. | Thin Under Review and review adapters plus the paper-reader adapter. |
| Official Comment notification | 1 | Delegates selected-reader delivery, sender confirmation, and role-specific wording to Journal. | One thin native-notifier callback; [recipient contract](../workflow/actions/official-comment.md). |
| EIC navigation | 1 | Gives EICs a JMLR landing page with papers, tasks, and assignment links. | EIC landing page. |
| Automatic EIC approval | 4 | Optionally completes the standard Journal EIC approval after an AE desk rejection or final decision, with exact readback and safe native-outcome recovery. | Approval helper, generated native Journal callbacks, decision and review-approval entry points, and desk-rejection settlement. |
| Submission | 3 | Checks that a new-paper track is open or that a resubmission validly selects Previous track, delegates native setup, stores the inherited track, and adds the paper link and continuity connection. | Submission check, native-process adapter, and submission follow-up. |
| Shared asynchronous resource wait | 1 | Waits for concurrently created Journal invitations and groups before JMLR follow-up callbacks use them. | One policy-free helper shared by callbacks. |
| Shared revision-field handling | 1 | Removes creation-only resubmission fields from Author and EIC Revision invitations and verifies fresh readback. | One helper shared by submission and accepted follow-up callbacks. |
| **Total** | **49** | **All JMLR-specific Python and JavaScript in `site_config/`.** | **Each source has one category below.** |

## Differences From Journal By Role

The standard Journal package remains the owner of the ordinary consoles,
records, invitations, assignment mechanics, and lifecycle transitions. This
table is a navigation map to the JMLR policy added around those native owners;
the linked role and workflow pages own the detailed rules.

| Role | JMLR-specific addition | Journal behavior retained | Detailed owner |
| --- | --- | --- | --- |
| Authors | Open-track selection, verified previous-paper resubmission with inherited track, and JMLR camera-ready materials, style, and paper metadata guidance. | Author console, submission and revision editors, decisions, and camera-ready lifecycle. | [Authors](../roles/authors.md) and [lifecycle](../workflow/lifecycle.md#submission-and-resubmission-rules) |
| Reviewers | The ordinary one-pending-review policy and its narrow verified-prior-reviewer and accepted-external-invitation exceptions, plus JMLR review content and visibility policy. | Reviewer console, availability, native capacity, assignment groups, review edits, reminders, and anonymous identities. | [Reviewers](../roles/reviewers.md) and [reviewer assignment](../workflow/actions/reviewer-assignment.md) |
| Action Editors | Track preference, immediate previous-AE continuity, read access to the immediately previous round and its reviewer identities, the unified decision threshold, and JMLR camera-ready verification guidance. | AE console, reviewer browser, Review Approval, Decision, Rating, conflicts, and assignment mechanics. | [Action Editors](../roles/action-editors.md) and [assignment pages](../workflow/assignment-pages.md) |
| Editors-in-Chief | Compatibility navigation, track and AE-eligibility management, native-batch preparation with Track Score, and optional automatic completion of standard approval tasks. | Native Run Matcher, proposal inspection, Deploy, recruitment, group editors, approval records, and paper actions. | [Editors-in-Chief](../roles/editors-in-chief.md) and [EIC console](../workflow/consoles/editor-in-chief.md) |
| Production Editors | A private JMLR website-handoff role with Ready/Published worklists, accepted-file and metadata downloads, and Mark published. EICs may use the same worklist. | The accepted root and final files remain normal OpenReview records; the external `jmlr.org` publication remains manual. | [Production Editors](../roles/production-editors.md) and [publication](../workflow/actions/publication.md) |

## Differences From Journal Through A Paper's Lifecycle

| Paper stage | Journal owner retained | JMLR addition | Detailed owner |
| --- | --- | --- | --- |
| New submission | Native submission form and setup process. | Validate an open track, or validate `Previous track` and the immediately previous paper URL; store the resulting immutable track. | [Submission and resubmission](../workflow/lifecycle.md#submission-and-resubmission-rules) |
| Action Editor assignment | Native assignment Edge, conflicts, availability, capacity, matcher, proposal, and deployment. | Attempt eligible previous-AE continuity; otherwise prepare binary Track Score for the periodic native batch. | [Periodic AE batch](../workflow/assignment-pages.md#periodic-action-editor-batch) |
| Reviewer assignment | Native paper-scoped browser, assignment Edge, anonymous groups, invitation flow, and notifications. | Enforce JMLR's pending-review policy and its exact prior-reviewer and external-acceptance exceptions; delegate reviewer removal to Journal after shared guards. | [Reviewer assignment](../workflow/actions/reviewer-assignment.md) |
| Review and decision | Native Under Review, Review, Review Approval, Decision, and approval processes. | Narrow private paper readership, enable Decision at one active review, distinguish terminal rejection from permitted resubmission, and optionally complete the EIC approval automatically. | [Review](../workflow/actions/review.md) and [decision](../workflow/actions/decision.md) |
| Camera ready | Native Camera Ready Revision, verification, and acceptance processes. | Use the JMLR final-PDF and optional-supplement schema, style guidance, dates block, publication identity, and private-decision wording. | [Camera-ready revision](../workflow/actions/camera-ready-revision.md) |
| Accepted and website publication | Native accepted root remains the final OpenReview record. | Grant the required private readers, create private metadata and `Ready` state, provide the EIC/PE worklist, and update the same state Edge to `Published` after manual website publication. | [Publication](../workflow/actions/publication.md) |
| Retraction | Native request, EIC approval, author notice, and accepted-root transition. | Remove a retracted root from publication worklists while retaining its state history; external website follow-up is manual and sends no automatic PE notice. | [Retraction](../workflow/actions/retraction.md) |

## Keeping files easy to change

Each Python or JavaScript file should have one clear job. If new behavior does
not fit that job, add a small file for it and call it from the existing entry
point. Files may share helpers, but a general helper should not contain rules
for several unrelated features.

The physical folders cannot exactly match the table above. OpenReview expects
many callbacks and pages at specific invitation paths. The table is therefore
the easier way to see which files belong to the same JMLR feature.

Publication-ready behavior has these focused owners. The OpenReview callbacks
keep cohesive validation, delivery, persistence, and asynchronous waiting local.
Shared calculations, final-file access, and long user-facing prose
use the focused helper or text-template owner named below.

| Function | Source owner |
| --- | --- |
| Decision-approval visibility notice | `email_templates/ae/decision_approved_visibility.txt` owns the JMLR wording; `python_scripts/invitations/venue/decision_approval/process.py` only detects the native public sentence and substitutes that template while delegating the native process |
| Shared dates, publication identity, and expected URL | `python_scripts/invitations/venue/camera_ready_template_fields.py` supplies the author form, Action Editor verification, and private Production Editor metadata payload |
| Author camera-ready guidance | `python_scripts/invitations/venue/decision_approval/postprocess.py` is the sole automatic/manual approval trigger, `python_scripts/invitations/venue/post_acceptance/camera_ready_guidance.py` applies it, and `message_templates/author/camera_ready_guidance.txt` owns the prose |
| Action Editor verification guidance | `message_templates/ae/camera_ready_verification_checklist.txt`, formatted and persisted by `python_scripts/invitations/venue/camera_ready_revision/postprocess.py` |
| Accepted peer-review access | `python_scripts/invitations/venue/accepted_review_readers.py` adds the paper Reviewers group to private reviews at acceptance without changing anonymous identities |
| Accepted-record Production Editor handoff | `python_scripts/invitations/venue/production_editor_final_files.py` grants access to the accepted root and final files and preserves file access through native EIC Revision; `python_scripts/invitations/venue/accepted/postprocess.py` invokes it and creates separate private metadata and `Ready` state edges; behavior is specified in [Publication](../workflow/actions/publication.md#metadata-and-files) |
| Publication-state validation | `python_scripts/invitations/venue/publication_state/preprocess.py` permits only venue creation of `Ready` and a same-edge `Ready`-to-`Published` transition by an EIC or Production Editor |
| Production Editor worklist and authenticated downloads | `global_settings/production_editor_console_webfield.js` owns the single console and all lazy row downloads; it keeps private metadata out of the row and generates `publication.json` on demand |

Resubmission continuity also keeps shared mechanics separate from role policy.

| Function | Source owner |
| --- | --- |
| Strict previous-round link resolution | `python_scripts/invitations/venue/previous_submission.py` |
| Prior-round AE access | `python_scripts/invitations/venue/previous_submission_ae_membership.py` |
| Prior-reviewer identity and pending-review exception | `python_scripts/invitations/venue/under_review/previous_submission_reviewer_policy.py` |
| Initial/continuity assignment-template proxy | `python_scripts/invitations/venue/assignment_template_client.py`; pinned Journal callbacks are generated and renamed by the private build without runtime module mutation |
| AE continuity assignment classification | `python_scripts/invitations/venue/ae_assignment_continuity.py`; it intentionally retains its existing edge-only lookup |
| Author and EIC Revision field omission | `python_scripts/invitations/venue/revision_fields.py`; callers retain native setup waits and their existing first-edit guards |

## Files by category

The map counts Python and JavaScript source files. JSON, text, and Markdown
owners are described elsewhere in this guide and are not counted here. Every
path below is relative to `site_config/`.

**Multi-track — 10 files**

```text
invitations/action_editors/recommendation/process_functions/preprocess.py
invitations/action_editors/regular_ineligible/process_functions/preprocess.py
invitations/action_editors/track_eligible/process_functions/preprocess.py
invitations/venue/manage_action_editors/process_functions/preprocess.py
invitations/venue/manage_action_editors/process_functions/process.py
invitations/venue/manage_action_editors/web/web.js
python_scripts/invitations/venue/tracks/manage_preprocess.py
python_scripts/invitations/venue/tracks/manage_process.py
python_scripts/invitations/venue/tracks/registry.py
python_scripts/invitations/venue/tracks/web.js
```

**Native AE batch preparation — 3 files**

```text
invitations/venue/prepare_action_editor_batch/process_functions/preprocess.py
invitations/venue/prepare_action_editor_batch/process_functions/process.py
python_scripts/invitations/venue/ae_batch/preparation.py
```

**Publication-ready — 11 files**

```text
global_settings/production_editor_console_webfield.js
python_scripts/invitations/venue/accepted/postprocess.py
python_scripts/invitations/venue/accepted_review_readers.py
python_scripts/invitations/venue/camera_ready/dateprocess_reminder.py
python_scripts/invitations/venue/camera_ready_revision/postprocess.py
python_scripts/invitations/venue/camera_ready_template_fields.py
python_scripts/invitations/venue/decision_approval/process.py
python_scripts/invitations/venue/decision_approval/postprocess.py
python_scripts/invitations/venue/post_acceptance/camera_ready_guidance.py
python_scripts/invitations/venue/production_editor_final_files.py
python_scripts/invitations/venue/publication_state/preprocess.py
```

**Resubmission and continuity — 10 files**

```text
invitations/action_editors/assignment/process_functions/process.py
invitations/action_editors/assignment/process_functions/preprocess.py
invitations/reviewers/assignment/process_functions/process.py
invitations/venue/rejected/process_functions/process.py
python_scripts/invitations/venue/ae_assignment_continuity.py
python_scripts/invitations/venue/assignment_template_client.py
python_scripts/invitations/venue/previous_submission.py
python_scripts/invitations/venue/previous_submission_ae_membership.py
python_scripts/invitations/venue/under_review/external_reviewer_acceptance.py
python_scripts/invitations/venue/under_review/previous_submission_reviewer_policy.py
```

**Reviewer-assignment safety — 1 file**

```text
invitations/reviewers/assignment/process_functions/preprocess.py
```

**Review lifecycle processing — 3 files**

```text
invitations/venue/review/content_process_functions/process.py
python_scripts/invitations/venue/paper_scoped_action_editor_readers.py
python_scripts/invitations/venue/under_review/process.py
```

**Official Comment notification — 1 file**

```text
python_scripts/invitations/venue/official_comment/process.py
```

**EIC navigation — 1 file**

```text
global_settings/jmlr_eic_compatibility_landing.js
```

**Automatic EIC approval — 4 files**

```text
python_scripts/invitations/venue/automatic_eic_approval.py
python_scripts/invitations/venue/decision/process.py
python_scripts/invitations/venue/desk_rejection_settlement.py
python_scripts/invitations/venue/review_approval/process.py
```

**Submission — 3 files**

```text
python_scripts/invitations/venue/submission/postprocess.py
python_scripts/invitations/venue/submission/preprocess.py
python_scripts/invitations/venue/submission/process.py
```

**Shared asynchronous resource wait — 1 file**

```text
python_scripts/invitations/venue/native_setup_wait.py
```

**Shared revision-field handling — 1 file**

```text
python_scripts/invitations/venue/revision_fields.py
```

Reproduce the source inventory from `openreview/journal_classical/` with:

```bash
rg --files site_config | rg '\.(py|js)$' | sort
```

## Is the current file split good?

Mostly, yes. The small callback files and feature helpers are easy to locate,
and the required OpenReview entry points are kept in their expected folders. A
large folder reorganization would add work without making the behavior safer.

A few files could be split when they next need substantial changes:

| Current file or pattern | Review result | Reason |
| --- | --- | --- |
| `jmlr_eic_compatibility_landing.js` | Split when next changed | Separate paper/task preparation from rendering only when that feature already needs work and the build can still produce one webfield. |
| `production_editor_console_webfield.js` | Keep | Its two worklist views, state transition, and authenticated root-file downloads form one focused Production Editor page. |

The Production Editor page remains a reasonable single file because it
implements one focused page. Publication-ready source separates shared identity calculation,
accepted-file access, state-transition validation, and the long verification checklist where that
separation reduces code; cohesive callback-only validation and delivery rules
remain with their runtime owner.

These are cleanup opportunities, not required rewrites. The best time to make
one of these splits is when that feature is already being changed and its tests
can prove that behavior stayed the same.

## Checking changes

Run these commands from `openreview/journal_classical/`:

```bash
python3 scripts/check_source_assembly.py
python3 -m pytest -c source_pyproject.toml tests/source/test_site_config_architecture_map.py
```

The focused test checks that all 49 Python and JavaScript files appear once and
that every category's declared file count matches its source list.
