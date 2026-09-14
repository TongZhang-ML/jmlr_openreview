# Editors-in-Chief

Use Journal's EIC console to oversee papers, recruit editors and reviewers, make
individual assignment changes, and review approval requests.

## Paper visibility

EICs can read papers across the journal without being assigned as an AE. The
`submission_visibility: assigned_action_editor` setting restricts AE access,
not EIC access. Recusals and explicit access exclusions still apply.

## Routine work

Some tasks use the console; others use scripts. Use this table to find the
instructions for each task:

| Task | Where and what to do |
| --- | --- |
| Screen unassigned papers | Use `papers.py screening` to download papers for local review. Use `papers.py deskreject` to preview and confirm reviewed rejections; see [screening](../workflow/operations.md#screening). |
| Recruit or manage editors and reviewers | Use the console's recruitment link and native role controls. See [role recruitment](../workflow/role-recruitment.md). |
| Set an AE's track | Use the native Track edge browser; see [AE tracks](../workflow/action-editor-eligibility.md). |
| Assign or replace one AE | Open **Modify Action Editor Assignments** in the console. See [individual assignments](../workflow/assignment-pages.md#individual-assignments). |
| Assign a batch | Ensure score setup is complete for ordinary matching; returning resubmissions use the [prior-AE path](../workflow/assignment-pages.md#returning-resubmissions). Use the [matching script](../workflow/operations.md#action-editor-matching): prepare, run, inspect the proposal, then explicitly deploy. Preparing or running does not assign papers. |
| Review approval requests | Check **Pending Tasks** and open the relevant paper. See [decisions](../workflow/actions/decision.md) and [retractions](../workflow/actions/retraction.md). |
| Annual assignment refresh | Review and archive completed assignments to release capacity; unfinished papers carry over. See [annual assignment refresh](#annual-assignment-refresh). |
| Hand accepted papers to production | PEs use the [production script](../workflow/operations.md#production-editors); publication remains in the website workflow. |

JMLR's automatic desk-rejection and decision approval settings remain enabled
by default. Disabling them restores the native approval tasks.

EICs contact Production Editors manually about post-acceptance revisions and
retractions.

## Annual assignment refresh

EICs are responsible for the annual assignment refresh; individual AEs do not
need to archive their own assignments. Archiving completed assignments frees
capacity under the [native load quota](../workflow/assignment-pages.md).

Use the [AE annual planning target](action-editors.md) when balancing work
across the board. It guides assignments; the system does not enforce an annual
paper count.

Each year:

1. Review assignments on papers that have reached a final outcome:
   final acceptance, rejection, desk rejection, withdrawal, or retraction. Papers still
   awaiting a decision or camera-ready completion carry over.
2. Archive completed assignments without deleting the papers, reviews, or
   decisions. Retain unfinished assignments, even if they began in a previous year.
3. Check each AE's remaining capacity before preparing the next batch.

Archiving frees capacity, rather than resetting a yearly counter. With the
default quota of twelve, an AE who still has two non-archived assignments has
room for ten more. The limit of four active papers without decisions and the
exception for returning resubmissions still apply; see
[assignment rules](../workflow/assignment-pages.md).

Use the [guarded archive command](../workflow/operations.md#assignment-archiving)
to preview the changes and explicitly confirm them. Annual archiving is not
automatic; there is no console button that runs the script.

### Annual email reminder

The reminder sends instructions to the current EIC group; it never archives
assignments. Its source configuration is
[Annual EIC Archive Reminder](../../site_config/invitations/venue/annual_eic_archive_reminder/invitation/invitation.json).

| Setting | Meaning |
| --- | --- |
| `content.enabled.value` | Only the boolean `true` permits sending. Shared source enables it for both environments; set `false` and apply to disable sending. |
| `dateprocesses[0].cron` | Annual schedule; initially `0 9 1 1 *` (January 1 at 09:00 in the server scheduler's timezone). Confirm the timezone before enabling. |
| `content.subject.value` | Rendered from the [subject template](../../site_config/email_templates/eic/annual_assignment_refresh_subject.txt); retain `{year}` to distinguish each year's reminder. |
| `content.message.value` | Rendered from the [email template](../../site_config/email_templates/eic/annual_assignment_refresh.txt). |

To change the server schedule, apply the updated invitation to the intended
environment and check the result. Test the scheduled run and email delivery
separately. The email links to this guide and its manual archive instructions.
OpenReview runs the schedule, so no separate cron host or saved operator token
is needed.

Each execution reads the current enable switch, uses the current EIC group,
and checks message history for that year's reminder subject before sending.
This avoids routine duplicate messages, but simultaneous runs can still send
duplicates.
If a send fails or its result is uncertain, inspect delivery records before
manually retrying. Reminder failure must not trigger an archive operation.
