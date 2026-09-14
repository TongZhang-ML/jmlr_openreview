# Paper Page Role/Stage Matrix

Paper page actions depend on the viewer role and paper stage. The table below
summarizes the behavior expected by reviewers and maintainers.

| Role | Stage | Expected Visible Actions | Must Hide |
| --- | --- | --- | --- |
| Author | Submitted before AE assignment | Submission status and allowed author communication. | Action Editor identity, EIC assignment controls, reviewer identities, reviewer-only content. |
| EIC | Submitted with no AE | Native `Desk Rejection` on the paper and `Open paper`/`Edit AE` navigation on the EIC compatibility landing. | Assignment writes on authored papers or writes rejected by the standard assignment invitation and backend checks. |
| EIC | Submitted with an AE | Paper inspection, allowed intervention actions, and the current assignment state. | Assignment changes rejected by the standard form and backend checks. |
| Action Editor | Assigned paper under review | Review monitoring, Official Comment, reviewer-specific rating actions for submitted reviews, and decision actions when available. Reviewer assignment and removal use the paper launcher and native Edge Browser. | Paper-level reviewer-rating launcher before decision approval, EIC-only role management, and assignment controls for unrelated papers. |
| Reviewer | Assigned paper under review | Submit or read/edit own review when allowed, see the handling Action Editor's identity for communication, post a restricted Official Comment, and read paper material needed for review. | Other reviewer identities, AE/EIC operational controls, author-only actions. |
| Production Editor | Accepted and `Ready` for publication | The compact publication worklist, restricted accepted record, `publication.json`, direct root PDF/optional-supplement downloads, and `Mark published`. | Editorial assignment, reviewer identity, Decision, camera-ready, forum publication-status, and retraction controls. |
| EIC | Accepted and `Ready` for publication | The same publication worklist, `publication.json` and root-file downloads, restricted accepted record, and `Mark published` as a Production Editor. | None of these publication controls are PE-exclusive. Ordinary conflict and paper-role restrictions still apply to editorial actions. |
| Unrelated signed-in or signed-out user | Before final-record release | No OpenReview paper-page actions or restricted paper content. | Restricted paper content, reviewer identities, assignment controls, and workflow records. |
| Unrelated signed-in or signed-out user | Any stage, including after publication | Nothing. JMLR submissions are never released publicly on OpenReview; the published paper is read on the JMLR website. | The whole OpenReview record: paper, files, reviews, decision, and every operational control. |

Role-specific behavior should stay consistent across direct paper links, console
links, and paper-page action buttons.

Action Editor anonymity is audience-specific: authors must not learn the
handling Action Editor's identity, while assigned reviewers may see it for
ordinary editorial communication. Reviewers must remain anonymous to authors
and to one another.

## Author Acknowledgements

- A new submission sends its authors the standard receipt with the JMLR paper
  number and paper context.
- Posting an author revision sends the revision submitter the standard
  `Revision posted` acknowledgement with the exact paper and revision link.
- These acknowledgements confirm the write only. They do not expose the
  handling Action Editor, reviewers, or private editorial state.

## Assignment And Reviewer-Management Visibility

- The EIC compatibility landing uses `Open paper` for forum inspection,
  `Edit AE` for the paper-filtered Action Editor Edge Browser, and
  `Edit reviewers` for an under-review paper's reviewer assignment page.
- Reviewer assignment controls should not be shown inline on the paper forum;
  handling AEs and allowed EICs use the reviewer assignment page and native Edge
  Browser from their role console.
- Authors, ordinary reviewers, Production Editors, unrelated signed-in users,
  signed-out users, and roles blocked by the standard OpenReview conflict
  checks must not
  see assignment candidate lists, selected-candidate state, reviewer-management
  submit controls, or hidden setup notes.
- Direct paper and Edge Browser links must enforce the same invitation and
  backend permissions as console links.

## Public And Non-Participant Visibility

- Before final-record release, public users and unrelated signed-in users do not
  see restricted paper content, paper files, assignment state, or workflow
  actions.
- Camera-ready verification creates the final restricted OpenReview record;
  JMLR does not release it to public readers.
- JMLR website publication remains a separate manual workflow and OpenReview
  does not publish an external link to it.

See [OpenReview Model](openreview-model.md) for the platform terms behind paper
pages, records, roles, and visibility.
