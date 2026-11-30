# Decision

The available decision action depends on the paper stage and whether an Action
Editor has been assigned.

Released private Decisions are readable by EICs and the paper's Action Editors,
Reviewers and Authors. Venue-wide AE membership alone does not grant access.

## Before review

EICs can also review downloaded unassigned submissions and use the
[batch desk-rejection command](../operations.md#batch-desk-rejection). It uses
the same per-paper Desk Rejection invitations and author notifications as the
normal workflow, with a saved preview and explicit confirmation.

| Situation | Who acts | What happens |
| --- | --- | --- |
| No Action Editor has been assigned | EIC | `Desk Rejection` records brief reasons and ends the submission. No second approval is required. |
| An Action Editor has just been assigned | Handling AE | Review Approval offers `Appropriate for Review` or `Desk Reject`. The first starts reviewer assignment. The second sends the recommendation for EIC approval. |

Before an AE is assigned, a desk rejection comes from the Editors-in-Chief.
If an assigned AE recommends desk rejection and it is approved, authors see
the reasons under the paper’s anonymous AE signature. Replies to either
decision email go to the journal. The handling AE stays anonymous to authors
throughout screening. When a paper enters review, its authors
can see the handling AE's name. Other AEs gain access only through a paper
assignment, including the [returning resubmission workflow](../assignment-pages.md#returning-resubmissions).

Automatic desk-rejection approval is enabled by default. When it is disabled,
an EIC approves or declines the AE recommendation from Pending Tasks. Declining
returns the paper to the normal review path. Authors receive the standard
`Review Approval edited` notice that the submission is appropriate for review,
and can see the handling AE's name as on any other paper entering review.

Review Approval asks AEs to consider JMLR's submission requirements, scope and
suitability for review. Its guidance must not list lack of anonymization as a
desk-rejection reason: JMLR uses [single-blind review](../lifecycle.md#submission-and-resubmission-rules).

## After reviews

The Decision form becomes available after one submitted active review, for
both first submissions and linked resubmissions.

The handling AE or an EIC may submit the Decision when the paper state allows
it. The [expected reviewer count](reviewer-assignment.md#set-the-number-of-expected-reviewers)
starts at three and can be adjusted for the paper.

| Outcome | What authors can do next |
| --- | --- |
| `Accept as is` | Complete Camera Ready Revision. |
| `Accept with minor revision` | Make the requested changes, explain them in an Official Comment, and complete Camera Ready Revision. Reviewers do not re-review the paper. |
| `Reject` | The submission ends without a resubmission action. |
| `Reject with encouragement to resubmit` | Start a native `New Submission`, select the appropriate Track, and paste the previous-paper URL into `Previous JMLR submission URL`. |

The encouragement option is Journal's `resubmission_of_major_revision`
checkbox with JMLR wording. The
[lifecycle admission rule](../lifecycle.md#submission-and-resubmission-rules)
requires it on the approved rejection before permitting a linked resubmission.

Automatic decision approval is also enabled by default. When it is disabled,
the normal EIC Decision Approval task remains available. An EIC-authored
Decision always uses that approval task.

An AE-authored Decision sends the submitter the standard `Decision posted`
acknowledgement with the exact paper and decision-note link. Journal omits that
sender acknowledgement for an EIC-signed Decision; the assigned AE still receives
the native posted notice.

Approval sends the assigned Action Editor a `Decision approved` notice. Because JMLR keeps paper
records private, that notice says the decision is available to the paper's
authors and assigned reviewers; it must never say that the decision is public.

## After acceptance

Authors see the active Camera Ready Revision action and its deadline. The paper
remains marked `Decision pending for JMLR` until Camera Ready Verification
creates the final restricted OpenReview record.

The [automatic peer release and rating workflow](review.md#after-a-review-is-submitted)
uses the paper's expected reviewer count. Ratings are internal editorial information.
