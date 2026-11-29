const $ = id => document.getElementById(id);
const labels = {encontrado:'Encontrado', inconclusivo:'Inconclusivo', nao_encontrado_no_escopo:'Não encontrado no escopo'};
const explanations = {encontrado:'Correspondência registrada nesta execução histórica.', inconclusivo:'Não há evidência suficiente para concluir a busca. Consulte o motivo abaixo.', nao_encontrado_no_escopo:'Todos os nós elegíveis responderam sem falhas e sem correspondências ou candidatos pendentes.'};
const reasonMessages = {
  candidatos_preservados: 'Candidatos preservados com suas fontes.',
  sem_candidatos: 'Nenhum candidato disponível para resumir.',
  expansao_executada: 'A busca foi ampliada com justificativa registrada.',
  expansao_nao_executada: 'Não foi necessário ou possível abrir outra rodada.',
  correspondencia_suficiente: 'Foi localizado um registro correspondente.',
  sem_chave_inequivoca: 'Os dados informados não permitem confirmar o registro. A identidade permanece não confirmada.',
  orcamento_esgotado: 'O limite de contatos foi atingido antes de consultar todos os nós elegíveis. Aumente o orçamento para ampliar a busca.',
  prazo_global_esgotado: 'O prazo total da busca terminou. Mesmo com orçamento de 100%, nós lentos podem impedir a conclusão. Verifique os contatos e tempos na auditoria.',
  nos_esgotados_com_falhas: 'Todos os nós foram contatados, mas houve erro, timeout, indisponibilidade ou resposta parcial. Isso impede concluir ausência. Consulte os estados de cada contato na auditoria.',
  candidatos_nao_confirmados: 'Os candidatos recuperados precisam de evidências adicionais para confirmar a identidade.',
  nos_esgotados_sem_correspondencia: 'Todos os nós elegíveis responderam sem falhas e nenhum registro correspondente foi retornado.',
  sem_candidatos_com_pistas: 'Nenhum candidato correspondeu às pistas nos nós consultados. Isso não comprova ausência da pessoa.',
  sem_nos_elegiveis: 'Não há nós habilitados para executar a busca. Verifique o cadastro dos nós.',
  execucao_interrompida: 'A execução foi interrompida antes de salvar o resultado final. Execute uma nova consulta; as métricas desta execução estão incompletas.',
  erro_de_execucao: 'Uma falha interna impediu concluir a execução. Verifique a aplicação e execute uma nova consulta.'
};
async function request(url, options) {
  options = options || {};
  options.headers = {...options.headers, 'X-Requested-With':'BuscaFederada'};
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.message || 'Não foi possível realizar a operação.');
  return data;
}
function render(data) {
  const r = data.result;
  if (!r) { $('feedback').textContent = 'Execução ainda em andamento.'; return; }
  $('result').hidden = false;
  const candidateCount = (r.candidates || []).length;
  const hasUnconfirmedCandidates = r.state === 'inconclusivo' && candidateCount > 0 && !(r.confirmed || []).length;
  $('state').textContent = hasUnconfirmedCandidates ? 'Candidatos encontrados' : labels[r.state] || r.state;
  $('state').className = hasUnconfirmedCandidates ? 'candidatos_encontrados' : r.state;
  $('explanation').textContent = hasUnconfirmedCandidates
    ? `A busca recuperou ${candidateCount} ${candidateCount === 1 ? 'candidato' : 'candidatos'} para revisão. A identidade da pessoa permanece não confirmada.`
    : explanations[r.state] || '';
  $('execution-status').textContent = `Situação da execução: ${labels[r.state] || r.state}.`;
  $('query-id').textContent = `Execução: ${data.id}`;
  $('reason').textContent = reasonMessages[r.reason] || r.reason.replaceAll('_', ' ');
  $('metrics').replaceChildren();
  const m = r.metrics;
  const values = m ? [[`${m.contacted_nodes} / ${data.snapshot.eligible.length}`, 'Nós consultados / elegíveis'], [`${m.elapsed_ms.toFixed(1)} ms`, 'Tempo do orquestrador'], [m.expansions, 'Expansões'], [m.transmitted_fields, 'Campos transmitidos']] : [['Indisponíveis', 'Execução interrompida; métricas incompletas']];
  if (m?.inference_ms !== undefined) values.push([`${m.inference_ms.toFixed(1)} ms`, 'Priorização'], [data.snapshot.routing?.provider || 'rules', 'Priorizador']);
  if (m) values.push([data.snapshot.eligible.length - (r.contacted || []).length, 'Nós sem contato nesta execução'], [`${(m.request_bytes ?? 0) + (m.response_bytes ?? 0)} B`, 'Volume lógico de busca']);
  for (const [value, label] of values) {
    const div = document.createElement('div'); div.className = 'metric';
    const strong = document.createElement('strong'); strong.textContent = value;
    const span = document.createElement('span'); span.textContent = label;
    div.append(strong, span); $('metrics').append(div);
  }
  const states = {concluida:'Concluída', pendente:'Pendente', divergente:'Divergente', inconclusiva:'Inconclusiva', nao_executada:'Não executada', sem_resultado:'Sem resultado'};
  const stepLabels = {localizar_registro:'Localizar registro', resumir_candidatos:'Resumir candidatos', expandir_busca:'Expandir busca'};
  $('route-status').textContent = `${r.route_version || data.snapshot.route_version} · ${r.route_complete ? 'Etapas obrigatórias concluídas' : 'Há etapas obrigatórias sem conclusão'}. Verificações de dados sintéticos; não certificam fatos civis.`;
  const addItem = (id, text) => { const li = document.createElement('li'); li.textContent = text; $(id).append(li); };
  $('checklist').replaceChildren(); $('pending').replaceChildren();
  for (const check of r.checklist || []) {
    const title = check.label || stepLabels[check.step] || check.step;
    addItem('checklist', `${title} · ${check.kind} · ${states[check.state] || check.state} — ${reasonMessages[check.reason] || check.reason.replaceAll('_', ' ')}${check.sources?.length ? ' Fontes: ' + check.sources.join(', ') : ''}`);
    if (['pendente', 'divergente', 'inconclusiva'].includes(check.state) || (check.kind === 'obrigatoria' && check.state !== 'concluida')) addItem('pending', title + ': ' + (reasonMessages[check.reason] || check.reason.replaceAll('_', ' ')));
  }
  if (!(r.checklist || []).length) addItem('checklist', 'Esta execução histórica não contém checklist.');
  if (!$('pending').children.length) addItem('pending', 'Nenhuma pendência registrada nas verificações executadas.');
  $('expansions').replaceChildren();
  const evidence = {falha_ou_resposta_parcial:'falha ou resposta parcial', resposta_vazia:'respostas sem resultado', candidatos_nao_confirmados:'candidatos não confirmados', sem_chave_inequivoca:'ausência de chave inequívoca'};
  for (const event of r.events || []) if (event.type === 'expansion') addItem('expansions', `Rodada ${event.round}: ${(event.evidence_reasons || []).map(x => evidence[x] || x).join('; ') || 'evidência insuficiente'}. Próximos nós: ${(event.next_nodes || []).join(', ')}. Restam ${event.remaining_budget} contatos no orçamento.`);
  if (!$('expansions').children.length) addItem('expansions', 'Não houve expansão nesta execução.');
  $('priorities').replaceChildren();
  for (const item of data.snapshot.priority_explanations || []) addItem('priorities', item.node + ': ' + item.reasons.join('; '));
  if (!$('priorities').children.length) addItem('priorities', 'Explicações de prioridade indisponíveis neste histórico.');
  $('records').replaceChildren();
  for (const group of ['confirmed', 'candidates']) for (const record of r[group]) {
    const li = document.createElement('li');
    const sources = (r[group === 'confirmed' ? 'confirmed_sources' : 'candidate_sources'] || {})[record.id] || [];
    li.textContent = `${record.id} · ${record.act} · ${group === 'confirmed' ? 'Correspondência histórica' : 'Candidato não confirmado'} · ${sources.join(', ')}`;
    $('records').append(li);
  }
  if (!$('records').children.length) { const li = document.createElement('li'); li.textContent = 'Nenhum registro retornado.'; $('records').append(li); }
  $('audit').textContent = JSON.stringify({estado:r.state, motivo:r.reason, consultados:r.contacted, limites:data.snapshot.policy, eventos:r.events}, null, 2);
  $('feedback').textContent = 'Execução recuperável pelo identificador.';
}
async function run(action) {
  document.querySelectorAll('button').forEach(b => b.disabled = true);
  $('result').hidden = true; $('feedback').className = ''; $('feedback').textContent = 'Processando…';
  try { render(await action()); } catch (error) { $('feedback').textContent = error.message; $('feedback').className = 'error'; }
  finally { document.querySelectorAll('button').forEach(b => b.disabled = false); }
}
$('query').addEventListener('submit', event => {
  event.preventDefault();
  if (!event.target.reportValidity()) return;
  const f = new FormData(event.target);
  const clues = {region:f.get('region') || null, year:f.get('year') ? Number(f.get('year')) : null};
  const body = {scope_place_id:f.get('scope_place_id') || null, act:f.get('act'), budget_fraction:Number(f.get('budget_fraction'))};
  body.person = {name:$('person-name').value, ...clues};
  run(() => request('/consultas', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)}));
});
$('retrieve').addEventListener('submit', event => { event.preventDefault(); run(() => request(`/consultas/${encodeURIComponent(new FormData(event.target).get('id').trim())}`)); });
request('/nos').then(nodes => $('nodes').textContent = `${nodes.length} nós cadastrados · ${nodes.filter(n => n.enabled).length} habilitados (não é uma verificação de disponibilidade) · ${[...new Set(nodes.map(n => n.region))].join(', ')}`).catch(e => $('nodes').textContent = e.message);

request('/person_demonstracoes.json').then(cases => {
  cases.forEach((item, index) => {
    const option = document.createElement('option');
    option.value = String(index); option.textContent = item.label;
    $('demo').append(option);
  });
  $('demo').addEventListener('change', () => {
    if ($('demo').value === '') return;
    const item = cases[Number($('demo').value)];
    const form = $('query');
    $('act').value = item.act;
    $('person-name').value = item.person?.name || '';
    form.elements.region.value = item.person?.region || '';
    form.elements.year.value = item.person?.year || '';
    form.elements.budget_fraction.value = String(item.budget_fraction);
      $('demo-help').textContent = 'Exemplo preenchido. Clique em Executar busca.';
    $('result').hidden = true;
    $('feedback').textContent = 'Exemplo preenchido. Execute a busca para obter um novo resultado.';
  });
}).catch(() => $('demo-help').textContent = 'Não foi possível carregar os exemplos. Você pode preencher os campos manualmente.');
