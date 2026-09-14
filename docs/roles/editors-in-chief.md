# Editors In Chief

## Your Work

- Oversee venue-wide OpenReview operations.
- Use the compatibility landing and standard OpenReview Edge Browsers to inspect or change assignments.
- Manage venue roles and Action Editor track eligibility.
- Intervene in paper workflows when needed.
- Review recruitment and operational changes before they affect the venue.

## Where To Go

Use the tabbed Editors-in-Chief console to open the venue, assignment browsers,
OpenReview recruitment, reviewer reports, and role-management links. It is
navigation, not a lifecycle dashboard. Periodic AE matching is an explicit EIC
workflow: Prepare creates the native configuration, Run Matcher computes a
proposal, and Deploy is a separate EIC action after inspection. These operator
steps do not appear as Pending Tasks.

The console's Role Management tab links the standard group editors, the Action
Editor availability browser, and the JMLR Action Editor membership and
track-eligibility manager. It is navigation, not a separate page or a paper
assignment path. See
[Action Editor Membership And Track Eligibility](../workflow/action-editor-eligibility.md).
Recruitment behavior is described in
[Role Recruitment](../workflow/role-recruitment.md).

## Main Actions

| Action | When to use it |
|---|---|
| Submissions | Open the JMLR venue or a paper forum for paper-specific work. |
| Pending Tasks | Read the normal automation guidance and handle exceptional paper-specific work from its forum. |
| Assignment browsers | Open the standard Action Editor or reviewer Edge Browser. |
| Prepare Action Editor batch | After desk triage, prepare the unassigned paper set, then use native Run Matcher, inspect the proposal, and Deploy separately; see [batch assignment](../workflow/assignment-pages.md#periodic-action-editor-batch). |
| Recruitment | Recruit Action Editors or reviewers from the OpenReview recruitment forum. |
| Reviewer Report | Open the reviewer-report forum. |
| Role Management | Use Edit Action Editors for membership and track eligibility; use Edit Action Editor availability and assignments for the per-editor Edge Browser; open standard editors for other roles. |
| Paper actions | Intervene with assignment, reviewer management, decision, or camera-ready actions when appropriate. |

## Notes

Regular submissions normally enter the periodic matching workflow.
Exceptional reassignment may be performed in the standard Edge Browser.
Resubmission continuity is automatic when its base-membership and
conflict checks pass.

Normal paper changes should use checked workflow actions. Broad paper-correction controls should not appear in normal production UI.

Editors-in-Chief use the standard EIC group editor for EIC membership. The last
remaining EIC cannot be removed.

If you are an author or otherwise conflicted on a paper, you should not see operational controls or reviewer identities for that paper.

If you also hold another role, enter papers and assignment browsers from the
Editors-in-Chief Console when acting as EIC. EIC assignment actions require the
editor-in-chief role context.

Production updates and repair require maintainer help and explicit production approval. Detailed assignment behavior is owned by the workflow docs.
