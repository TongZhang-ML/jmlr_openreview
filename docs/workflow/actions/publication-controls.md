# Production Editor Console Controls

The Production Editor console is the only publication-work surface in
OpenReview. It has Ready and Published tabs and adds no action to a paper forum.

## Controls

- **OpenReview paper** opens the root forum without changing state.
- **Download final PDF** fetches the PDF using the accepted root note id.
- **Download supplement** appears only when the accepted root contains a
  supplement and fetches that root field.
- **Download publication.json** generates the file from the private immutable
  metadata edge; the worklist row does not display those metadata values.
- **Mark published** appears only on Ready rows and changes that paper's
  private `Publication_State` edge from `Ready` to `Published`.

Downloads are lazy, authenticated, row-local, and retryable. The
[Publication](publication.md) page owns state queries, transitions,
permissions, failure behavior, metadata separation, and retraction handling.

## Validation

Source tests cover the root download ids, Ready/Published classification,
permission shape, and idempotency guards. Managed browser and live tests must
confirm rendered tabs, real downloads, and the OpenReview Edge API behavior.
