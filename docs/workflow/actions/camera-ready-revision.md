# Camera-Ready Revision

Accepted papers move through author preparation and Action Editor verification
before the final restricted OpenReview record is created.

## Author Preparation

| Material | Requirement |
| --- | --- |
| Final PDF | Required for every track. Upload the final JMLR manuscript. |
| Supplementary material | Optional for every track. Upload at most one PDF or ZIP file. |

The acceptance notice gives the due date for the camera-ready PDF. The
current schedule gives authors four weeks. Authors can still upload after
the due date and may receive overdue reminders.

The camera-ready form contains only the two material fields above. Revision
summaries and correction requests use Official Comment rather than another form
field. All tracks, including OSS, use this same form. Authors may use the
optional ZIP supplement for software; a software upload is not required.

The optional structured `code` project or repository URL is submission
metadata, not a third camera-ready material field. It is available to every
track and need not appear in the final PDF or supplement. See
[Publication](publication.md) for the website export.

Prepare the final PDF with `jmlr2e.sty`. JMLR provides the style file and
`sample.tex` on its [Formatting Templates page](https://www.jmlr.org/format/format.html#template-section).

The official [JMLR Author Guidelines](https://www.jmlr.org/format/authors-guide.html)
describe the general formatting rules for authors and Action Editors.
Open **Camera Ready Revision** for the exact `\jmlrheading{...}` and
`\editor{...}` commands. The form links to JMLR's Formatting Templates and
Author Guidelines. **Camera Ready Verification** gives the Action Editor
the same dates, publication identifier, footer URL, and commands to check
against the PDF. Follow the paper-specific instructions where they differ
from the general guidelines.

Keep the sample’s `lastpage` package. Before `\maketitle`, replace the
sample heading and editor commands with the ones from the form. These print
the submitted, revised, and published dates, publication ID, page range,
footer, and handling editor’s name. Compile twice so the PDF shows the final page number.

The same date rules apply to first submissions and linked resubmissions.

- **Submitted** is the creation date of the oldest submission reached by
  following each `previous_JMLR_submission_url`.
- **Revised** is the creation date of the current submission round. On a
  first-round acceptance it is therefore the same as **Submitted**.
- **Accepted** is the date of the final accepted decision for the current
  round.
- **Published** in the PDF is the calendar month after acceptance. A March
  2026 acceptance prints as `Published 4/26`, whatever day the final PDF
  is uploaded. A December 2026 acceptance prints as `Published 1/27`.
  The heading, volume, copyright year, and footer URL follow the publication
  year. The paper identifier uses the two-digit publication year and the last
  five digits of the submission number, padded with zeros. For example, paper
  42 accepted in December 2026 has ID `27-00042` in volume 28.

If a previous-round link is invalid or a linked submission cannot be retrieved,
the workflow reports an error before generating the heading or publication
metadata. Correct the link or restore access, then retry the failed step.

The author and Action Editor forms display the same dates. Production Editors
receive the submitted, revised, and accepted dates in `publication.json` when downloading the accepted paper with the
[production script](../operations.md#production-editors).

## Decision-Specific Instructions

| Decision | Author action | Action Editor check |
| --- | --- | --- |
| Accept as is | Upload the formatted final PDF and optional supplement by the stated deadline. An Official Comment is optional. | Check the JMLR format and final material. |
| Accept with minor revision | Address the requested changes, upload the revised final PDF and optional supplement, and post a restricted Official Comment summarizing how the decision comments were addressed. | Check both the requested minor revisions and the JMLR format. Reviewers do not re-review the paper. |

For a minor revision, the author sends the summary through the paper's Official
Comment action. The author selects the paper Authors and Action Editors;
Editors-in-Chief also remain readers. The author does not select Reviewers
or public readers.

## Action Editor Verification

The Action Editor checks the latest uploaded PDF against the same JMLR format
instructions and configured Author Guidelines given to the author:

- uses `jmlr2e.sty`;
- uses the heading and editor commands displayed in the verification form;
- renders the displayed volume, year, submitted date, revised date, published
  date, publication identifier, `1–last page` range, and paper-specific JMLR
  URL;
- renders the JMLR copyright and CC-BY 4.0 footer;
- renders the handling Action Editor’s name on the Editor line.

Check the footer URL against the one shown in the verification form. It points
to the paper’s JMLR page at `/papers/v<volume>/<paper_id>.html`. The optional
project or repository URL serves a different purpose.

Regular, OSS, and Award papers use these same PDF format and verification
rules. OSS does not add an MLOSS label to the PDF. Requirements on the
external MLOSS website for a repository or source archive are legacy website
instructions and do not make either the structured `code` URL or supplement
mandatory in OpenReview.

The verification form displays these values rather than asking the Action
Editor to infer them. It also displays the accepted OpenReview title and asks
the Action Editor to confirm that the PDF matches the accepted paper except for
camera-ready formatting and any explicitly approved minor revisions. It does
not ask the Action Editor to compare or approve a separate author list.

For an `Accept with minor revision` decision, the Action Editor also reads the
author's revision-summary Official Comment and verifies the requested changes.

Camera Ready Verification approves the latest camera-ready material. If a
correction is needed, the Action Editor does not approve it. The Action Editor
posts a restricted Official Comment to the paper Authors explaining the needed
correction. The author uploads a corrected PDF, and the Action Editor then
checks the latest upload.

Approval creates the final restricted OpenReview record and hands the final PDF and
optional supplement to the JMLR production workflow. It does not alter earlier
review content or the editorial decision. Review visibility follows the
[existing peer-release rule](review.md).
