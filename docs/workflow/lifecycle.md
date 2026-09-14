# JMLR OpenReview Lifecycle

This page summarizes the workflow states and role handoffs for JMLR submissions
in OpenReview.

## Main Stages

| Stage | Primary Roles | Expected Behavior |
| --- | --- | --- |
| Submission | Authors, Editors-in-Chief | Authors use OpenReview's multi-profile author picker, choose Regular or a currently open managed track, upload the PDF and optional supplement, and provide the required submission metadata. Every track may also provide one optional structured project or repository `code` URL. Authors are not required to recommend Action Editors. |
| Action Editor assignment | Action Editors | Ordinary papers enter the periodic track-aware batch. Editors-in-Chief use the standard Edge Browser only for exceptional immediate reassignment or a case missed by batching. |
| Review assignment | Action Editors, Reviewers | Action Editors invite or assign reviewers, manage reviewer availability, and monitor review completion. |
| Review and decision | Reviewers, Action Editors, Editors-in-Chief, Authors | Reviewers submit reviews. Action Editors prepare recommendations or decisions according to the visible paper stage and available forms. Authors see released decisions and allowed follow-up actions. |
| Resubmission | Authors, Action Editors | A rejected paper may have a linked resubmission path when the decision permits it. The new paper inherits its predecessor's actual track, immediately attempts previous-AE continuity, then falls back to the shared track-aware batch; previous reviewers are not reassigned. |
| Camera ready | Authors, Action Editors | Accepted papers move through the shared camera-ready revision and verification path: final PDF required and one PDF-or-ZIP supplement optional for every track. Verification creates the final OpenReview record, which stays restricted to the Editors-in-Chief, the paper's Action Editor, its reviewers, and its authors. |
| JMLR website handoff | Production Editors | Acceptance creates private `Ready` state. Production Editors use Ready and Published tabs, download final files from the accepted root, publish on the JMLR website manually, and change that same state edge to `Published`. |

## Main actions

| Visible Action Or State | Rule |
| --- | --- |
| Revision | Edits the existing submission record while the native author action is available; it does not create a new paper or change the immutable track or previous-paper link. |
| Withdrawal | Before acceptance, authors may use the visible native action, confirm the withdrawal policy for all co-authors, and move the paper to Withdrawn. OpenReview closes paper actions and notifies the handling AE and assigned reviewers. |
| Linked resubmission | Starts from New Submission after a rejection that explicitly permits it. It creates a new paper and forum linked to the immediate predecessor. |
| Periodic AE batch | Gives matching a binary same-track preference while Journal retains global availability, conflicts, matching, and deployment. Cross-track assignment remains possible. |
| Exceptional AE reassignment | Uses the standard Edge Browser after the current assignment is removed. |
| Immediate previous-AE continuity | Reuses the previous Action Editor when current base membership and conflict checks pass; it does not reuse reviewers. |
| Submit review | Collects review content from assigned reviewers and applies the configured visibility rules. |
| Decision | Releases the editorial outcome and follow-up actions allowed for the paper state. |
| Camera-ready revision | Collects the shared final PDF and optional PDF-or-ZIP supplement after acceptance. See [Camera-Ready Revision](actions/camera-ready-revision.md). |
| Production handoff | Acceptance creates one private state edge labeled `Ready`; **Mark published** updates that same edge id to `Published`. The [Publication](actions/publication.md) page owns classification, permissions, failure behavior, metadata separation, and retraction handling. |
| Accepted-paper retraction | Uses the separate author request and EIC approval workflow after acceptance; it is not Withdrawal or Revision. See [Accepted-paper retraction](actions/retraction.md). |

Detailed assignment-page behavior is described in [Assignment Pages And Buttons](assignment-pages.md).
Detailed action behavior is summarized in [Action Inventory](action-inventory.md)
and the pages under [Detailed Actions](../index.md#detailed-actions).

## Product And OpenReview Terms

Most lifecycle docs use product terms such as paper page, task, assignment,
record, role, and visibility. See [OpenReview Model](openreview-model.md) for
the platform terms that may appear in source review or troubleshooting.

## Submission And Resubmission Rules

- New submissions must include the required paper metadata, all authors through
  OpenReview's profile picker, a track, and a PDF. The optional
  supplement is limited to 10 MB. The structured `code` URL, cover letter, and
  supplement are optional for every track.
- `track_id` is the immutable OpenReview classification. The optional
  structured `code` URL is preserved through ordinary revisions, but does not
  classify a paper and is not a track-level website URL.
- JMLR review is single blind. Editors and reviewers can see author identities;
  authors must not see reviewer identities or hidden editorial assignment
  details.
- Resubmissions use the normal New Submission editor to create a new paper and
  forum. The author selects `Previous track` and pastes the exact previous
  paper URL supplied by the permitted-rejection email. The backend validates
  the link and permission, then stores the predecessor's actual track before
  continuity runs. A closed managed track remains valid for this inheritance,
  but is not offered for an ordinary new paper.
- A linked resubmission retains Journal's native
  `previous_JMLR_submission_url` as its sole predecessor field. JMLR adds no
  duplicate Markdown projection. The field is absent from later Revision,
  Camera Ready Revision, and EIC Revision forms. New papers may omit it, and
  linked papers point only to the immediate predecessor rather than expanding
  the earlier-paper chain.
- The JMLR Author Guide owns general camera-ready rules; the public
  `JmlrOrg/jmlr-style-file` repository owns canonical `jmlr_or.sty` and
  `sample_or.tex`; the paper form owns links to them and the exact
  paper-specific `\jmlropenreviewdates{...}` block. Files under
  `docs/reference/jmlr-style/` are synchronized test mirrors.
- OSS, Regular, and Award use the same final-PDF and optional-supplement
  rules. External legacy MLOSS repository and source-archive requirements
  do not add OpenReview fields or make those optional values mandatory.
- Paper communication and follow-up actions are visible only to the roles and
  paper stages that need them.

## Validation

Run `python3 scripts/check_source_assembly.py` and the focused lifecycle pytest
checks after changing this page.
