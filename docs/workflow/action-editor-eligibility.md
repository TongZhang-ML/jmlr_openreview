# Action Editor Membership And Track Eligibility

JMLR has one Action Editor role. Regular is permanent; Editors-in-Chief may add, order, and close managed tracks. The initial managed tracks are Open Source Software (OSS) and Award.

## Membership And Eligibility

Every Action Editor belongs to the same public JMLR Action Editors group. Track eligibility does not create another editorial role or grant access to a paper.

| Track | Eligibility rule | New or re-added Action Editor |
| --- | --- | --- |
| Regular | Eligible unless an Editor-in-Chief explicitly excludes the editor. | Eligible |
| Any managed track | Eligible only when an Editor-in-Chief explicitly selects it. | Not eligible |

Eligibility choices are independent. Recruitment acceptance and direct base-group addition need no initialization hook because missing edges produce these defaults.

## Track Registry

The ordered managed-track registry is public. Each entry has an immutable generated ID, editable display name, and an EIC-controlled Open checkbox. Regular is not stored in the registry and remains the permanent default track.

An open managed track appears on the new-submission form. Editors-in-Chief close rather than delete a track, so existing submissions keep their immutable historical track and an authorized resubmission can inherit it. Closed track names are not selectable for ordinary new papers.

An Editor-in-Chief can change tracks without a source deployment. A fixed
build-time-only track list would not support the normal editorial workflow.

## EIC Management Surface

The focused **Edit Action Editors** link opens the **Manage Action Editors**
page, which provides:

- the current base-role member list, always showing Regular and, when selected, one managed track beside it;
- search and filters for Regular or the selected managed-track eligibility;
- direct addition to the base Action Editors group by profile ID;
- row-level eligibility edits followed by an explicit **Save**;
- guarded removal from the base role; and
- a link to **Manage Tracks**.

This is a persistent EIC-only management entry point, not a timed recruitment
invitation. Its source explicitly clears deletion and expiration dates.
Deployment readback must verify that it remains active; browser checks verify
EIC access after refresh and permission denial for unrelated users.

The page does not recruit Action Editors, change assignment availability, or
edit the track registry. Its direct-add control changes only base-group
membership; recruitment remains on the OpenReview recruitment forum, and availability
remains in the standard Action Editor Edge Browser linked as **Edit Action
Editor availability and assignments** on the EIC landing. The focused page handles JMLR
eligibility edits and safe removal. Other venue roles use their
standard OpenReview group editors.

Removing an Action Editor is allowed only after all active papers have been reassigned. Removal ends all active eligibility classifications. Re-adding the person restores only the edge-free Regular-eligible default.

Eligibility changes affect future assignments only. They do not remove an existing paper assignment or change paper-specific access. A paper's actual track becomes immutable at submission; a valid resubmission selects `Previous track`, after which the server stores its predecessor's actual track even if that track is closed.

## Availability And Assignment

Assignment availability is one private global gate for every track. Missing
availability means Available. Action Editors update their own value through
self-service; Editors-in-Chief use **Edit Action Editor availability and
assignments**, which opens the standard Edge Browser and exposes individual
Action Editors rather than the signed-in user's Action Editor console.

The standard assignment page handles base-role membership and normal
paper-assignment permission. Ordinary assignment retains native conflict and
availability checks. Track eligibility records express matching preferences;
an EIC may assign an editor from another track. JMLR does not add a second
Action Editor quota at final assignment.

The [periodic Action Editor batch](assignment-pages.md#periodic-action-editor-batch)
applies these track rules across one shared Action Editor pool and one global
load limit. Track compatibility supplies a binary Track Score as the fourth
native matching input. It creates no conflict and no separate per-track
capacity. The native browser can order by Track Score and Affinity Score; the
assignment-page owner describes preparation and the exact native controls. It
has no score-value filter.

Previous-AE continuity is the limited exception. The checked assignment first
requires an active submission, an authorized actor who is not an author,
standard assignment permission, and no OpenReview conflict. Only after
those gates pass, validated previous-AE history may proceed even when the
previous AE is currently unavailable. Track compatibility is a preference,
not an exclusion, for both continuity and ordinary assignment. If continuity
cannot assign the previous AE, the paper returns to ordinary assignment with
all ordinary gates.

## Public Information

Action Editor membership, the track registry, and active eligibility edges are public so the JMLR website can publish its editorial board by track. Availability remains private. Expired eligibility history is readable only by the Editors-in-Chief and affected editor. Public lists must intersect active eligibility with current base membership.

## Validation

Run `python3 scripts/check_source_assembly.py` and the focused track and Action
Editor pytest checks after changing this page. Browser checks should cover
registry editing and date boundaries, direct membership editing, recruitment
acceptance, eligibility edits, guarded removal, ordinary assignment filtering,
and resubmission continuity.
