# Publication

Camera-ready verification creates the final restricted OpenReview record.
Production Editors use a script to download accepted papers and publish them on
the JMLR website manually.

## Access and metadata

- Every accepted root and its PDF and supplementary-material fields allow the
  venue, EICs, the paper's assigned AE, its authors, and Production Editors.
  This also applies to an empty supplementary-material field.
- These roles retain access after an EIC Revision, including when the supplement
  remains empty. Reader lists may be normalized without changing that access or
  granting access to unrelated users. Other manuscript content stays unchanged.
- The paper's assigned reviewers may retain access, but their access is not
  required. Unrelated reviewers must not gain access.
- Acceptance writes one private, venue-owned `Publication_Metadata` edge with
  the dates, publication identifier, and expected website URL. EICs and PEs can
  read it. This lets PEs export metadata without access to editorial decisions.
- Files remain on the accepted root. The export downloads those current files
  rather than copying attachments into another OpenReview record.
- PEs use their own account credentials. EIC credentials are not required.

## Production script

[Script operations](../operations.md#production-editors) explains
`scripts/papers.py production list` and `download`. List shows accepted papers.
Optional `--since` and `--until` dates filter by native final acceptance time
(`pdate`, set at camera-ready verification), rather than submission or revision
time. Dates are UTC; since is inclusive and until is exclusive. The list includes
`accepted_at`. A filtered list rejects a record missing that timestamp so it
cannot silently omit an undated paper.
Download saves the final PDF, an optional supplement, and `publication.json`
in a new local paper directory. Existing exports are not overwritten.

There is no custom PE console or Ready/Published state. PEs track website
completion in their existing production process. Listing an accepted paper
does not assert that it remains unpublished.

## Camera-ready reminders

The native camera-ready tasks schedule reminders 1, 7 and 30 days after their
due date. Late invitees are checked before sending. Revision
reminders go to those authors; verification reminders go to the paper's assigned
AE group, not the EIC group. These action reminders remain enabled independently
of the routine EIC FYI opt-outs.

## Retraction and later changes

Each export checks that the root is still accepted. Retracted papers are
excluded from new lists and exports. Existing local downloads are historical
copies; an EIC contacts PEs manually about retractions or later EIC revisions
that require website changes.
