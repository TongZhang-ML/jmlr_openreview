# Review

Reviewers submit reviews from the reviewer paper page or Reviewer Console task.

| Item | Behavior |
| --- | --- |
| Main form | Reviewers complete `Summary Of Contributions`, `Strengths And Weaknesses`, `Requested Changes`, `Broader Impact Concerns`, `Claims And Evidence`, and `Audience`. |
| Recommendation and files | The current review form has no recommendation field and no review-file upload. Editorial outcomes belong to the later Decision action. |
| Visibility before peer release | Authors and the handling Action Editor can read each submitted review; other reviewers cannot. |
| Visibility after peer release | Assigned peer reviewers can read the reviews after automatic release or final acceptance. Reviews remain anonymous to authors and peer reviewers. |
| Unrelated Action Editors | Venue-wide Action Editor membership does not grant access to another editor's private paper forum, decision, or reviews. Access follows the paper-scoped Action Editor group. |
| Corrections | After a review is submitted, corrections or clarifications should use the available contact/editorial communication path unless the paper state allows edit/read review. |
| Rating-start notification | JMLR starts Journal's rating workflow at the paper's expected reviewer count. Journal sends the handling AE the rating and decision email using JMLR's wording. |

## After a review is submitted

- The first review sends the normal `Review posted` notification and completes
  the reviewer's assignment acknowledgement.
- A Decision becomes available after the first active review. This threshold is
  the same for initial submissions, linked resubmissions, and every track.
- Before a decision is submitted, OpenReview shares the reviews with assigned
  peer reviewers and opens reviewer rating when the paper reaches its
  [expected reviewer count](reviewer-assignment.md#set-the-number-of-expected-reviewers).
  The handling AE receives the standard rating and decision email.
  Reviews that arrive later during review get a rating task of their own.
- Lowering the expected count to a number already met starts the same workflow.
  Raising the count after release preserves peer access and the rating tasks
  already opened.
- Deleting a review returns it to Journal's pending-review count. Review edits
  and deletion do not change the reviewer's active-assignment capacity.
- Editing a review may send a `Review edited` notification, but it does not
  repeat the first-submission effects or create another Decision action.
