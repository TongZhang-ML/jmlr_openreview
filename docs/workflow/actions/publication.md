# Publication

Camera-ready verification creates the final restricted OpenReview record.
Publication on the JMLR website remains a manual Production Editor process.
OpenReview tracks that handoff with one private state edge and a separate
private metadata edge.

## Private State

Acceptance creates exactly one active `JMLR/-/Publication_State` edge for the
accepted root:

| Field | Required value |
| --- | --- |
| `head` | Accepted root note id |
| `tail` | `JMLR` |
| `label` | `Ready` at creation; `Published` after closeout |
| Readers and writers | `JMLR/Editors_In_Chief` and `JMLR/Production_Editors` |

Only the venue may create the initial `Ready` edge. An Editor-in-Chief or
Production Editor may make the sole transition, from `Ready` to `Published`,
by updating that same edge id. The state edge has no copied files, generated
URL, publication metadata, or forum reply.

The consoles request the exact invitation twice with a server-side label
filter: once for `Ready` and once for `Published`. They then require exactly
one active recognized state edge for every accepted root. A missing edge,
duplicate active edges, or a label outside the two-value enum fails closed;
absence never implies `Ready`.

## Metadata And Files

Acceptance separately creates one venue-written `Publication_Metadata` edge.
Its JSON label contains the Submitted, Revised, and Accepted dates, publication
identifier, and expected JMLR paper URL used to generate `publication.json`.
Editors-in-Chief and Production Editors may read this edge, but they do not
write it. Publication state changes never rewrite this metadata.

The accepted root remains the owner of the final PDF and optional supplement.
Acceptance grants Production Editors private access to that root and its file
fields. No bundle or copied file field exists.

The native EIC Revision form preserves that access when an EIC replaces either
file. Acceptance sets the PDF and supplementary-material field readers in its
per-paper invitation to the existing edit readers plus Production Editors.
Other fields, invitation readers, and edit readers are unchanged.

## Production Worklist

| Tab | Contents and controls |
| --- | --- |
| Ready | Accepted, non-retracted roots whose single state edge is labeled `Ready`; rows provide the OpenReview paper, `publication.json`, final PDF, optional supplement, and **Mark published**. |
| Published | Accepted, non-retracted roots whose single state edge is labeled `Published`; rows retain the same downloads as read-only history. |

After publishing on the JMLR website, an Editor-in-Chief or Production Editor
selects **Mark published**. The console reads the exact `Ready` edge by
invitation, head, tail, and label, posts an update with the same edge id and the
`Published` label, then reads that exact `Published` state back. The server
rejects a nonaccepted or retracted root, creation by an editorial role, a
second active edge, a stale edge id, or any transition other than
`Ready` to `Published`.

Neither state edits the accepted root, publishes it on OpenReview, or changes
the external JMLR website.

## Retraction And Later Changes

An approved retraction removes the root from both worklist tabs because it is
no longer accepted. Its existing private state edge is retained unchanged as
history; OpenReview does not create a third publication state. A stale
**Mark published** request fails the server-side accepted-root check.

After a post-acceptance EIC Revision or approved retraction, the responsible
EIC contacts Production Editors manually about any external `jmlr.org`
follow-up. OpenReview sends no automatic Production Editor change notice. A
declined retraction leaves the accepted paper and its current state unchanged.

## Validation

Run `python3 -m pytest -q -o addopts='' tests/source/test_publication_state.py tests/source/test_production_editor_worklist.py tests/source/test_production_editor_final_files.py tests/source/test_accepted_invitation_race.py` and the repository source-assembly checks. Rendered and live checks remain necessary to confirm the deployed edge schema, label-filtered queries, same-id transition, fail-closed console behavior, and Production Editor downloads after native EIC Revision file replacement.
