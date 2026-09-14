# Assignments

Assignment permissions, conflicts, availability, quotas, paper groups, and
notifications follow Journal's rules. EICs and AEs use native assignment pages for individual
changes; periodic AE matching is operated by a script.

JMLR does not override `action_editors_max_papers`. The pinned Journal default
is 12 non-archived AE assignments, subject to individual quota overrides and
native availability and active-paper eligibility checks. This is not an annual
quota or an unlimited-load setting. Archiving completed assignments releases
quota; a decision alone does not remove its assignment edge.

JMLR sets `ae_max_active_submissions: 4`. At batch preparation, an AE already
handling four or more active submissions without an AE decision receives no
ordinary batch capacity. This is an eligibility gate, not a four-paper lifetime
quota or a restriction on direct EIC assignments. Reserved returning work counts
toward this gate when computing capacity for ordinary papers; the returning
assignments themselves retain the exception below.

### Returning resubmissions

For a linked resubmission, the script reserves its previous AE when that AE is
still on the roster, available, and conflict-free. This assignment bypasses the
total-assignment quota and active-undecided-paper gate, not availability or
conflicts. Track is not a restriction. Current and archived prior-round
assignment edges are consulted; multiple distinct previous AEs require manual
resolution rather than an arbitrary choice.

If there is no eligible previous AE, the paper enters ordinary native matching.
Fresh conflict computation and availability checks are required when reserving,
inspecting, and deploying a returning assignment. A later change blocks
deployment; the script does not silently substitute another AE after inspection.

Reserved resubmissions stay Submitted until deployment, outside the native
Assigning AE pool. Ordinary papers use the native matcher with remaining
capacity reduced for reserved returning work; the quotas themselves are not raised.
The combined proposal needs explicit inspection and deployment. An entirely
returning batch requires no affinity scores or remote matcher run; the `run`
step acknowledges its fixed proposal locally. This is a JMLR script exception,
not a change to native Journal's general matching policy.

The script checks that each returning assignment has completed before reporting
success. A failed assignment or paper-state change is not retried automatically.
The ordinary matching pool is checked again before run,
inspection, and deployment.

## Periodic Action Editor batch

The [matching command](../../scripts/papers.py) provides four explicit phases:
prepare, run, inspect, and deploy. See [Script operations](operations.md) for
authentication and command examples.

- Preparation includes unassigned Submitted and Assigning AE papers. No author
  AE recommendations are required or fabricated. Authors may optionally suggest
  up to three AEs on the [native recommendation page](../roles/authors.md#optional-ae-recommendations).
  Available recommendations are matching preferences; missing ones do not
  delay preparation or direct EIC assignment.
- Journal creates the ordinary matching configuration and local load quotas. Native Track
  Score and resubmission scores are preferences; cross-track assignment remains
  possible. Weights come from the native configuration.
- Run submits the exact native configuration to the matching service. Inspect
  reports status and proposed assignments.
- Deploy requires Complete status (native configuration, or local run for an
  entirely returning batch), a complete inspected proposal, and an explicit
  confirmation flag. Each assignment uses the native invitation.
- One operator runs a batch at a time. Preparation changes paper state and
  quotas. After a failed or uncertain write, inspect the configuration and queue
  before retrying; there is no automatic rollback or retry of mutations.
- A local result file records the configuration and paper IDs. Keep it private;
  it is operational evidence, not repository source.

## Individual assignments

EICs use the native AE assignment browser. Handling AEs use the native reviewer
assignment page. Native controls enforce the current paper's permissions and
assignment rules; JMLR adds no alternate picker or continuity bypass.

An AE assigned to a linked resubmission can read the previous submission,
reviews, and decision. Reviewers are not automatically reused, and a former AE
may retain access to the previous paper.
