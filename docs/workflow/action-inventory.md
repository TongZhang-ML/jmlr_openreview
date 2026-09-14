# Action Inventory

This page gives reviewers one place to find visible workflow actions. Detailed
behavior belongs in the linked action pages.

| Action | Where it appears | More details | What it does |
| --- | --- | --- | --- |
| Submit paper | Venue landing and Author Console | [Lifecycle](lifecycle.md) | Creates a JMLR submission with metadata and files. |
| Revision | Active paper page when the native author action is available | [Lifecycle](lifecycle.md#main-actions) | Updates the existing submission without creating a new forum or changing its immutable track and previous-paper link. |
| Withdrawal | Pre-acceptance paper page when the native author action is available | [Lifecycle](lifecycle.md#main-actions) | After author confirmation, moves the paper to Withdrawn, closes its paper actions, and notifies the handling AE and assigned reviewers. |
| Linked resubmission | Venue New Submission form after an eligible rejection | [Lifecycle](lifecycle.md#submission-and-resubmission-rules) | Creates a new paper linked to the immediate predecessor and inherits its actual track. |
| Open paper | EIC compatibility landing | [Assignment pages](assignment-pages.md) | Opens the normal paper forum without changing assignments. |
| Edit Action Editor | EIC compatibility landing and Action Editor Edge Browser | [Assignment pages](assignment-pages.md) | `Edit AE` opens the paper-filtered native Edge Browser; its checked assignment edge adds or removes the handling AE. |
| Edit reviewers | EIC compatibility landing and the paper's reviewer assignment page | [Reviewer assignment](actions/reviewer-assignment.md) | Opens the reviewer browser for checked additions, invitations, due dates, and removals. |
| Submit review | Reviewer paper page | [Review](actions/review.md) | Records the six structured review assessments; it does not collect an editorial recommendation or review file. |
| Official Comment | Author, reviewer, AE, or EIC paper page | [Official Comment](actions/official-comment.md) | Sends a paper-specific communication record to selected permitted readers. |
| Desk Rejection | EIC paper page before AE assignment | [Decision](actions/decision.md) | Directly records a terminal pre-AE rejection with brief reasons; no second EIC approval is required. |
| Review Approval: Desk Reject | Assigned AE paper page, then EIC Pending Tasks when automation is disabled | [Decision](actions/decision.md) | Creates the standard AE desk-rejection recommendation and EIC approval task; approval rejects and notifies authors, while decline continues as Appropriate for Review. |
| Decision | AE/EIC paper page after the review threshold | [Decision](actions/decision.md) | Records and releases the post-review editorial outcome when the workflow permits it. |
| Reviewer Rating | Assigned AE paper page and reviewer-rating launcher; EIC read access | [Reviewer rating](actions/reviewer-rating.md) | Records the single required rating enum for an eligible submitted review. |
| Camera-ready revision | Author paper page | [Camera-ready revision](actions/camera-ready-revision.md) | Collects final files and publication metadata after acceptance. |
| Verify camera-ready revision | AE/EIC paper page | [Camera-ready revision](actions/camera-ready-revision.md) | Approves the latest final material; corrections are requested through a restricted Official Comment before approval. |
| Retraction / Retraction Approval | Accepted paper, then EIC Pending Tasks | [Accepted-paper retraction](actions/retraction.md) | An author requests retraction; an EIC approves or declines. Approval retracts the OpenReview accepted record, after which the responsible EIC manually contacts Production Editors about external `jmlr.org` follow-up; OpenReview sends no automatic Production Editor change notice. Decline creates no manual-contact requirement. |
| Download publication files | Production Editor console Ready or Published row | [Console controls](actions/publication-controls.md) | Lazily downloads `publication.json`, the final PDF, and any optional supplement without changing workflow state. The files come from the private metadata edge and accepted root. |
| Mark published | Production Editor console Ready row | [Publication](actions/publication.md) | Updates the paper's existing private state edge from `Ready` to `Published`. |
