# Camera-Ready Revision

Accepted papers move through author preparation and Action Editor verification
before the final restricted OpenReview record is created.

## Author Preparation

| Material | Requirement |
| --- | --- |
| Final PDF | Required for every track. Upload the final JMLR manuscript. |
| Supplementary material | Optional for every track. Upload at most one PDF or ZIP file. |

The camera-ready form contains only the two material fields above. Revision
summaries and correction requests use Official Comment rather than another form
field. All tracks, including OSS, use this same form. Authors may use the
optional ZIP supplement for software; a software upload is not required.

The optional structured `code` project or repository URL is submission
metadata, not a third camera-ready material field. It is available to every
track and need not appear in the final PDF or supplement. See
[Publication](publication.md) for the website export.

Authors prepare the final PDF with the canonical OpenReview-specific
[`jmlr_or.sty`](https://raw.githubusercontent.com/JmlrOrg/jmlr-style-file/master/jmlr_or.sty)
and may start from the canonical
[`sample_or.tex`](https://raw.githubusercontent.com/JmlrOrg/jmlr-style-file/master/sample_or.tex).

The official [JMLR Author Guidelines](https://www.jmlr.org/format/authors-guide.html)
describe the general formatting rules for authors and Action Editors.
For paper-specific instructions, open the Camera Ready Revision form. It links
the Guide, canonical style, and canonical sample, then provides the exact paper-specific
`\jmlropenreviewdates{...}` block. The Camera Ready Verification form repeats
the exact dates, publication identifier, footer URL, and generated block for the
Action Editor's rendered-result check. Where the general page differs from the
paper-specific OpenReview instructions, the paper form governs.

The generated block supplies the submitted, revised, and accepted dates, the
JMLR publication identifier, and the metadata needed for the JMLR first-page
heading, page range, and footer. Author names and affiliations remain ordinary
manuscript content.

The date provenance is the same for every role and every number of linked
resubmissions:

- **Submitted** is the creation date of the oldest submission reached by
  following each `previous_JMLR_submission_url`.
- **Revised** is the creation date of the current submission round. On a
  first-round acceptance it is therefore the same as **Submitted**.
- **Accepted** is the date of the final accepted decision for the current
  round. It is not the camera-ready upload date.

The author and Action Editor forms display the same values. Production Editors
receive them in `publication.json` when downloading the accepted paper with the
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

- uses `jmlr_or.sty`;
- contains the exact paper-specific `\jmlropenreviewdates{...}` block displayed
  in the verification form;
- renders the displayed volume, year, submitted date, revised date, published
  date, publication identifier, `1–last page` range, and paper-specific JMLR
  URL;
- renders the JMLR copyright and CC-BY 4.0 footer;
- does not render an Editor line.

The paper-specific JMLR URL is the publication attribution URL, not the
optional project or repository URL. The verification check derives its expected
`/papers/v<volume>/<paper_id>.html` path from the same generated volume and
publication identifier used in the PDF. It permits only the established
HTTP/HTTPS and `www` redirect variants and does not rely on a visual comparison
for URL identity.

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
