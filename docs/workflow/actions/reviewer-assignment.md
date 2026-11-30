# Reviewer Assignment

Handling Action Editors use Journal's native reviewer assignment page to search,
assign, invite, and remove reviewers. EICs may intervene through native controls
when their role and the paper stage permit it.

## Set the number of expected reviewers

On the paper's forum, find the private **Number of expected reviewers** note
and choose **Edit** on that note. Use the dropdown to choose **1**, **2**, or
**3**, then click **Submit**. New notes start at **3**. The assigned AE or an EIC
can change the number while the paper is under review, until a decision is
submitted. Authors of the paper cannot see or edit this setting.

The task is complete once the number of active assignments reaches the target.
Pending invitations do not count. OpenReview sends the usual overdue reminder
while the task is open and the paper is below target. You can assign more
reviewers than the target.

Reviewer Assignment tasks created before this feature use the default of three.
See [Review](review.md#after-a-review-is-submitted) for how the count affects
peer sharing, rating, and the email to the AE.

## Reading the assignment browser

| Where | What it means |
| --- | --- |
| **Assignments (2)** beside a paper in the left column | Two reviewers are assigned to that paper. |
| **Assignments: 2** on a reviewer's row | That reviewer is assigned to two papers, including the selected paper if assigned. |
| **Assignment : 1** on a light-green reviewer row | That reviewer is assigned to the selected paper. The `1` is OpenReview's assignment weight. |

Use **Order By → Affinity Score** to sort reviewers by OpenReview's estimate of
how closely their publication expertise matches the selected paper. When a
score is missing, assess the reviewer's expertise from their profile or
publications. Assignment eligibility still follows the rules below.

## Inviting someone outside the reviewer pool

1. Select the paper and scroll to the bottom of the reviewer column.
2. Enter the person's email address in the unlabeled text field immediately
   to the left of **Invite Assignment**. The field has no placeholder text.
3. Click **Invite Assignment**.

Someone without an OpenReview account can sign up with the invited address.
The invitation becomes an assignment once they accept and have an active profile.

## Native rules

Conflicts, availability, pending-review limits, capacity, external invitation
responses, and removal restrictions follow Journal's rules.

Journal sets a default reviewer quota of six and allows individual overrides.
A separate rule usually limits an official pool reviewer to one unfinished
review at a time. While that review is pending, the reviewer cannot take
another assignment.

Journal skips the availability and pending-review checks for volunteers and
reviewers outside the official pool. It also skips the pending-review check
for reviewers with an active assignment on the previous round of a linked
resubmission. Journal checks conflicts in all cases.

Due dates and assignment notifications follow the native forms and configured
review period.

## Reviewers on a linked resubmission

1. In the AE console, open the linked resubmission from **Assigned Papers**.
2. On the new paper's private forum, look for **Previous reviewers**. The
   note lists the names and OpenReview profiles of reviewers whose reviews
   are still on file from the previous round. If there are no such reviews,
   no note appears.
3. Open **Modify Reviewer Assignments** in the AE console and select the new
   paper. Enter the reviewer's name or OpenReview profile ID in **Search all
   reviewers…**. Check the profile before clicking **Assign**. If they are
   outside the reviewer pool, use [Invite Assignment](#inviting-someone-outside-the-reviewer-pool).

You decide whom to assign in each round. After verifying the private
**Previous reviewers** note, JMLR records an exception for the reviewers it
lists. For this resubmission, Journal skips their availability and
pending-review checks, even after the previous assignments are archived.
Journal still checks conflicts.

The venue and the AEs assigned to the resubmission can read the note. If the
handling AE changes, the incoming AE gets access through the paper’s AE group.
Authors from either round are excluded, even if they also hold an editorial
role. Reviewer status or an AE assignment on another paper does not grant
access. The reviews on the previous forum keep their anonymous signatures.
