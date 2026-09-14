# Editorial Policies

These policies describe the stable behavior that JMLR OpenReview configuration
changes should preserve.

## Resubmission

- A paper may use one direct resubmission path only when the decision permits resubmission.
- Different rounds of the same work should preserve the paper title unless the editorial workflow explicitly changes it.
- Previous-round links and reviewer continuity are visible only where the role and paper stage require them.

## Assignment

- Editors-in-Chief use `Edit AE` from the compatibility landing or the standard
  Action Editor Edge Browser; JMLR does not create a second assignment page.
- Assignment controls should be visible only to roles that can use them for the current paper stage.
- Ordinary Action Editor assignment retains current base membership, current availability, and the native permission/conflict checks. Track match is a scoring preference; ordinary cross-track assignment is allowed.
- Track-eligibility changes affect the next preparation's Track Score. Validated
  previous-AE continuity first requires an active submission, a non-author
  allowed EIC accepted by the standard assignment page, and no OpenReview
  conflict; it may then proceed even when the previous AE is currently
  unavailable or not eligible for the current track.
  JMLR does not add a second Action Editor quota gate at final assignment.
- Prior-reviewer continuity is narrower: after its role,
  paper-state, duplicate, conflict, membership, and availability gates pass,
  the backend recognizes only the immediately previous round and may bypass its
  one-pending-review rejection. The unchanged native reviewer browser separately
  disables Assign when active assignments reach `Custom Max Papers`; JMLR adds
  no custom capacity bypass.

## Review And Identity

- JMLR review is single blind: editors and reviewers may see author identity,
  but authors must not see reviewer identity, Action Editor identity, reviewer
  assignment state, reviewer ratings, or hidden editorial operational records.
- Assigned reviewers may see the handling Action Editor's identity for
  reviewer-to-editor communication. This visibility does not reveal peer
  reviewer identities or grant editorial controls.
- Reviewer identity and single-blind visibility rules must remain stable across
  paper pages, role consoles, and released review content.
- Venue-wide Action Editor membership alone must not grant access to a private
  paper forum, decision, or reviews. The handling editor receives access through
  that paper's Action Editor group.
- Stale controls should disappear or report that they are no longer active instead of performing a second incompatible action.
- Repeated decline responses may remain available when the visible form still asks for a decline reason; accepting after decline should not silently reverse the declined state.

## Camera Ready And Publication

- Camera-ready verification creates the final OpenReview record. JMLR never
  releases a submission publicly on OpenReview; publication happens on the JMLR
  website and the OpenReview record stays restricted to the Editors-in-Chief,
  the paper's Action Editor, its reviewers, and its authors.
- OpenReview has no later publication gate for the external jmlr.org handoff.
  Its accepted-paper `Retraction` and `Retraction Approval` controls can retract
  the OpenReview accepted record; see
  [Accepted-paper retraction](actions/retraction.md).
- Production Editors receive a private worklist, download final files from the
  accepted root, publish on the JMLR website manually, and change the paper's
  private publication state from `Ready` to `Published`. The
  [Publication](actions/publication.md) page owns this contract.
- After a post-acceptance EIC Revision, the responsible EIC must contact
  Production Editors manually, explain the change, and state whether and how
  the external `jmlr.org` publication requires follow-up. OpenReview sends no
  automatic Production Editor change notice.
- After `Retraction Approval = Yes`, the responsible EIC must contact Production
  Editors manually, explain the approved retraction, and state the required
  external `jmlr.org` correction or removal. OpenReview sends no automatic
  Production Editor change notice. `Retraction Approval = No` creates no
  manual-contact requirement.
- These later manual contacts are separate from the initial `Ready` worklist
  state; OpenReview sends no initial handoff email.
- OpenReview cannot edit or retract an already published external jmlr.org page;
  that follow-up remains manual.
