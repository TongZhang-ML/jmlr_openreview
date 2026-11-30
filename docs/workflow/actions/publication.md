# Publication

After the Action Editor approves the camera-ready files, the paper stays private
on OpenReview. A Production Editor (PE) downloads the files and publishes the
paper on the JMLR website.

## Access and metadata

The venue, Editors-in-Chief (EICs), the assigned AE, the authors, and PEs can
read the accepted submission, its PDF, and its supplement field, even when
that field is empty. These permissions continue after an EIC revision.
OpenReview may update the reader lists while preserving access. The paper’s
assigned reviewers may retain access. Unrelated reviewers have none.

At acceptance, OpenReview creates one private, venue-owned record called a
`Publication_Metadata` edge. It holds the dates, publication ID, and expected
website URL. EICs and PEs can read it. PEs use their own account credentials to export
these details without access to editorial decisions.

## Production script

Use `scripts/papers.py production list` to find accepted papers. Both published
and unpublished papers can appear. There is no custom PE console or Ready/Published state
in OpenReview. PEs track publication on the JMLR website.

The list reports `accepted_at`, the time OpenReview recorded final acceptance
at camera-ready verification (`pdate`). To filter by that time, use `--since`
for the first UTC day to include and `--until` for the first UTC day to
exclude. If a paper lacks the timestamp, the filtered command reports an error.

Use `download` to save the current final PDF, optional supplement, and
`publication.json` from the accepted submission into a new local directory.
Each export preserves earlier downloads. See the [command examples](../operations.md#production-editors).

## Camera-ready reminders

OpenReview schedules reminders for 1, 7, and 30 days after a task’s due date.
It checks for late invitees before sending. Authors receive reminders to
submit the final files. The assigned AE group receives reminders to verify
them. EIC preferences for routine notifications do not affect these reminders.

## Retraction and later changes

The script checks that each paper is still accepted before downloading it.
Retraction removes a paper from future lists and downloads. Earlier downloads
remain on disk. An EIC contacts the PEs directly when a retraction or later
revision requires a change on the website.
