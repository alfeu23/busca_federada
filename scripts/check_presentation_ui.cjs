const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'ref05/static/index.html'), 'utf8');
const source = fs.readFileSync(path.join(root, 'ref05/static/app.js'), 'utf8');
function element() {
  return {textContent:'', children:[], append(...items) { this.children.push(...items); }, replaceChildren() { this.children = []; }};
}
const elements = Object.fromEntries([...html.matchAll(/\bid="([^"]+)"/g)].map(m => [m[1], element()]));
const context = vm.createContext({document:{getElementById(id) { assert.ok(elements[id], `ID ausente: ${id}`); return elements[id]; }, createElement:element}});
vm.runInContext(source.slice(0, source.indexOf('function updateTokenHelp')) + source.slice(source.indexOf('function render(data)'), source.indexOf('async function run(action)')), context);
const scenarios = JSON.parse(fs.readFileSync(path.join(root, 'output/apresentacao_ref05.json')));
for (const scenario of scenarios) {
  const result = scenario.result;
  result.metrics = {contacted_nodes:result.contacted.length, elapsed_ms:result.elapsed_ms,
    expansions:scenario.summary.expansions, transmitted_fields:0,
    request_bytes:result.request_bytes, response_bytes:result.response_bytes};
  const envelope = {id:'test', result, snapshot:{route_version:result.route_version, eligible:Array(12).fill('A'), policy:{}, priority_explanations:[{node:'A',reasons:['Ato coberto']}]}};
  context.envelope = envelope;
  vm.runInContext('render(envelope)', context);
  if (result.state === 'inconclusivo' && result.candidates.length) {
    assert.equal(elements.state.textContent, 'Candidatos encontrados');
    assert.match(elements.explanation.textContent, /identidade da pessoa permanece não confirmada/);
    assert.equal(elements['execution-status'].textContent, 'Situação da execução: Inconclusivo.');
  } else if (result.state === 'inconclusivo') {
    assert.equal(elements.state.textContent, 'Inconclusivo');
  }
  assert.equal(elements.checklist.children.length, result.checklist.length);
  assert.ok(elements.pending.children.length);
  assert.ok(elements.expansions.children.length);
  assert.equal(elements.priorities.children.length, 1);
  if (scenario.scenario === 'obito_com_pendencia') assert.match(elements['route-status'].textContent, /sem conclusão/);
  context.envelope = {id:'old',snapshot:{eligible:[],policy:{}},result:{state:'inconclusivo',reason:'execucao_interrompida',confirmed:[],candidates:[],events:[],metrics:null}};
  vm.runInContext('render(envelope)', context);
  assert.match(elements.checklist.children[0].textContent, /histórica/);
  assert.equal(elements.state.textContent, 'Inconclusivo');
}
for (const reason of ['orcamento_esgotado', 'prazo_global_esgotado', 'nos_esgotados_com_falhas', 'candidatos_nao_confirmados']) {
  context.envelope = {id:'partial',snapshot:{eligible:[],policy:{}},result:{state:'inconclusivo',reason,
    confirmed:[],candidates:[{id:'R',act:'nascimento'}],events:[],metrics:null}};
  vm.runInContext('render(envelope)', context);
  assert.equal(elements.state.textContent, 'Candidatos encontrados');
  assert.equal(elements['execution-status'].textContent, 'Situação da execução: Inconclusivo.');
  assert.ok(elements.reason.textContent);
  assert.match(elements.audit.textContent, /"estado": "inconclusivo"/);
}
console.log(`Renderização estrutural: ${scenarios.length} cenários v2 e histórico sem checklist passaram.`);
