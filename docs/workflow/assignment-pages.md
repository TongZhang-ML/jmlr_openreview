# Assignment Pages And Buttons

Assignment actions are paper-specific. A user should start from a paper row,
paper page, or paper-specific assignment page so conflict checks, role context,
back links, message wording, and candidate eligibility all refer to one selected
paper.

## Assignment Email Selection

Reviewer and Action Editor assignment emails distinguish two cases without
changing assignment permissions or state transitions:

| Role | Initial wording | Continuity wording |
| --- | --- | --- |
| Action Editor | The selected editor has no active or archived AE assignment on the linked previous JMLR submission. | The current submission links to a previous JMLR submission on which the selected editor has an active or archived AE assignment. |
| Reviewer | The selected reviewer is not in the structurally resolved active or archived reviewer assignments of the linked previous JMLR submission. | The selected reviewer is in that previous-round assignment set. |

Both wording variants are required. A single generic assignment template is
not an equivalent replacement. If OpenReview later provides event-aware email
selection, this extra selection code may no longer be needed.

Unassignment continues to use the standard unassignment wording. The selector
changes only the delivered assignment wording; it does not change conflicts, availability, load limits, track
eligibility, group membership, tasks, due dates, or paper state.
The separate previous-AE continuity policy still has the limited eligibility
exception documented below; choosing its email wording does not create that
exception.

Both Action Editor assignment variants link to the Review Approval task.
The editor selects `Appropriate for Review` to start reviewer assignment or
`Desk Reject` to create the standard EIC desk-rejection approval task. JMLR may
automatically complete that standard task when its independent setting is
enabled; when disabled, the EIC opens `Review desk rejection` from Pending
Tasks and approves or declines through the rendered form. Continuity
wording additionally tells the editor to inspect previous-round reviewer
context after approval; it does not add a separate approval action.

When Review Approval is edited, the authors receive the standard
`Review Approval edited` notice with the result and paper link. The notice must
not reveal the handling Action Editor's real identity. If an EIC edits the
approval, the assigned Action Editor may receive the corresponding standard
notice because that editor already has paper-scoped access. After
`Appropriate for Review`, the assigned Action Editor receives the standard
`Perform reviewer assignments` request, including the expected reviewer count,
deadline, and assignment destination.

The EIC landing provides navigation and current assignment information, not a second
assignment implementation:

1. Use `Open paper` to inspect the submission and its native paper actions.
2. Use `Edit AE` to open OpenReview's paper-filtered Action Editor Edge Browser.
3. Select or remove the assignment with the Edge Browser controls. The checked
   assignment applies the documented native and continuity checks before changing
   paper state.
4. For an under-review paper, use `Edit reviewers` to open the paper reviewer
   assignment page. `Browse all reviewers` delegates selection to the
   native reviewer Edge Browser.

Eligible linked resubmissions still attempt previous-AE continuity through the
checked assignment path. Previous reviewers are never assigned automatically.

## Periodic Action Editor Batch

Editors-in-Chief may run one periodic Action Editor batch across Regular and
all managed tracks. The batch uses the same Action Editor group and one shared
load limit for every track.

- Track compatibility is a preference: matching tracks receive Track Score
  `1`, and cross-track pairs receive `0`. Cross-track assignments are allowed.
- OpenReview's standard academic conflicts, availability, load, and affinity
  ranking continue to apply.
- An EIC chooses when to prepare the current unassigned paper set after desk
  triage. No author AE recommendations are required or fabricated.
- A successful previous-AE continuity assignment remains outside the ordinary
  batch. A paper for which continuity cannot assign an editor may enter the
  batch under the ordinary rules.
- Journal combines native affinity (weight `1`), recommendations (`0.1`),
  resubmission scores (`10`), and Track Score (`1`). A one-point native-score
  advantage for a cross-track editor ties the same-track bonus. Global load
  may cause the solver to choose a lower-ranked editor for a paper.

Use the **Assignments** tab in this order:

1. Open **Prepare Action Editor batch**, enter a unique label, and submit the
   EIC-only form. Preparation checks readiness and creates a native
   configuration; it does not start matching or assign anyone.
2. Follow **Action Editor matching** to the native assignments page and find
   the exact configuration ID and title reported by preparation.
3. Select **Run Matcher**, then inspect the completed proposal and statistics.
4. Select batch-wide **Deploy** separately when the proposal is acceptable.

Preflight rejects an empty selection, reused label, an already-visible
unresolved native configuration, or papers already in Assigning_AE. These
checks are not atomic exclusion: simultaneous requests or duplicate callback
execution can pass the same checks. JMLR intentionally retains this native
boundary instead of adding a separate lock service. Coordinate one EIC to
prepare at a time, submit once with a unique label, and wait for a final request
status. While a request is Pending, Running, or uncertain, do not submit another
preparation or run matching. This operator rule reduces accidental overlap but
does not claim that the server prevents duplicate callback execution.

Journal owns missing affinity values through the configuration's native default and
owns any resubmission scores it creates. A failed or ambiguous preparation
reports its affected papers for recovery.
Only a **Prepared** result authorizes the native-page handoff. A **Blocked**
request may leave a native configuration visible, even with status Initialized;
do not Run Matcher or Deploy it. Have an authorized maintainer inspect the
reported configuration and affected papers before retrying with a new label.
Changing a native configuration to Cancelled is not a quarantine: the inspected
native assignments UI allows cancelled configurations to be run again. Do not
use a status-only change as evidence that a failed preparation is safe.

The native paper-filtered Edge Browser shows **Track Score** (track match) and
**Affinity Score** (subject expertise). Order by Track Score to place score-`1`
matching-track editors before score-`0` cross-track editors. The native browser
does not provide a score-value filter, so both groups remain visible. Order by
Affinity Score when native expertise edges have been materialized. These are
native column names; this browser does not display the combined four-input
ranking. A completed batch exposes its run-specific native aggregate scores on
the assignments page.

Track Score is created just before prepared-batch use. Paper-level **Edit AE**
before preparation may lack that column's values. Re-prepare through the
supported configuration lifecycle after track or roster changes; old scores
describe the earlier preparation. Hard academic conflicts and all applicable
native operational checks continue to apply. A same-track bonus can make a
zero-expertise pair nonzero; Track Score is not an expertise minimum.

## Assignment Page Flow

Reviewer assignment uses the standard paper-scoped Edge Browser. JMLR may
add contextual previous-reviewer redirects to that browser, but it does not
replace the candidate picker or checked assignment action.

| Step | Visible Surface | What It Means |
| --- | --- | --- |
| Paper inspection | EIC compatibility landing | `Open paper` opens the normal forum. Pending EIC approval tasks remain separate native invitation links. |
| Action Editor assignment | EIC compatibility landing | `Edit AE` opens OpenReview's Edge Browser filtered to the paper and the standard Action Editor assignment edge. |
| Global assignment browsing | EIC compatibility landing | The Assignments tab links to the ordinary Action Editor and Reviewer Edge Browsers. |
| Reviewer assignment | EIC landing or the paper's reviewer assignment page | `Edit reviewers` opens the paper's reviewer assignment page for an EIC; a handling Action Editor opens the same page. `Browse all reviewers` opens the standard reviewer browser, which is where every assignment is made. |

## Button Reference

| Link | Who Sees It | When It Appears | Effect |
| --- | --- | --- | --- |
| `Open paper` | Editors-in-Chief on the compatibility landing | Every non-authored paper row returned to the landing. | Opens the forum; it does not change assignments. |
| `Edit AE` | Editors-in-Chief on the compatibility landing | Every non-authored paper row returned to the landing. | Opens the paper-filtered Action Editor Edge Browser. Its add/remove controls apply the documented eligibility and continuity rules before changing assignment state. |
| `Edit reviewers` | Editors-in-Chief on the compatibility landing | Under-review paper rows. | Opens the paper's reviewer assignment page. |
| `Browse all reviewers` | Handling Action Editor or allowed EIC on the reviewer assignment page | While reviewer assignment is active. | Opens the standard reviewer Edge Browser, including for prior-round reviewers. |

## Visibility Rules

- Eligible resubmissions attempt previous-AE continuity immediately through the
  checked assignment path. The attempt assigns no reviewer and falls back to
  ordinary Edge Browser assignment when no eligible previous AE can be assigned.
- That previous-AE attempt first requires an active submission, a non-author
  allowed EIC accepted by the standard assignment page, and no OpenReview
  conflict. Validated prior history may then proceed even when the previous AE
  is currently unavailable. The ordinary Edge Browser fallback has no such
  availability exception. Track compatibility is a preference in both paths.
- The compatibility landing is not a readiness state machine and creates no
  paper invitations or assignments. A destination may still be unavailable
  until OpenReview has created its normal paper-scoped resources.
- The landing omits authored papers. OpenReview permission and checked
  assignment checks still apply. Ordinary Edge Browser edits
  retain conflict, membership, availability, duplicate-assignment,
  and paper-state gates; only the explicit continuity exceptions in this page
  differ.
- Add and remove operations use the controls shown by the current Edge
  Browser. JMLR documentation does not rename or duplicate those controls.

## Permission Matrix

Assignment-page permission is paper-specific. A role may have venue-wide
responsibility and still be denied assignment controls on a paper they authored
or whose current stage no longer permits assignment edits.

| Surface | Allowed Roles | Must Hide Or Block |
| --- | --- | --- |
| EIC compatibility landing | Editors-in-Chief; authored papers are omitted. | Authors, reviewers, Action Editors, Production Editors, and signed-out users. The landing itself does not grant assignment permission. |
| Action Editor Edge Browser | Editors-in-Chief allowed by the standard assignment invitation and backend checks. | Direct links from denied roles must not expose editable assignment state or permit a write. |
| Reviewer assignment page and Edge Browser | Handling Action Editor and Editors-in-Chief allowed while reviewer assignment is active; editors follow Journal/TMLR conflict-recusal policy. | Authors, ordinary reviewers, Production Editors, public users, and post-decision paper states. |
| Resubmission continuity assignment | Non-conflicted Editors-in-Chief when prior eligible participants exist. | Ordinary new submissions, resubmissions without eligible continuity candidates, and EICs blocked by the standard OpenReview conflict check. |

Denied users may see public or role-appropriate paper content, but they must not
see assignment candidate lists, hidden eligibility signals, selected-candidate
state, assignment submit controls, operational setup notes, or paper-private
reviewer and AE identity details. Assigned reviewers may see their paper's
handling Action Editor identity for communication; this does not expose other
reviewer identities or grant assignment controls. Authors must not see the
handling Action Editor identity.

## Candidate Visibility And Selection

- Candidate tables may show names, institutions, role status, load,
  availability, matching or affinity signals, and conflict status when
  the viewer is allowed to assign for that paper.
- The AE candidate pool spans the base role. Regular-ineligible and managed
  track eligibility edges classify Track Score; they do not prohibit an
  ordinary cross-track assignment. Multiple track preferences may apply to
  the same editor.
- Candidate rows must explain why a person cannot be selected when the reason
  is known, such as unavailable, inactive, at load limit, not in
  the required role, or blocked by OpenReview's conflict result.
- OpenReview performs the conflict checks, including author conflicts. JMLR
  does not create a separate conflict system.
- If the native assignment surface exposes a supported explicit override for a
  conflict result, only the authorized EIC or AE may submit it. Availability,
  load, role membership, duplicate assignment, and paper state remain separate
  eligibility checks and are not changed by that override.
- Selection and submission use the controls rendered by the native Edge
  Browser. A supported native override, when present, still requires its
  visible confirmation.
- Reviewer selection must remain within the configured paper target and
  candidate eligibility. A rendered selectable row does not bypass the
  documented checked-assignment rules.
- A supported conflict override changes only the conflict result that the
  native assignment surface permits it to change. It must not enable an
  unavailable, overloaded, inactive-role, already-assigned, wrong-stage, or
  otherwise blocked row.
- Action Editor and reviewer edits use their standard checked assignment edges;
  an override label is carried only when the native path explicitly supports
  it.
- Candidate preview, search, and selection state are private operational
  information. Authors, reviewers, PE, public users, and unrelated signed-in
  users must not see it.

## Direct Links And Role Context

- Opening an assignment page directly must apply the same role and paper
  permission checks as opening it from a console or paper page.
- Links from the EIC compatibility landing and paper-specific reviewer
  launchers must preserve the active role context so a multi-role user does not
  accidentally see or submit using the wrong role.
- Paper and status-table links are navigation only and must not bypass checked
  assignment controls.

## Reviewer Assignment Page Rules

- Reviewer assignment starts from the paper-specific reviewer assignment page,
  not from a raw role-administration page or unchecked assignment surface.
- Reviewer assignment uses the unchanged standard Edge Browser. JMLR adds no
  paper-specific launcher, previous-reviewer list, or dedicated continuity
  button to it.
- A resubmission's paper-scoped Action Editor group is added as a member of the
  immediately previous round's Action Editor group, at submission and again
  before each later AE assignment. That membership is what lets the current
  Action Editor open the previous round: its submission, decision, reviews,
  reviewer assignments, and the anonymous reviewer groups that say which
  reviewer wrote which review. Only the immediately previous round is reached;
  earlier rounds are not.
- Membership never confers an anonymous Action Editor signature on the previous
  round, so no prior decision, approval, or comment can be signed through it,
  and prior-round assignment edits stay blocked by the ordinary decided-paper
  rule.
- The Action Editor selects prior reviewers by name in the standard browser's
  reviewer search. The default browse filter hides reviewers with pending
  reviews, but search can reach them. Below `Custom Max Papers`, the enabled
  Assign control sends the ordinary checked request and the backend may apply
  the prior-history exception. At the native custom maximum, Assign is disabled
  before any request reaches the backend; JMLR adds no custom bypass.
- Assigning a prior reviewer still requires current base Reviewer membership
  and a successful checked assignment. The OpenReview conflict result,
  unavailability, duplicate assignment, and inactive paper state remain
  blocking.
- Reviewer assignment controls should live on the reviewer assignment page.
  The paper forum must not show reviewer-assignment entry points or inline
  controls that add or remove reviewer assignments.
- Existing-reviewer assignment candidates follow the standard
  OpenReview conflict, availability, browser-capacity, and backend pending-review
  rules. External email invitations preserve their paper-specific
  invite/accept/decline path; after acceptance they may use their established
  backend pending-review exception.
- Assignment and invitation actions use the due date supplied by the
  reviewer-assignment workflow.
- Existing assigned reviewers, pending external requests, accepted external
  reviewers, declined responses, and expired requests should be shown only
  to allowed operational roles.
- While reviewer status is loading, the page must say so instead of leaving a
  blank status area. If status loading fails, the page must retain its context,
  explain the failure, and provide a retry control.
See [OpenReview Model](openreview-model.md) for the platform terms behind paper
pages, role pages, assignment records, and checked workflow actions.

## Validation

Run `python3 scripts/check_source_assembly.py` and the focused reviewer
assignment pytest checks after changing this page.
