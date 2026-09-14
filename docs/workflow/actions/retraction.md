# Accepted-Paper Retraction

This page describes how an author requests retraction of an
accepted paper. Retraction of an external jmlr.org page remains a separate
manual Production Editor action.

## Browser Workflow

| Step | Role and rendered control | Visible and persisted effect |
| --- | --- | --- |
| Request | A paper author opens the accepted paper, clicks `Retraction`, confirms the venue policy, optionally comments, and submits. | The request is visible to Authors, the handling Action Editors, and Editors-in-Chief. A standard paper-scoped `Retraction_Approval` task appears for EICs. |
| Review | An EIC follows the paper's `Retraction Approval` link under `Pending Editors-in-Chief Tasks`. It opens a new tab. The EIC completes the `Retraction Approval` form with `Yes` or `No`, optionally comments, and submits. | The task disappears. Both the author request and EIC response remain readable only by Editors-in-Chief, the paper Action Editors, and the paper Authors. |
| Approve (`Yes`) | EIC approval of the author request. | The paper becomes `JMLR/Retracted_Acceptance`, and Authors receive the standard decision message. The EIC must contact Production Editors about any website follow-up; see [Production Editor Contact](#production-editor-contact). |
| Decline (`No`) | EIC declines the author request. | The paper remains accepted and Authors receive the standard decision message. No Production Editor contact is required. |

Only an author of an accepted paper may create the request. Only an EIC may
approve or decline it. A Production Editor may download accepted files but
cannot see or invoke either editorial retraction control.

After either approval or decline, both the author request and the EIC response
remain visible only to the paper Authors, its assigned Action Editors, and the
EIC group. Production Editors, unrelated signed-in users, and guests cannot
read either record. A public retraction notice on external `jmlr.org` is a
separate publication action, not disclosure of these editorial records.
The completed paper exposes neither `Retraction` nor `Retraction Approval`.
Refreshing the page does not restore the completed task or change who can read
the request and response.

## Publication Handoff

See [Publication](publication.md) for the script-based production handoff.

Once a root is retracted, it is excluded from accepted-paper lists and new
exports. Existing local downloads remain historical copies.

A declined request leaves the accepted paper eligible for its ordinary private
publication handoff.

OpenReview does not edit or retract the already published external jmlr.org
HTML or PDF. Production Editors perform that external follow-up manually.

## Production Editor Contact

After `Retraction Approval = Yes`, the responsible EIC must contact Production
Editors manually, explain the approved retraction, and state the required
external `jmlr.org` correction or removal. OpenReview sends no automatic
Production Editor change notice and creates no replacement task,
acknowledgement, or state. `Retraction Approval = No` creates no manual-contact
requirement.
