# JMLR OpenReview Lifecycle

JMLR uses native OpenReview Journal actions for submission, assignment, review,
decision, and camera-ready verification. JMLR supplies its forms and publication
guidance; administrators operate matching and production through scripts.

## Roles

Each role guide gives the day-to-day instructions. The table summarizes who
acts at each stage; use the linked guides for permissions and detailed actions.

| Role | Main responsibilities | Instructions |
| --- | --- | --- |
| Author | Submit, revise or resubmit, and upload camera-ready files. | [Author guide](../roles/authors.md) |
| Reviewer | Review assigned papers and respond to review tasks. | [Reviewer guide](../roles/reviewers.md) |
| Action Editor (AE) | Approve review, assign reviewers, decide, and verify camera-ready files. A replacement AE also handles linked prior-round materials. | [AE guide](../roles/action-editors.md) |
| Editor-in-Chief (EIC) | Oversee papers across the journal, manage editorial roles and assignments, and review matching proposals. | [EIC guide and visibility rules](../roles/editors-in-chief.md) |
| Production Editor (PE) | List and export accepted files and metadata, then publish through the existing JMLR website process. | [PE guide](../roles/production-editors.md) |

Matching operators use the [matching script](operations.md#action-editor-matching)
with an authorized account. PEs use the
[production script](operations.md#production-editors) with their own accounts.
Neither operation requires a custom JMLR console.

## Stages

| Stage | Workflow |
| --- | --- |
| Submission | Authors submit a PDF, author profiles, and a native Track selection. Code URL, cover letter, and supplement are optional. After submission, authors may optionally recommend up to three AEs through a separate native page; assignment does not wait for recommendations. |
| AE assignment | A maintainer prepares and runs native batch matching through the [matching script](assignment-pages.md#periodic-action-editor-batch). An EIC reviews the proposal and explicitly deploys it. |
| Review | The handling AE uses Review Approval and reviewer assignment. The [expected reviewer count](actions/reviewer-assignment.md#set-the-number-of-expected-reviewers) starts at three and can be changed for the paper. Decision opens after one active review. |
| Decision | The AE chooses Accept as is, Accept with minor revision, or Reject. Automatic EIC approval remains configurable. See [Decision](actions/decision.md). |
| Resubmission | Authors create a new submission and enter the native previous-submission URL. The batch script normally reserves the [previous AE](assignment-pages.md#returning-resubmissions); assignment shares the previous submission, reviews, and decision through Journal. |
| Camera ready | Authors upload the final PDF and optional PDF-or-ZIP supplement. The AE verifies the JMLR formatting and publication metadata. |
| Website publication | PEs use the [production script](actions/publication.md) to list accepted papers and download final files and metadata. Publication on jmlr.org is manual. |

## Submission and resubmission rules

- All authors must have OpenReview profiles and appear in the author list.
- Native `track` classifies submissions as Regular, OSS, or Award. Tracks are
  configured in Journal settings; each AE has one track. There is no dynamic
  open/close registry or Previous track choice.
- A resubmission uses New Submission and
  `previous_JMLR_submission_url`. Authors select the appropriate native track;
  JMLR does not automatically inherit the old track or immediately assign its AE.
- A linked resubmission is permitted only after the previous paper has a
  released, approved `Reject` decision with `resubmission_of_major_revision`
  checked. An unchecked rejection, desk rejection, pending decision, acceptance,
  withdrawal, or missing decision does not qualify. Automatic EIC approval
  counts as approval.
- The server checks this rule before creating a linked submission. Author
  Revision uses native Journal defaults, without an additional JMLR
  previous-paper-link rule. AEs may check eligibility during handling.
- A rejected submission request creates no paper and returns an explanation
  asking the author to obtain encouragement in the approved rejection decision
  or contact the EICs. Service failures must not be treated as permission.
- This check cannot identify a previously rejected manuscript submitted without
  its previous-paper link. Authors must disclose prior JMLR submissions.
- The new handling AE can read the previous manuscript, reviews, and decision.
  If the preceding round has reviews on file, the private **Previous reviewers**
  note identifies their reviewers. The AE decides whom to assign again. See
  [reviewers on a linked resubmission](actions/reviewer-assignment.md#reviewers-on-a-linked-resubmission).
  JMLR does not require access to other confidential fields or prior supplements.
- JMLR accepts native Journal behavior for EIC visibility, linked-paper
  authorization, and access retained by an AE after reassignment.
- Review is single blind: editor and reviewer access to author identity follows
  native Journal; author access to editorial identities follows its configured
  anonymity settings.

Revision edits an existing paper. Withdrawal ends a pre-acceptance submission.
Resubmission creates a new paper. Retraction is the separate native process for
an accepted paper. Use the action available for the paper's stage.
