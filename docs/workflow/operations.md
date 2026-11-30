# Paper operations

Editors-in-Chief (EICs) use `scripts/papers.py` to screen papers and manage assignments. Production Editors (PEs) use it to download accepted papers for the JMLR website.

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

Sign in with your own OpenReview account. Set `--base-url` to the API you want
to use. The examples below use DEV. Each command’s `--help` explains the
sign-in options, including how to use a token from `~/.env`.

## Screening

Screening lists unassigned papers you can read in the **Submitted** or
**Assigning AE** stage. Recusals and other access restrictions apply. Screening
makes no changes on OpenReview. To filter by submission date, use `--since`
for the first day to include and `--until` for the first day to exclude.
Both dates start at midnight UTC.

```bash
.venv/bin/python scripts/papers.py screening --base-url https://api2.dev.openreview.net list
.venv/bin/python scripts/papers.py screening --base-url https://api2.dev.openreview.net download --output build/screening
```

The download creates a private directory with PDFs, paper metadata, and
`review.csv`. Keep these files private. Editing the CSV only changes your local copy.

**Every row you keep selects a paper for desk rejection.** Remove papers you
want to keep under consideration. Leave the reason blank to send the standard
desk-rejection email, or enter a comment for the paper’s Desk Rejection note.
The author receives the same standard email either way.

If a download stops early, inspect the files before using them. Choose a new
output directory for a fresh download.

## Batch desk rejection

Use this command when screening unassigned papers as an EIC. Journal processes
each paper through its usual Desk Rejection invitation, checks permissions,
and notifies the authors. Screening requires no affinity or track scores.
AE recommendations and post-review decisions follow their own workflows.

```bash
.venv/bin/python scripts/papers.py deskreject --base-url https://api2.dev.openreview.net --request-id REQUEST_ID --record build/deskreject.json preview --csv build/screening/review.csv --screening-record build/screening/screening.json
.venv/bin/python scripts/papers.py deskreject --base-url https://api2.dev.openreview.net --request-id REQUEST_ID --record build/deskreject.json apply --confirm
```

1. Run `preview` to check the selected rows against the downloaded
   `screening.json`. It saves the papers, reasons, and invitation details
   locally. If a paper has changed since the download, download and review it again.
2. Read the saved record before running `apply --confirm`. Use the same API and
   journal request. The papers, assignments, and invitations must still match
   the preview. Immediately before each rejection, the script checks that the
   paper is still unassigned and eligible.
3. Run one batch at a time and avoid editorial changes during the run. Each
   rejection sends an author notification. A failure can leave some rejections
   complete, and the batch cannot be rolled back as a whole.

The script marks the record in progress before the first write. Once a run
starts, its record cannot be used again, even if the run fails. If a request
or callback fails, check which rejections OpenReview recorded and resolve any
partial result before preparing a new batch.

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

1. Use `prepare` to preview the eligible papers and see which returning AEs
   have been reserved. This step only reads data.
2. Run `prepare --confirm`. The script saves the paper IDs before it changes
   anything on the server, then prepares the papers that need matching. It
   records returning AEs separately. Preparation creates neither author
   recommendations nor a custom track matrix. See [returning resubmissions](assignment-pages.md#returning-resubmissions).
3. Start matching with `run --confirm`. You can leave while the matcher runs.
   If every paper is returning to its previous AE, this step just updates the
   local record and requires no matcher or affinity scores.
4. Run `inspect` to see progress. Review all proposed assignments, including
   the returning AEs. The script records a fingerprint of the proposal so it
   can detect any change before deployment.
5. Once the status is `Complete`, use `deploy --confirm` to assign the papers.
   Deployment requires the exact proposal you inspected.

Run one batch at a time. If preparation fails, use the saved paper IDs to check
what changed on the server before retrying. Do not reuse that record or label
for a new batch.

If the matcher request fails, run `inspect` with the same record. OpenReview
can still mark the configuration as queued. The inspection shows the
configuration ID, current status, and any error recorded by the matcher.
Use that ID to investigate the existing run before starting another batch.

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

Archive assignments on papers that have reached final acceptance, rejection,
desk rejection, withdrawal, or retraction and still have assignments or
matching data. Papers awaiting a decision or camera-ready files carry over,
even from a previous year.

1. Run `preview` and read both the output and the private JSON file it creates.
   The file lists the papers, AE and reviewer assignments, and matching records
   (OpenReview edges) selected for removal. These include affinity, conflict,
   recommendation, aggregate, resubmission, track, and reviewer-invitation
   records. Preview leaves the server untouched and always uses a new file.
2. Run `apply --confirm` with an EIC account. The API, request ID, venue, and
   previewed data must still match. The script verifies the archived copy of
   each assignment before removing the current one. It soft-deletes only the
   edge IDs in the preview.

Archiving preserves the papers, reviews, decisions, group memberships,
permissions, and assignment history. Editors and reviewers receive no
unassignment notices. Archived assignments free up quota. Unfinished
assignments still count toward next year’s capacity. See the
[annual EIC refresh](../roles/editors-in-chief.md#annual-assignment-refresh).

Have one person run the archive and avoid editorial changes during the run.
The record moves from `preview` to `archiving`, then to `complete` or
`failed`. Only a `preview` record can be applied. If the run stops partway
through, check which assignments were archived. Resolve any partial changes,
including an archived copy whose original is still current, before starting
again. Replaying the record or creating a fresh preview cannot resolve a
partial archive.

## Production Editors

Sign in with your PE or EIC account. You can run both commands without a journal request ID.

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
