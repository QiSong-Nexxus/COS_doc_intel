let state = {questions: [], documents: [], answers: {}, selected: null};
let renderVersion = 0;

const $ = selector => document.querySelector(selector);
const esc = value => String(value ?? '').replace(/[&<>'"]/g, character => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;'
}[character]));
const slug = value => String(value || '').toLowerCase().replace(/[^a-z]+/g, '-').replace(/^-|-$/g, '');
const safeUrl = value => {
  try {
    const url = new URL(value);
    return ['http:', 'https:'].includes(url.protocol) ? url.href : '';
  } catch (_) {
    return '';
  }
};

async function load() {
  const response = await fetch('/api/data');
  if (!response.ok) throw new Error('Unable to load review data.');
  state = await response.json();
  $('#stats').textContent = `${state.documents.length} documents · ${state.questions.length} questions · ${Object.keys(state.answers).length} answered`;
  renderLists();
}

function sourceBadge(source) {
  return `<span class="badge source-${slug(source)}">${esc(source || 'vendor document')}</span>`;
}

function renderLists() {
  const term = $('#search').value.toLowerCase();
  const source = $('#sourceFilter').value;
  const questions = state.questions.filter(question => {
    const searchable = `${question.id} ${question.text} ${question.section} ${question.data_source}`.toLowerCase();
    return searchable.includes(term) && (!source || question.data_source === source);
  });
  $('#questions').innerHTML = questions.map(question => `
    <button class="item ${state.selected === question.id ? 'selected' : ''}" data-id="${esc(question.id)}">
      <div class="meta">${esc(question.id)} · ${esc(question.section)}</div>
      <div class="list-badges">${sourceBadge(question.data_source)}<span class="badge">${esc(question.answer_mode)}</span>${state.answers[question.id] ? '<span class="badge done">answered</span>' : ''}</div>
      <div class="title">${esc(question.text)}</div>
    </button>`).join('') || '<p class="empty-list">No matching questions.</p>';

  const documents = state.documents.filter(document => document.name.toLowerCase().includes(term));
  $('#documents').innerHTML = documents.map(document => `
    <div class="item document-item">
      <div class="title">${esc(document.name)}</div>
      <div class="meta">${document.chunks} chunks · ${document.pages.length ? `${document.pages.length} pages` : 'non-PDF source'} · ${document.sections.length} sections · ${document.image_count} image references</div>
    </div>`).join('') || '<p class="empty-list">No matching documents.</p>';
  document.querySelectorAll('#questions .item').forEach(item => {
    item.onclick = () => select(item.dataset.id);
  });
}

function select(id) {
  state.selected = id;
  renderLists();
  renderQuestion();
}

function questionMetadata(question) {
  const link = safeUrl(question.web_link);
  const webLink = link
    ? `<a href="${esc(link)}" target="_blank" rel="noopener noreferrer">${esc(question.web_link)}</a>`
    : `<span>${esc(question.web_link || 'N/A')}</span>`;
  return `<div class="metadata-grid">
    <div><span class="label">Section</span><span>${esc(question.section)}</span></div>
    <div><span class="label">Question type</span><span>${esc(question.question_type)}</span></div>
    <div><span class="label">Source modality</span><span>${esc(question.source_type)}</span></div>
    <div><span class="label">Answer mode</span><span>${esc(question.answer_mode)}</span></div>
    <div><span class="label">Data source</span>${sourceBadge(question.data_source)}</div>
    <div><span class="label">Web link</span>${webLink}</div>
  </div>`;
}

function renderQuestion() {
  const question = state.questions.find(item => item.id === state.selected);
  if (!question) return;
  const answer = state.answers[question.id];
  const version = ++renderVersion;
  $('#workspace').innerHTML = `<div class="panel"><div class="question-head">
    <div class="question-copy"><div class="question-id">Question ${esc(question.id)}</div><h2>${esc(question.text)}</h2>${questionMetadata(question)}</div>
    <div class="actions"><button id="answerBtn">${answer ? 'Answer again' : 'Answer question'}</button></div>
  </div></div><div id="result">${answer ? answerHtml(answer, version) : '<div class="panel notice">No saved answer yet. Click “Answer question” to retrieve evidence and call the configured model.</div>'}</div>`;
  $('#workspace').scrollTop = 0;
  $('#answerBtn').onclick = answerCurrent;
}

function documentCitation(citation, index, version) {
  const pages = citation.pages || [];
  const isPdf = String(citation.document || '').toLowerCase().includes('.pdf');
  const regionCount = (citation.coordinates || []).length;
  const image = pages.length && isPdf
    ? `<div class="source-preview"><div class="preview-label">Page ${pages[0]} · ${regionCount} highlighted region${regionCount === 1 ? '' : 's'}</div><img class="page-image" alt="Highlighted source page" src="/api/source-page?chunk_id=${encodeURIComponent(citation.chunk_id)}&page=${encodeURIComponent(pages[0])}&render=${version}"></div>`
    : '';
  return `<div class="citation">
    <div class="citation-title"><h3>Reference ${index + 1}</h3><span class="badge source-vendor-document">vendor document</span></div>
    <div class="source">${esc(citation.document || 'Document source')}${pages.length ? ` · page ${pages.join(', ')}` : ''}</div>
    ${citation.headings?.length ? `<div class="citation-path">${citation.headings.map(esc).join(' › ')}</div>` : ''}
    <div class="excerpt">${esc(citation.excerpt)}</div>${image}
  </div>`;
}

function webCitation(citation, index) {
  const url = safeUrl(citation.url);
  const source = url
    ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(citation.title || url)}</a>`
    : esc(citation.title || citation.url || 'Web source');
  return `<div class="citation">
    <div class="citation-title"><h3>Reference ${index + 1}</h3><span class="badge source-web-search">web search</span></div>
    <div class="source">${source}</div><div class="excerpt">${esc(citation.excerpt)}</div>
  </div>`;
}

function verificationHtml(verification) {
  if (!verification || !Object.keys(verification).length) return '';
  const supported = verification.supported;
  return `<div class="panel"><h3>Verification</h3>
    <div class="verification ${supported ? 'supported' : 'unsupported'}">${supported ? 'Source consistency check passed' : 'Source consistency issues found'}</div>
    ${(verification.issues || []).length ? `<ul>${verification.issues.map(issue => `<li>${esc(issue)}</li>`).join('')}</ul>` : ''}
  </div>`;
}

function answerHtml(answer, version) {
  const citations = (answer.citations || []).map((citation, index) =>
    citation.source_type === 'web' ? webCitation(citation, index) : documentCitation(citation, index, version)
  ).join('');
  return `<div class="panel"><h3>Answer</h3>
    <div class="answer">${esc(answer.answer) || '<em>No answer returned.</em>'}</div>
    <div class="answer-meta"><span class="badge status-${slug(answer.status)}">${esc(answer.status)}</span><span class="badge confidence-${slug(answer.confidence)}">${esc(answer.confidence)} confidence</span></div>
    ${(answer.caveats || []).map(caveat => `<p class="notice">${esc(caveat)}</p>`).join('')}
  </div>${verificationHtml(answer.verification)}
  <div class="panel"><h3>Source references</h3>${citations || '<p>No citations were returned.</p>'}</div>`;
}

async function answerCurrent() {
  const button = $('#answerBtn');
  button.disabled = true;
  button.textContent = 'Answering…';
  $('#result').innerHTML = '<div class="panel notice">Retrieving document and linked web evidence, then generating a grounded answer. This can take a minute.</div>';
  try {
    const response = await fetch('/api/answer', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({question_id: state.selected})
    });
    const answer = await response.json();
    if (!response.ok) throw new Error(answer.error || 'Request failed');
    state.answers[state.selected] = answer;
    state.questions.find(item => item.id === state.selected).has_answer = true;
    renderLists();
    renderQuestion();
  } catch (error) {
    $('#result').innerHTML = `<div class="panel notice error">${esc(error.message)}</div>`;
    button.disabled = false;
    button.textContent = 'Try again';
  }
}

document.querySelectorAll('.tab').forEach(tab => {
  tab.onclick = () => {
    document.querySelectorAll('.tab').forEach(item => item.classList.toggle('active', item === tab));
    const showingQuestions = tab.dataset.tab === 'questions';
    $('#questions').classList.toggle('hidden', !showingQuestions);
    $('#documents').classList.toggle('hidden', showingQuestions);
    $('#sourceFilter').classList.toggle('hidden', !showingQuestions);
    $('#search').placeholder = showingQuestions ? 'Filter questions…' : 'Filter documents…';
    renderLists();
  };
});
$('#search').oninput = renderLists;
$('#sourceFilter').onchange = renderLists;
load().catch(error => {
  $('#workspace').innerHTML = `<div class="panel notice error">${esc(error.message)}</div>`;
});
