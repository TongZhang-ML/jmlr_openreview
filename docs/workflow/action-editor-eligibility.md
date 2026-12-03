# Action Editor Tracks

Journal's native `tracks` setting lists Regular and OSS. The first
track is the default; an AE with no Track edge belongs to Regular.

EICs manage membership through native role controls and set one track per AE
through the native `JMLR/Action_Editors/-/Track` edge browser. Track compatibility
is a matching preference, so cross-track assignment remains possible.

Submission starts background affinity computation for both AEs and reviewers.
Journal makes the scores available after computation finishes; they need not be
ready immediately. Batch matching uses these scores rather than computing them
and refuses ordinary matching when affinity scores are missing.

Track scores are also set up for each submission. Changing an AE's track does
not automatically refresh existing papers' scores. Before a batch, check that
the scores reflect the intended tracks.

Award is a historical track on existing records. Before applying the updated
track list to an existing venue, check for unassigned Award papers and AE Track
edges labeled `Award`. Resolve those assignments and classifications before
running a batch. Batch preparation requires a configured track for every
queued submission.

See [assignments](assignment-pages.md) for script operation.
