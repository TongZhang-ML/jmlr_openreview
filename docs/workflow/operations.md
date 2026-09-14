# Paper operations

Use `scripts/papers.py` for paper operations. Each command has its own `--help`.

| Command | Purpose | Account |
| --- | --- | --- |
| `screening` | List and download unassigned papers for local review | EIC |
| `deskreject` | Preview and submit reviewed desk rejections | EIC |
| `ae_matching` | Prepare, run, inspect, and deploy AE assignments | EIC |
| `production` | List and download accepted papers | PE or EIC |
| `archive` | Preview and archive completed assignments | EIC |

Run commands from the repository root after following the
[installation instructions](../../README.md). Test configuration changes on DEV
before using them on a shared venue.

## Authentication

Use your own account with the role required by the command. Always set
`--base-url` to the API you intend to use; the examples below use DEV.
Each script's `-h` or `--help` explains how to sign in, including how to use a
token from `~/.env`.

## Screening

Screening is read-only. It includes accessible Submitted or Assigning AE papers
without an AE assignment. Recusals and other server access restrictions still
apply. Date filters use submission creation time: `--since` includes the start
date and `--until` excludes the end date, both at midnight UTC.

```bash
.venv/bin/python scripts/papers.py screening --base-url https://api2.dev.openreview.net list
.venv/bin/python scripts/papers.py screening --base-url https://api2.dev.openreview.net download --output build/screening
```

The download saves PDFs, paper metadata, and a review CSV with paper IDs and
blank reasons in a new private directory. Keep these files private. Editing
the CSV makes no server changes. To prepare desk rejections, retain only papers
you intend to reject. A reason is optional: leave it blank to use the standard
desk-rejection email without a paper-specific comment, or enter a comment to
record in the paper's Desk Rejection note. The email itself is unchanged.
Every retained row selects a paper for rejection, even when its reason is blank.
Unfinished or interrupted exports must be reviewed before use; use a new output directory
for a fresh export.

## Batch desk rejection

This command is for EIC screening of unassigned papers, not AE recommendations
or post-review decisions. It uses Journal's normal per-paper Desk Rejection
invitations, so the normal permissions, lifecycle processing, and author
notifications apply. No affinity or track scores are needed.

```bash
.venv/bin/python scripts/papers.py deskreject --base-url https://api2.dev.openreview.net --request-id REQUEST_ID --record build/deskreject.json preview --csv build/screening/review.csv --screening-record build/screening/screening.json
.venv/bin/python scripts/papers.py deskreject --base-url https://api2.dev.openreview.net --request-id REQUEST_ID --record build/deskreject.json apply --confirm
```

Preview checks the selected papers against the downloaded `screening.json`
record, then saves the reviewed papers, optional reasons, and invitation details
without server changes. If a paper has changed since download, download and
review it again before continuing. Review the saved record before applying it.
Apply requires the same API, journal request,
and unchanged reviewed papers, assignments, and invitations. It also rechecks
each paper immediately before submitting its rejection. Papers must still be
unassigned and eligible for screening.

Run one operation at a time and avoid concurrent editorial changes. Applying
sends real author notifications and cannot be rolled back as one transaction.
The record is marked in progress before the first write; completed, failed,
or in-progress records cannot be replayed. If a request or callback fails,
inspect the server and resolve any partial result before preparing a new run.
Never retry an uncertain rejection automatically.

## Action Editor matching

Use an account authorized to run Journal matching, and replace `REQUEST_ID`
with the journal's request note ID. The commands below share a local JSON file
that records the batch and its progress. Keep this file private and use a new
file and label for each batch.

```bash
.venv/bin/python scripts/papers.py ae_matching --base-url https://api2.dev.openreview.net --request-id REQUEST_ID --record build/matching.json prepare --label weekly
.venv/bin/python scripts/papers.py ae_matching --base-url https://api2.dev.openreview.net --request-id REQUEST_ID --record build/matching.json prepare --label weekly --confirm
.venv/bin/python scripts/papers.py ae_matching --base-url https://api2.dev.openreview.net --request-id REQUEST_ID --record build/matching.json run --confirm
.venv/bin/python scripts/papers.py ae_matching --base-url https://api2.dev.openreview.net --request-id REQUEST_ID --record build/matching.json inspect
.venv/bin/python scripts/papers.py ae_matching --base-url https://api2.dev.openreview.net --request-id REQUEST_ID --record build/matching.json deploy --confirm
```

1. **Preview:** `prepare` without `--confirm` shows the eligible papers and any
   reserved returning AEs. It makes no server changes.
2. **Prepare:** `prepare --confirm` saves the paper IDs before changing the
   server, then prepares papers that need matching. Assignments to returning
   AEs are recorded separately; see
   [returning resubmissions](assignment-pages.md#returning-resubmissions).
   Preparation does not create author recommendations or a custom track matrix.
3. **Run:** `run --confirm` starts matching and returns without waiting for it
   to finish. If every paper is returning to its prior AE, this step only updates
   the local record; it needs neither a remote matcher nor affinity scores.
4. **Inspect:** `inspect` shows progress and the proposed assignments. Review
   the complete proposal, including returning assignments. Its fingerprint
   identifies the exact proposal you reviewed.
5. **Deploy:** `deploy --confirm` assigns the papers. It requires status
   `Complete` and the same proposal you inspected.

Run one batch at a time. If preparation fails, use the saved paper IDs to check
what changed on the server before retrying. Do not reuse that record or label
for a new batch.

To check that preparation will act on exactly the papers you expect, repeat
`prepare --expected-paper-id PAPER_ID` for each paper. The entire eligible queue
must match this list before any preparation changes are made. This option checks
the queue; it does not select a subset. Python callers can pass
`expected_paper_ids` to `prepare()` for the same check.

See [assignment rules](assignment-pages.md) for scoring and eligibility.

## Assignment archiving

EICs use the [archive command](../../scripts/papers.py) to review
completed work and archive assignments using Journal's built-in method. This is
a manual operation, separate from batch matching and the annual reminder.

```bash
.venv/bin/python scripts/papers.py archive --base-url https://api2.dev.openreview.net --request-id REQUEST_ID --record build/archive.json preview
.venv/bin/python scripts/papers.py archive --base-url https://api2.dev.openreview.net --request-id REQUEST_ID --record build/archive.json apply --confirm
```

- **Eligible papers:** finally accepted, rejected, desk-rejected, withdrawn, and
  retracted papers that still have assignments or matching data to clean up.
  Unfinished papers, including those awaiting camera-ready completion, are
  excluded regardless of year.
- **Preview:** makes no server changes. It saves a private JSON record listing
  the papers, AE and reviewer assignments, and matching data to be removed.
  This includes affinity, conflict, recommendation, aggregate, resubmission,
  track, and reviewer-invitation records (called edges in OpenReview).
  Review both the output and the saved file. Preview never overwrites an existing file.
- **Apply:** requires an EIC account and `--confirm`. The API, request ID, venue,
  and previewed data must still match. The command processes only the reviewed
  papers and soft-deletes only the reviewed edge IDs. It verifies each archived
  assignment copy before removing the current assignment.
- **What stays unchanged:** papers, reviews, decisions, paper-group memberships,
  and their permissions. Archived assignment history remains available;
  archiving is not ordinary unassignment and does not send unassignment notices.
- **Interrupted runs:** have one person run the command, and avoid editorial
  changes while it is running. Changes or service failures can stop the command
  after some assignments have been archived; the operation is not atomic.
  The record changes from `preview` to `archiving`, then `complete` or `failed`.
  Only a `preview` record can be applied. If a run stops, inspect and resolve
  any partial changes before starting again. Do not replay the record or create
  a new preview to bypass the failure. If an assignment has already been copied
  but remains current, resolve that duplicate manually.

Run this periodically as described in the [annual EIC refresh](../roles/editors-in-chief.md#annual-assignment-refresh).
Archived assignments no longer count toward the assignment quota. Unfinished
assignments still count, so archiving does not guarantee capacity for twelve
new papers each year.

## Production Editors

Use your own PE or EIC account; no journal request ID is needed:

```bash
.venv/bin/python scripts/papers.py production --base-url https://api2.dev.openreview.net list
.venv/bin/python scripts/papers.py production --base-url https://api2.dev.openreview.net list --since 2026-10-01 --until 2026-11-01
.venv/bin/python scripts/papers.py production --base-url https://api2.dev.openreview.net download --paper-id PAPER_ID --output build/production
```

The date-filtered example lists papers finalized during October 2026. Either
bound may be omitted. The [publication workflow](actions/publication.md#production-script)
defines the acceptance timestamp and UTC boundary rules. The JSON list can be
saved and processed locally.

Download creates a new directory for the paper containing `paper.pdf`, an
optional `supplement.pdf` or `supplement.zip`, and `publication.json`. Re-export
to a new output directory after a correction. Publication tracking stays in the
existing website production process. See [Publication](actions/publication.md).
