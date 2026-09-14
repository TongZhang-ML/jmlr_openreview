// JMLR-only worklist for manual publication on jmlr.org. Journal does not
// provide this completion workflow. Accepted roots own the final files and one
// private edge records the explicit Ready/Published state.
(function () {
  var venue = 'JMLR';
  var apiUrl = '{{API_URL}}';
  var submissionInvitation = venue + '/-/Submission';
  var metadataInvitation = venue + '/-/Publication_Metadata';
  var stateInvitation = venue + '/-/Publication_State';
  var eicId = venue + '/Editors_In_Chief';
  var peId = venue + '/Production_Editors';
  var papersById = {};
  var metadataByHead = {};
  var stateByHead = {};
  var selectedSignature = '';

  var value = function (field, fallback) {
    if (field && typeof field === 'object') {
      return Object.prototype.hasOwnProperty.call(field, 'value') ? field.value : fallback;
    }
    return field == null ? fallback : field;
  };
  var escapeHtml = function (text) { return $('<div>').text(text == null ? '' : String(text)).html(); };
  var profileId = function () { return user && user.profile && user.profile.id || user && user.id || ''; };
  var inGroup = function (group) { return group && (group.members || []).indexOf(profileId()) >= 0; };
  var accepted = function (note) { return value(note.content && note.content.venueid, '') === venue; };
  var active = function (edge) { return edge && !edge.ddate; };
  var validMetadata = function (metadata) {
    var keys = metadata && typeof metadata === 'object' ? Object.keys(metadata).sort() : [];
    return keys.join(',') === 'accepted,id,public_urls,revised,submitted' &&
      ['accepted', 'id', 'revised', 'submitted'].every(function (key) { return typeof metadata[key] === 'string' && metadata[key]; }) &&
      /^\d{2}-\d{5}$/.test(metadata.id) &&
      metadata.public_urls && Object.keys(metadata.public_urls).join(',') === 'abstract' &&
      /^https:\/\/www\.jmlr\.org\/papers\/v\d+\/\d{2}-\d{5}\.html$/.test(metadata.public_urls.abstract);
  };
  var safeFilename = function (name) { return String(name || '').replace(/[^A-Za-z0-9._-]/g, '_'); };
  var failureMessage = function (error, fallback) {
    if (typeof error === 'string' && error) return error;
    if (error && error.message && error.message !== 'download_failed') return error.message;
    if (error && error.responseJSON && error.responseJSON.message) return error.responseJSON.message;
    if (error && error.responseText) {
      try {
        var parsed = JSON.parse(error.responseText);
        if (parsed && parsed.message) return parsed.message;
      } catch (ignored) {}
    }
    return fallback;
  };
  var getAllEdges = function (invitation, label, offset, edges) {
    var query = {invitation: invitation, domain: venue, stream: true, limit: 1000, offset: offset || 0};
    if (label) query.label = label;
    return Webfield2.api.get('/edges', query)
      .then(function (result) {
        var batch = result.edges || [];
        var all = (edges || []).concat(batch);
        return batch.length === 1000 ? getAllEdges(invitation, label, all.length, all) : {edges: all};
      });
  };
  var downloadBlob = function (blob, filename) {
    var objectUrl = URL.createObjectURL(blob);
    var anchor = globalThis.document.createElement('a');
    anchor.href = objectUrl;
    anchor.download = filename;
    globalThis.document.body.appendChild(anchor);
    anchor.click();
    globalThis.document.body.removeChild(anchor);
    globalThis.setTimeout(function () { URL.revokeObjectURL(objectUrl); }, 1000);
  };
  var fetchBlob = function (url) {
    return fetch(url, {credentials: 'include'}).then(function (response) {
      if (!response.ok) throw new Error('download_failed');
      return response.blob();
    });
  };

  Webfield2.ui.setup('#group-container', venue, {
    title: 'JMLR Production Editor Worklist',
    instructions: 'Download accepted files, publish on jmlr.org, then mark the work complete.',
    tabs: ['Ready', 'Published'],
    referrer: typeof args !== 'undefined' && args ? args.referrer : undefined,
    fullWidth: true
  });

  var row = function (paper, isPublished) {
    var number = paper.number;
    var supplement = value(paper.content && paper.content.supplementary_material, '');
    var metadata = metadataByHead[paper.id];
    var publicationId = metadata && metadata.id || ('JMLR-Paper' + number);
    return '<tr data-paper-id="' + escapeHtml(paper.id) + '">' +
      '<td><strong>#' + number + '</strong><br><span class="label label-' + (isPublished ? 'success' : 'info') + '">' + (isPublished ? 'Published' : 'Ready') + '</span></td>' +
      '<td><strong>' + escapeHtml(value(paper.content && paper.content.title, 'Untitled')) + '</strong><br>' +
      '<a href="/forum?id=' + encodeURIComponent(paper.id) + '">OpenReview paper</a><br>' +
      '<button class="btn btn-default btn-xs js-download" data-kind="pdf">Download final PDF</button> ' +
      (supplement ? '<button class="btn btn-default btn-xs js-download" data-kind="supplement">Download supplement</button> ' : '') +
      (metadata ? '<button class="btn btn-default btn-xs js-download" data-kind="metadata">Download publication.json</button>' : '') +
      (metadata ? '' : '<p class="small text-danger">Publication metadata is unavailable.</p>') +
      '<span class="hidden js-publication-id">' + escapeHtml(publicationId) + '</span></td>' +
      '<td>' + (isPublished ? '' : '<button class="btn btn-primary btn-xs js-save">Mark published</button>') + '<div class="js-result small" style="margin-top:4px"></div></td></tr>';
  };
  var table = function (rows, emptyText) {
    if (!rows.length) return '<div class="container"><p class="text-muted">' + escapeHtml(emptyText) + '</p></div>';
    return '<div class="container-fluid"><div class="table-responsive"><table class="table table-striped console-table"><thead><tr><th style="width:12%">Paper</th><th>Accepted record and files</th><th style="width:20%">Completion</th></tr></thead><tbody>' + rows.join('') + '</tbody></table></div></div>';
  };
  var render = function () {
    var papers = Object.keys(papersById).map(function (id) { return papersById[id]; }).sort(function (a, b) { return b.number - a.number; });
    var ready = papers.filter(function (paper) { return accepted(paper) && stateByHead[paper.id].label === 'Ready'; });
    var published = papers.filter(function (paper) { return accepted(paper) && stateByHead[paper.id].label === 'Published'; });
    $('#ready').html('<div class="container"><p><strong id="pe-ready-count">' + ready.length + '</strong> publication item' + (ready.length === 1 ? '' : 's') + ' ready.</p></div>' + table(ready.map(function (paper) { return row(paper, false); }), 'No publication work is ready.'));
    $('#published').html(table(published.map(function (paper) { return row(paper, true); }), 'No papers have been marked published.'));
    $('.js-download').on('click', function () { download($(this)); });
    $('.js-save').on('click', function () { save($(this)); });
  };
  var download = function (button) {
    var tr = button.closest('tr');
    var result = tr.find('.js-result');
    var paper = papersById[tr.attr('data-paper-id')];
    var metadata = metadataByHead[paper.id];
    var kind = button.attr('data-kind');
    var title = safeFilename(metadata && metadata.id || ('JMLR-Paper' + paper.number));
    var task;
    if (kind === 'metadata') {
      if (!metadata) task = Promise.reject(new Error('Publication metadata is unavailable.'));
      else task = Promise.resolve(new Blob([JSON.stringify(metadata, null, 2) + '\n'], {type: 'application/json'}))
        .then(function (blob) { downloadBlob(blob, 'publication.json'); });
    } else if (kind === 'supplement') {
      task = fetchBlob(apiUrl + '/attachment?id=' + encodeURIComponent(paper.id) + '&name=supplementary_material')
        .then(function (blob) { downloadBlob(blob, title + '-supplement'); });
    } else if (!value(paper.content && paper.content.pdf, '')) {
      task = Promise.reject(new Error('The final PDF is not available on the accepted record.'));
    } else {
      task = fetchBlob(apiUrl + '/pdf?id=' + encodeURIComponent(paper.id))
        .then(function (blob) { downloadBlob(blob, title + '.pdf'); });
    }
    button.prop('disabled', true);
    result.removeClass('text-danger text-success').text('Downloading…');
    task.then(function () {
      button.prop('disabled', false);
      result.addClass('text-success').text('Download ready.');
    }).catch(function (error) {
      button.prop('disabled', false);
      result.addClass('text-danger').text(failureMessage(error, 'The accepted file could not be downloaded. Try again.'));
    });
  };
  var save = function (button) {
    var tr = button.closest('tr');
    var paperId = tr.attr('data-paper-id');
    var result = tr.find('.js-result');
    button.prop('disabled', true);
    result.removeClass('text-danger text-success').text('Saving…');
    var state = stateByHead[paperId];
    if (!state || state.label !== 'Ready') {
      result.addClass('text-danger').text('This paper is not in the Ready publication state.');
      return;
    }
    Webfield2.api.get('/edges', {invitation: stateInvitation, head: paperId, tail: venue, label: 'Ready'})
      .then(function (response) {
        var existing = (response.edges || []).filter(active);
        if (existing.length !== 1 || existing[0].id !== state.id) throw new Error('Publication state is ambiguous. Contact an Editor-in-Chief.');
        return Webfield2.api.post('/edges', {
          id: state.id, invitation: stateInvitation, head: paperId, tail: venue,
          label: 'Published', signatures: [selectedSignature],
          readers: [eicId, peId], writers: [eicId, peId]
        });
      })
      .then(function (publishedState) {
        if (!publishedState || publishedState.id !== state.id || publishedState.head !== paperId ||
            publishedState.tail !== venue || publishedState.label !== 'Published') {
          throw new Error('Publication state update returned an invalid result. Contact an Editor-in-Chief.');
        }
        stateByHead[paperId] = publishedState;
        render();
      })
      .fail(function (error) {
        button.prop('disabled', false);
        result.addClass('text-danger').text(failureMessage(error, 'Could not mark this paper published.'));
      });
  };

  if (!user || user.isGuest) {
    Webfield2.ui.errorMessage('You must be logged in to access this page.');
    Webfield2.ui.done();
    return;
  }
  $.when(
    Webfield2.api.getAllSubmissions(submissionInvitation, {domain: venue}),
    getAllEdges(metadataInvitation), getAllEdges(stateInvitation, 'Ready'),
    getAllEdges(stateInvitation, 'Published'),
    Webfield2.api.getGroup(peId), Webfield2.api.getGroup(eicId)
  ).then(function (submissions, metadataResult, readyResult, publishedResult, peGroup, eicGroup) {
    if (!inGroup(peGroup) && !inGroup(eicGroup)) {
      Webfield2.ui.errorMessage('You must be a Production Editor or Editor-in-Chief to access this worklist.');
      Webfield2.ui.done();
      return;
    }
    selectedSignature = inGroup(peGroup) ? peId : eicId;
    (submissions || []).forEach(function (paper) { papersById[paper.id] = paper; });
    (metadataResult.edges || []).forEach(function (edge) {
      if (metadataByHead[edge.head]) throw new Error('Duplicate publication metadata payloads exist.');
      try {
        metadataByHead[edge.head] = JSON.parse(edge.label);
        if (!validMetadata(metadataByHead[edge.head])) throw new Error('invalid');
      }
      catch (error) { throw new Error('Invalid publication metadata payload.'); }
    });
    (readyResult.edges || []).concat(publishedResult.edges || []).filter(active).forEach(function (edge) {
      if ((edge.label !== 'Ready' && edge.label !== 'Published') || stateByHead[edge.head]) {
        throw new Error('Publication state is duplicate or invalid.');
      }
      stateByHead[edge.head] = edge;
    });
    if ((submissions || []).some(function (paper) { return accepted(paper) && !stateByHead[paper.id]; })) {
      Webfield2.ui.errorMessage('An accepted paper has missing publication state. Contact an Editor-in-Chief.');
      Webfield2.ui.done();
      return;
    }
    render();
    Webfield2.ui.done();
  }).fail(function () {
    Webfield2.ui.errorMessage('The publication worklist could not be loaded. Please reload the page.');
    Webfield2.ui.done();
  });
}());
