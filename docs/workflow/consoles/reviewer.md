# Reviewer Console

The Reviewer Console is the reviewer entry point for assigned papers and
the reviewer's preferences.

| Area | Shows | Expected Action |
| --- | --- | --- |
| Pending tasks | Assigned reviews that need reviewer action. | Open the paper and submit review content. |
| Assigned papers | Papers assigned to the reviewer. | Read paper material and allowed review-stage content. |
| Assignment Availability | Reviewer self-service availability control. | Pause or resume new assignments. |
| Max Active Reviews | Native reviewer-browser capacity. | Store the `Custom Max Papers` value used to enable or disable Assign; this does not replace the backend's ordinary one-pending-review rule. |
| Expertise Selection | Reviewer self-service expertise profile. | Update expertise used for assignment matching. |

Reviewer self-service controls do not change current paper assignments.

## Visibility And Permissions

- Reviewer paper links open the paper as a reviewer.
- Reviewers may see their own assigned paper material, own review tasks, own
  review content, and their preferences.
- Reviewers must not see AE/EIC assignment controls, reviewer-management
  candidate lists, other reviewers' identities, reviewer-rating metadata, role
  administration controls, or publication controls.
- Assignment availability, browser capacity, and expertise affect future
  assignments. Reviewers retain access to their current assigned papers.
- Saving a self-service preference should give the reviewer visible confirmation
  or retain a clear current-state value. Invalid values should be rejected or
  left unchanged rather than silently changing future assignment eligibility.
