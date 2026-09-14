"""Prepare JMLR inputs, then delegate Action Editor matching setup to Journal."""

AE_TRACK_SCORE = 'JMLR/Action_Editors/-/Track_Score'
AE_FINISHED_CONFIGS = {'Deployed', 'Cancelled'}


def batch_value(note, key, default=None):
    return (note.content or {}).get(key, {}).get('value', default)


def batch_edges(client, invitation, **query):
    edges = client.get_all_edges(invitation=invitation, domain='JMLR', **query)
    return [edge for edge in edges if not edge.ddate]


def batch_edit(client, journal, note):
    return client.post_note_edit(invitation=journal.get_meta_invitation_id(),
                                 signatures=[journal.venue_id], note=note)


def batch_track_pairs(papers, members, records, regular_edges, managed_edges):
    """Return the complete binary Track Score matrix for one batch."""
    tracks = {record['id'] for record in validate_track_records(records)}
    if not members:
        raise ValueError('Action Editor membership is empty.')
    regular = {edge.tail for edge in regular_edges if not edge.ddate and edge.tail in members}
    managed = {
        (edge.tail, edge.label) for edge in managed_edges
        if not edge.ddate and edge.tail in members and edge.label in tracks
    }
    unknown = [edge.label for edge in managed_edges if not edge.ddate and edge.tail in members
               and edge.label not in tracks]
    if unknown:
        raise ValueError('AE preference refers to an unknown track: ' + str(unknown[0]))
    pairs = {}
    for paper in papers:
        track = batch_value(paper, 'track_id', 'Regular')
        if track != 'Regular' and track not in tracks:
            raise ValueError('Unknown paper track: ' + str(track))
        for member in sorted(members):
            pairs[(paper.id, member)] = int(
                member not in regular if track == 'Regular' else (member, track) in managed
            )
    return pairs


def batch_status(client, journal, request, status, **values):
    values['status'] = status
    batch_edit(client, journal, openreview.api.Note(id=request.id, content={
            key: {'value': value} for key, value in values.items()
    }))


def batch_track_reconcile(client, pairs):
    """Materialize explicit zero/one edges; Track Score is reusable derived state."""
    expected_readers = ['JMLR', 'JMLR/Editors_In_Chief']
    for head in sorted({head for head, _ in pairs}):
        existing = batch_edges(client, AE_TRACK_SCORE, head=head)
        by_tail = {edge.tail: edge for edge in existing}
        if len(by_tail) != len(existing):
            raise ValueError('Duplicate Track Score edges for ' + head)
        for tail in sorted(tail for paper, tail in pairs if paper == head):
            edge = by_tail.get(tail)
            weight = pairs[(head, tail)]
            if edge and edge.weight == weight and edge.readers == expected_readers:
                continue
            client.post_edge(openreview.api.Edge(
                id=edge.id if edge else None, invitation=AE_TRACK_SCORE,
                head=head, tail=tail, weight=weight, readers=expected_readers,
                nonreaders=[], writers=['JMLR'], signatures=['JMLR'],
            ))
        actual = batch_edges(client, AE_TRACK_SCORE, head=head)
        selected = {edge.tail: edge for edge in actual if (head, edge.tail) in pairs}
        if set(selected) != {tail for paper, tail in pairs if paper == head} or any(
            edge.weight != pairs[(head, tail)] or edge.readers != expected_readers
            for tail, edge in selected.items()
        ):
            raise ValueError('Track Score readback failed for ' + head)


def prepare_ae_batch(client, journal, request):
    """Prepare one batch and stop before native matcher execution or deployment."""
    request = client.get_note(request.id)
    if batch_value(request, 'status') != 'Pending':
        return
    label = batch_value(request, 'batch_label', '')
    title = 'matching-' + label
    selected, paper_state_started, native_started = set(), False, False
    try:
        configs = client.get_all_notes(
            invitation=journal.get_ae_assignment_configuration_id(), domain='JMLR'
        )
        if any(batch_value(note, 'title') == title for note in configs):
            raise ValueError('Batch label was already used: ' + label)
        unresolved = [
            note for note in configs
            if not note.ddate and batch_value(note, 'status') not in AE_FINISHED_CONFIGS
        ]
        if unresolved:
            details = ', '.join(
                str(batch_value(note, 'title', note.id)) + ' (' +
                str(batch_value(note, 'status', 'unknown')) + ')'
                for note in unresolved
            )
            raise ValueError(
                'Resolve the existing native AE configuration before preparing a new batch: ' +
                details + '. Inspect it and its preparation request. Run or rerun only when ' +
                'the request is Prepared and the native state permits it; otherwise stop for ' +
                'authorized maintainer review. Do not cancel and resubmit.'
            )

        submissions = client.get_all_notes(
            invitation=journal.get_author_submission_id(), domain='JMLR'
        )
        if any(not paper.ddate and batch_value(paper, 'venueid') == journal.assigning_AE_venue_id
               for paper in submissions):
            raise ValueError('Existing Assigning_AE papers must be resolved first.')
        assigned = {edge.head for edge in batch_edges(client, journal.get_ae_assignment_id())}
        papers = [paper for paper in submissions if not paper.ddate and
                  batch_value(paper, 'venueid') == journal.submitted_venue_id and
                  paper.id not in assigned and
                  not client.get_group(journal.get_action_editors_id(number=paper.number)).members]
        if not papers:
            raise ValueError('There are no active unassigned papers to prepare.')
        selected = {paper.id for paper in papers}
        members = list(client.get_group(journal.get_action_editors_id()).members or [])
        pairs = batch_track_pairs(
            papers, members, load_track_records(client),
            batch_edges(client, 'JMLR/Action_Editors/-/Regular_Ineligible'),
            batch_edges(client, 'JMLR/Action_Editors/-/Track_Eligible'),
        )
        batch_status(client, journal, request, 'Running', paper_ids=sorted(selected))
        batch_track_reconcile(client, pairs)
        for paper in papers:
            paper_state_started = True
            batch_edit(client, journal, openreview.api.Note(id=paper.id, content={
                    'venue': {'value': journal.short_name + ' Assigning AE'},
                    'venueid': {'value': journal.assigning_AE_venue_id},
            }))
            if batch_value(client.get_note(paper.id), 'venueid') != journal.assigning_AE_venue_id:
                raise ValueError('Paper state readback failed: ' + paper.id)

        native_started = True
        journal.setup_ae_matching(label)
        configs = [note for note in client.get_all_notes(
            invitation=journal.get_ae_assignment_configuration_id(), domain='JMLR'
        ) if not note.ddate and batch_value(note, 'title') == title]
        if len(configs) != 1:
            raise ValueError('Expected exactly one newly created native configuration.')
        config = configs[0]
        scores = dict(batch_value(config, 'scores_specification', {}))
        required = {
            journal.get_ae_affinity_score_id(): {'weight': 1, 'default': 0},
            journal.get_ae_recommendation_id(): {'weight': 0.1, 'default': 0},
            journal.get_ae_resubmission_score_id(): {'weight': 10, 'default': 0},
        }
        if set(scores) != set(required) or any(scores.get(key) != value
                                               for key, value in required.items()):
            raise ValueError('Native score specification differs from the supported Journal contract.')
        scores[AE_TRACK_SCORE] = {'weight': 1, 'default': 0}
        config_content = dict(config.content or {})
        config_content['scores_specification'] = {'value': scores}
        client.post_note_edit(invitation=journal.get_ae_assignment_configuration_id(),
            signatures=[journal.venue_id], note=openreview.api.Note(id=config.id,
            content=config_content))
        config = client.get_note(config.id)
        query = journal.get_author_submission_id() + '&content.venueid=' + journal.assigning_AE_venue_id
        actual = {note.id for note in client.get_all_notes(
            invitation=journal.get_author_submission_id(),
            content={'venueid': journal.assigning_AE_venue_id}, domain='JMLR'
        ) if not note.ddate}
        if actual != selected or batch_value(config, 'title') != title or \
                batch_value(config, 'paper_invitation') != query or \
                batch_value(config, 'scores_specification') != scores:
            raise ValueError('Native configuration or selected-paper readback failed.')
        batch_status(
            client, journal, request, 'Prepared', configuration_id=config.id,
            configuration_title=title, paper_count=len(selected),
            result='Prepared ' + title + '. Open [Action Editor matching]('
                   '/assignments?group=JMLR/Action_Editors), select this configuration, '
                   'Run Matcher, inspect the proposal, then separately Deploy.',
        )
    except Exception as error:
        blocked = native_started or paper_state_started
        message = str(error)
        if blocked:
            message += (' Preparation is blocked; do not Run Matcher or Deploy ' + title +
                        ' until an authorized operator inspects the request, affected papers, ' +
                        'and native page. Do not cancel, retry, or prepare another batch while ' +
                        'the outcome is uncertain.')
        batch_status(
            client, journal, request, 'Blocked' if blocked else 'Failed', result=message,
            affected_paper_ids=sorted(selected), configuration_title=title,
        )
        raise

# {{PYTHON_SCRIPT_FILE:invitations/venue/tracks/registry.py}}
