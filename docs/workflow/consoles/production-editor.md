# Production Editor Console

The compact private console joins accepted root notes with their single private
`Publication_State` edge.

| Tab | Contents |
| --- | --- |
| Ready | Accepted, non-retracted roots whose state edge is labeled `Ready`. |
| Published | Accepted, non-retracted roots whose state edge is labeled `Published`. |

Each row shows only the paper number, state, title, OpenReview paper link, and
download controls for `publication.json`, the final PDF, and an optional
supplement. Submitted, Revised, and Accepted dates, the publication identifier,
and the expected JMLR paper URL are not repeated on the worklist. They remain in
the downloaded `publication.json`, which is formed from the private
`Publication_Metadata` edge. File downloads use the accepted root note id and
root file fields. Ready rows also show **Mark published**; Published rows are
read-only history.

Production Editors and Editors-in-Chief may use the worklist. **Mark published**
updates the existing `Ready` edge id to `Published`; it does not create a second
edge. The console uses server-side label-filtered queries, and missing,
duplicate, or invalid state fails closed. The separate venue-written metadata
edge is read-only to the worklist. Neither private edge renders on the forum.
The [Publication](../actions/publication.md) page owns the full state,
permission, and retraction contract.

The console has no review, assignment, decision, camera-ready verification,
recruitment, role-management, or OpenReview publication/retraction controls.
Download failures are row-local and retryable. After an approved accepted-paper
retraction, the root is no longer Ready. There is no automatic Production Editor
notification and no new row, control, task, acknowledgement, or state; the
responsible EIC handles external JMLR website follow-up manually.
