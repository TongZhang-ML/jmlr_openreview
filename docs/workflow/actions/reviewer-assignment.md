# Reviewer Assignment

Reviewer assignment is a checked paper-specific workflow. The handling Action
Editor and Editors-in-Chief may add, invite, or remove reviewers when the paper
state allows it.

| Control | Effect |
| --- | --- |
| Assign reviewers | Shows current reviewers and ranked candidates, then applies explicit assignments. |
| Search reviewers | Searches existing JMLR reviewers by name, email, or OpenReview profile id, then assigns selected eligible reviewers only after explicit submit. |
| Manual reviewer assignment | Adds eligible reviewers through checked assignment, using the reviewer due date shown on the assignment surface. |
| Invite external reviewer | Sends a paper-specific reviewer request when allowed, using the reviewer due date shown on the assignment surface. |
| Remove reviewer | Before decision, removes or expires an active reviewer assignment from the assignment status table when the reviewer has not submitted a review. |
| Open the previous round | On a linked resubmission, the current paper's Action Editor group is a member of the immediately previous round's Action Editor group, so that round's forum, decision, reviews, reviewer assignments, and anonymous reviewer groups open with ordinary OpenReview navigation. |
| Browse all reviewers | Opens the ordinary reviewer browser with its unchanged generated URL. |

Reviewer removal keeps JMLR's shared actor, author, paper-state, and
post-decision guards. After those checks pass, the pinned native Journal
preprocess resolves the selected reviewer's anonymous group and rejects removal
when that reviewer has already submitted a review.

Existing-reviewer assignment checks include role eligibility, paper conflicts,
availability, pending reviews, and paper state. Ordinarily, a reviewer may have
only one assigned review awaiting submission at a time. Submitting that review
removes it from the pending count; the paper itself does not need to leave the
review stage before another ordinary assignment can be made.

The checked backend recognizes two narrow exceptions to that rule: a validated
reviewer from the immediately previous round of a linked resubmission, and an
assignment created when a reviewer accepts that paper's external invitation.
The first exception can run only when the native reviewer browser permits the
assignment request and therefore still requires current JMLR Reviewer
membership. The external-acceptance path does not require membership in that
base group; the paper-specific invitation is its eligibility source. Conflicts,
availability, duplicate assignment, and paper state remain enforced for both
paths. Direct mutation of reviewer groups is not an ordinary user workflow.

The assignment surface has three distinct load mechanisms:

- Its default browse filter shows reviewers with zero pending reviews. Search
  can still reach a reviewer who has a pending review.
- The native Assign control compares active assignments with the reviewer's
  `Custom Max Papers` value. At that capacity it is disabled before any request
  reaches the backend.
- If an enabled control submits an ordinary assignment, the backend rejects an
  official reviewer with one or more pending reviews unless a validated
  prior-reviewer or accepted-external-invitation exception applies.

If affinity scores are missing, they may still be processing. The Action Editor
may return later for ranked recommendations or select a reviewer now. Every
assignment is checked against current conflicts, availability, and reviewer
load when submitted.

For a linked resubmission, JMLR adds no assignment control of its own. The
Action Editor opens the previous round, reads the reviews with their reviewer
identities resolved, and then assigns the reviewers they want through the
ordinary reviewer search and checked assignment.

Access comes from group membership, not from copied readers: the resubmission's
paper-scoped Action Editor group is added to the immediately previous round's
Action Editor group at submission and again before each later AE assignment.
Membership carries no anonymous Action Editor signature for that round, so no
prior decision, approval, or comment can be signed through it. Only the
immediately previous round is reached.

The standard browser's default filter hides reviewers who hold pending reviews,
but reviewer search can still reach them. If the reviewer is below their native
custom maximum, Assign remains enabled and the checked backend can evaluate
prior-round history. At the native custom maximum, Assign is disabled and no
request is submitted. Current membership, OpenReview conflict result,
availability, duplicate-assignment, and paper-state checks still apply.

Every active reviewer assignment should receive a stable numeric reviewer label
such as `Reviewer 1`; the assignment process repairs that metadata when needed.

JMLR uses the venue's configured reviewer target for assignment progress and
native review-release readiness. The current public configuration does not add
a paper-specific reviewer-count editor or a separate five-reviewer cap.

The reviewer due date for new reviewer assignments and external reviewer
requests is chosen on the reviewer assignment surface. It defaults from the
configured review period and may be adjusted before submitting new assignments
or invitations. Auto-assign reviewers, search reviewers, and invite new
reviewer flows all use this review due date.

## One Pending Review And Its Narrow Exceptions

An official reviewer who already has one review awaiting submission is normally
not assignable to another paper. JMLR has two bounded exceptions, both decided
by the backend from stored state rather than by anything the Action Editor
asserts on the page.

**A previous round's reviewer.** The backend recognizes an active or archived
assignment on the immediately previous submission and bypasses its pending
review check for that linked resubmission. A prior reviewer with a pending review
can therefore be found by search and assigned when their active-assignment count
is below `Custom Max Papers`. At the native custom maximum, the browser disables
Assign before sending the request; JMLR adds no custom UI bypass. Being a
reviewer on an older or unrelated paper is insufficient.

**An invited reviewer who accepts.** For any submission, the Action Editor may
send a paper-specific request with `Invite external reviewer`. The request
carries the paper number, title, and abstract to the invitee, so the decision
needs no access to the private forum. When the invitee accepts, the resulting
assignment is exempt from the one-pending-review rule. The exception belongs to
the reviewer who accepted that specific invitation, not to the paper: it does
not make other reviewers assignable and cannot be reused for another paper.

Neither backend exception changes the ordinary policy, and neither relaxes the
OpenReview conflict, availability, duplicate-assignment, or paper-state gates.
The prior-reviewer exception still requires current JMLR Reviewer membership;
accepted external invitations do not, because the exact paper invitation owns
that eligibility decision.

JMLR adds no custom multi-reviewer batch status or `Verified`/`Failed` result
layer. The native assignment surface and the current persisted assignments are
the authoritative outcome.

## Visibility And Permissions

- The reviewer assignment entry is available only to the handling Action Editor
  and Editors-in-Chief while reviewer management is active. Editors follow the
  same conflict-recusal policy used by Journal/TMLR.
- Direct URLs must enforce the same role and paper-stage checks as
  console and paper-page navigation.
- Denied users may see public or role-appropriate paper content, but must not
  see reviewer candidate lists, selected-reviewer state, external-request
  private status, reviewer identity metadata beyond their allowed role, or
  submit controls.
- Raw role-administration views and unchecked assignment tools are not the
  ordinary reviewer-management workflow.

## Candidate And Status Display

- Candidate rows should show enough status for the editor to understand the
  choice: reviewer identity, affiliation, eligibility, availability, active
  load, matching signal when available, and conflict status.
- On submission and before every later AE assignment, an idempotent step adds
  the current paper-scoped AE group to the immediately previous round's AE
  group. It edits no prior record and reaches no earlier round.
- Initial submissions and papers with absent, invalid, or unreadable history
  seat nobody in a previous round and show no extra assignment context.
- Candidate rows must not expose reviewer email addresses in the assignment
  table.
- OpenReview performs the conflict checks, including author conflicts. JMLR
  does not create a separate conflict system.
- A conflict result follows the native assignment surface. If that surface
  exposes a supported explicit override, only the authorized AE or EIC may use
  it; JMLR does not create another override policy.
- Existing assigned reviewers, pending external requests, accepted external
  reviewers, declined responses, conflict-detected responses, and expired
  requests should remain visible to allowed operational roles so the paper's
  reviewer state is auditable.
- Search, preview, and selecting candidates do not mutate reviewer assignment.
  Assignment changes require an explicit submit action.
- Reviewer removal is a reviewer assignment surface action. It should not appear
  as a standalone root paper-page action.
- Reviewer removal is available only before decision while reviewer management
  is active.
- Reviewers who have already submitted a review are not removable through
  reviewer assignment.

## External Invitations And Eligibility

- External assignment and acceptance use the standard OpenReview
  conflict result. JMLR does not derive another result from paper fields.
- External reviewer invite links should resolve to Accept or Decline outcomes
  for the intended invitee. Accept should assign only the resolved eligible
  profile; an unresolved or conflict-blocked acceptance should not create a raw
  email assignment. Decline should record a declined response without assigning
  the invitee.
- Repeated or contradictory invite responses should follow the visible active,
  expired, accepted, or declined state instead of creating duplicate reviewer
  assignments.
- External reviewer responses are bound to the exact emailed invite record.
  The invited email remains the durable invite identity even after OpenReview
  resolves the accepting profile, and arbitrary email addresses must not be
  inserted as response-note readers.
- Accept requires an active logged-in OpenReview profile. If the profile does
  not list the invited email, JMLR records an identity-linkage warning while
  retaining the invited email on the edge. An unresolved Accept is not recorded
  as pending sign-up and does not send a follow-up email.
- External invitations expire after the configured no-response interval without
  reminder email. Declining an invitation must not remove a reviewer assignment
  created independently of that invitation.
- If acceptance cannot finish its reviewer-assignment update, the recorded
  response remains historical and JMLR sends a fresh external invitation. The
  replacement has a new response link; a previously consumed link is not
  reopened or reused.

See [OpenReview Model](../openreview-model.md) for platform terms that may
appear while troubleshooting.
