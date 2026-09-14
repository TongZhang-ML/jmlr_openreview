# Accepted-Paper Retraction

This page describes how an author requests retraction of an
accepted paper. Retraction of an external jmlr.org page remains a separate
manual Production Editor action.

## Browser Workflow

| Step | Role and rendered control | Visible and persisted effect |
| --- | --- | --- |
| Request | A paper author opens the accepted paper, clicks `Retraction`, confirms the venue policy, optionally comments, and submits. | The request is visible to Authors, the handling Action Editors, and Editors-in-Chief. A standard paper-scoped `Retraction_Approval` task appears for EICs. |
| Review | An EIC follows `Review retraction` from Pending Tasks, clicks `Retraction Approval`, selects `Yes` or `No`, optionally comments, and submits. | The task disappears. Both the author request and EIC response remain readable only by Editors-in-Chief, the paper Action Editors, and the paper Authors. |
| Approve (`Yes`) | EIC approval of the author request. | The root becomes `JMLR/Retracted_Acceptance`, and Authors receive the standard decision message. The request and response remain private. The responsible EIC must contact Production Editors manually about any external `jmlr.org` follow-up. OpenReview sends no automatic Production Editor change notice. |
| Decline (`No`) | EIC declines the author request. | The accepted root remains accepted and Authors receive the standard decision message. The responsible EIC has no manual Production Editor contact requirement, and OpenReview sends no automatic Production Editor change notice. |

Only an author of an accepted paper may create the request. Only an EIC may
approve or decline it. A Production Editor may see publication controls but
cannot see or invoke either editorial retraction control.

After either approval or decline, both the author request and the EIC response
remain visible only to the paper Authors, its assigned Action Editors, and the
EIC group. Production Editors, unrelated signed-in users, and guests cannot
read either record. A public retraction notice on external `jmlr.org` is a
separate publication action, not disclosure of these editorial records.
The completed paper exposes neither `Retraction` nor `Retraction Approval`.
These visibility and task-removal outcomes must persist after refresh.
Source regression and paired Yes/No browser tests enforce the reader lists;
read-only role audits verify record denial independently of parent-forum access.

## Publication Handoff

Retraction does not rewrite the paper's private `Publication_State` edge or
invent a separate retracted production state. The
[Publication](publication.md) page owns that state contract.

Once a root is retracted:

- it disappears from Ready because it is no longer an accepted root;
- a stale rendered `Mark published` submission fails the server-side accepted
  root check and cannot change the state to `Published`; and
- the responsible EIC manually explains the approved retraction and the required
  external `jmlr.org` correction or removal to Production Editors.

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
