"""Seeded functional experiments; ground truth never enters prioritization."""
import argparse
import asyncio
import csv
import json
import math
import random
from dataclasses import dataclass, replace
from pathlib import Path
from .evaluation import Case, cases, exhaustive_reference, measure, summarize
from .prioritizer import prioritize
from .routes import run_route
from .search import NodeRequest, Query, Record, Response
from .service import app_route


@dataclass(frozen=True)
class Scenario(Case):
    metadata: tuple[dict, ...] = ()
    delays: dict | None = None

    async def consult(self, node, request):
        await asyncio.sleep((self.delays or {}).get(node, 0.001))
        return self.replies.get(node, Response('sem_resultado'))


def scenarios(act, seed):
    rng = random.Random(seed)
    base = cases(act)
    nodes = base[0].nodes
    metadata = [dict(id=n, acts=[act], region=f'R{i % 6 + 1}',
                     year_start=1900 + (i % 3) * 30, year_end=2026)
                for i, n in enumerate(nodes)]
    rng.shuffle(metadata)
    for n in metadata:
        n['region'] = f'R{rng.randrange(1, 7)}'
    result = [Scenario(c.query, c.scenario, c.nodes, c.replies, c.relevant_ids,
                       tuple(n for n in metadata if n['id'] in c.nodes)) for c in base]
    target = Record(f'REC-{act}', act, 'T-alvo')
    found = Response('encontrado', (target,))
    additions = [
        ('alvo_duplicado', {nodes[1]: found, nodes[7]: found}, {}, 'R2', 2008),
        ('metadados_incorretos', {nodes[10]: found}, {}, 'R6', 1801),
        ('sem_pistas', {nodes[rng.randrange(3, 12)]: found}, {}, None, None),
        ('timeout_por_no', {nodes[0]: found}, {nodes[0]: .04}, 'R2', 2008),
        ('prazo_global', {nodes[11]: found}, {n: .04 for n in nodes}, 'R2', 2008),
        ('distribuicao_concentrada', {n: found for n in nodes[7:10]}, {}, 'R2', 2008),
    ]
    for name, replies, delays, region, year in additions:
        query = Query(f'Q-{act}-{name}', act, 'T-alvo', app_route(act).purpose, region, year)
        result.append(Scenario(query, name, nodes, replies, frozenset({target.id}), tuple(metadata), delays))
    return result


def expected(case, ordered, policy):
    """Fixture oracle from declared responses, separate from search implementation."""
    if not ordered:
        return 'inconclusivo', 'sem_nos_elegiveis'
    if case.scenario == 'prazo_global':
        return 'inconclusivo', 'prazo_global_esgotado'
    budget = math.ceil(policy.fraction * len(ordered))
    selected = ordered[:budget]
    candidates = False
    failed = False
    for node in selected:
        response = case.replies.get(node, Response('sem_resultado'))
        timeout = (case.delays or {}).get(node, .001) * 1000 >= policy.node_timeout_ms
        failed |= timeout or response.state in {'indisponivel', 'erro', 'parcial'}
        if timeout or response.state in {'indisponivel', 'erro'}:
            continue
        if any(r.act == case.query.act and r.token == case.query.token for r in response.records):
            return 'encontrado', 'correspondencia_suficiente'
        candidates |= bool(response.records)
    if len(selected) < len(ordered):
        return 'inconclusivo', 'orcamento_esgotado'
    if failed:
        return 'inconclusivo', 'nos_esgotados_com_falhas'
    if case.query.token is None:
        return 'inconclusivo', 'sem_chave_inequivoca'
    if candidates:
        return 'inconclusivo', 'candidatos_nao_confirmados'
    return 'nao_encontrado_no_escopo', 'nos_esgotados_sem_correspondencia'


async def evaluate():
    rows, references, definitions = [], [], []
    for seed in (42, 73, 101):
        for act in ('nascimento', 'casamento', 'obito'):
            for case in scenarios(act, seed):
                case_id = f'{seed}-{case.query.id}'
                definitions.append(dict(case_id=case_id, seed=seed, act=act, scenario=case.scenario,
                                        eligible=list(case.nodes), metadata=case.metadata,
                                        relevant_ids=sorted(case.relevant_ids)))
                for fraction in (.25, .5, .75, 1.):
                    route = app_route(act)
                    version = f'{route.version}-experimento-K{int(fraction * 100)}'
                    policy = replace(route.policy, fraction=fraction, version=version,
                                     node_timeout_ms=20,
                                     deadline_ms=10 if case.scenario == 'prazo_global' else 2000)
                    route = replace(route, policy=policy, version=version)
                    ref, count, latency = await exhaustive_reference(case, policy)
                    fields = len(NodeRequest(case.query.id, act, case.query.token, case.query.purpose).payload()) * count
                    references.append(dict(case_id=case_id, budget_fraction=fraction,
                                           contacted_nodes=count, elapsed_ms=latency,
                                           transmitted_fields=fields, reachable_ids=sorted(ref)))
                    for strategy in ('fixa', 'regras'):
                        ordered = list(case.nodes) if strategy == 'fixa' else prioritize(case.query, case.metadata)
                        result = await run_route(case.query, list(case.nodes), ordered, case.consult, route=route)
                        wanted_state, wanted_reason = expected(case, ordered, policy)
                        row = measure(case, result, ref)
                        row.update(case_id=case_id, seed=seed, strategy=strategy, budget_fraction=fraction,
                                   expected_state=wanted_state, expected_reason=wanted_reason,
                                   expectation_passed=(result.state, result.reason) == (wanted_state, wanted_reason),
                                   reference_contacted_nodes=count, reference_elapsed_ms=latency,
                                   reference_transmitted_fields=fields,
                                   avoided_fields_fraction=1-row['transmitted_fields']/fields if fields else None)
                        rows.append(row)
    return dict(manifest=dict(version='experimentos-v2', synthetic=True, seeds=[42,73,101],
        independent_scenario_families=16, case_configurations=len(definitions),
        progressive_executions=len(rows), reference_executions=len(references),
        note='Atos, sementes e orçamentos não são novas famílias de cenários.',
        reference_limits='Todos os elegíveis; mesma concorrência e timeout por nó; sem prazo global ou teto parcial.',
        latency_scope='Simulação no processo; não mede rede HTTP ou banco.',
        priorizer='regras-v1; nenhum modelo de IA',
        timing='1 ms nominal por nó; 40 ms nos atrasados; timeout 20 ms; prazo 10 ms no cenário de prazo, 2000 ms nos demais'),
        cases=definitions, references=references, rows=rows,
        by_strategy_budget={f'{s}-{f}': summarize([r for r in rows if r['strategy']==s and r['budget_fraction']==f])
                            for s in ('fixa','regras') for f in (.25,.5,.75,1.)},
        by_scenario={name:summarize([r for r in rows if r['scenario']==name]) for name in sorted({r['scenario'] for r in rows})})


def save(report, output):
    output.mkdir(parents=True, exist_ok=True)
    (output/'experimentos.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    with (output/'experimentos.csv').open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=report['rows'][0].keys())
        writer.writeheader()
        writer.writerows(report['rows'])
    lines = ['# Resultados preliminares', '',
        'Simulação funcional: 16 famílias de cenários, 144 configurações (3 atos × 3 sementes × 16), 1.152 execuções progressivas e 576 referências. Repetições de orçamento não são novos casos.', '',
        '| Estratégia/orçamento | Localização relativa | Confirmações incorretas | Nós médios | Latência p95 (ms) | Taxa de expansão | Campos enviados |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for key, s in report['by_strategy_budget'].items():
        lines.append(f"| {key} | {s['localization_rate']:.1%} | {s['incorrect_confirmations']} | {s['mean_contacted_nodes']:.2f} | {s['latency_p95_ms']:.2f} | {s['expansion_rate']:.1%} | {s['transmitted_fields']} |")
    refs = [r for r in report['references'] if r['budget_fraction'] == 1.0]
    latencies = sorted(r['elapsed_ms'] for r in refs)
    lines.append(f"| Exaustiva, sem teto/prazo global | 100% por definição | Não confirma | {sum(r['contacted_nodes'] for r in refs)/len(refs):.2f} | {latencies[math.ceil(.95*len(refs))-1]:.2f} | Não se aplica | {sum(r['transmitted_fields'] for r in refs)} |")
    failures = sum(not r['expectation_passed'] for r in report['rows'])
    lines += ['', f'Divergências das expectativas declaradas: {failures}.', '',
        'A referência consulta todos os elegíveis com a mesma concorrência e timeout por nó, sem orçamento parcial nem prazo global. Não é uma comparação sob limites idênticos. Casos sem alvo alcançável são excluídos do denominador de localização.', '',
        'Cada linha da tabela agrega 144 execuções. A linha exaustiva usa uma execução por configuração, retiradas da rodada de orçamento 100% para evitar quadruplicar os totais. A referência mede alcançabilidade com a verdade externa; não aplica uma regra de confirmação e, portanto, não recebe uma taxa artificial de confirmações incorretas igual a zero.', '',
        'A resposta falsa com token coincidente demonstra uma confirmação incorreta: igualdade do token não prova autenticidade. A verdade externa detecta esse erro, mas não é fornecida à busca. Indisponibilidade e timeout tornam alvos inalcançáveis mesmo na referência. Orçamentos menores e metadados incorretos podem impedir localização.', '',
        'As regras não foram treinadas para estas fixtures e não garantem melhoria: os metadados são gerados independentemente dos alvos. As sementes variam metadados e posições em parte dos casos; os resultados não constituem amostra independente de uma população real. Tempos incluem agendamento Python e atrasos artificiais, sem rede ou banco. Sem intervalos de confiança ou conclusão de superioridade.', '',
        'Por execução, o CSV contém estado e motivo esperados/obtidos, nós, tempo, expansões, campos, bytes lógicos e referência. O JSON inclui os cadastros por caso e agregados por cenário.']
    (output/'resultados_preliminares.md').write_text('\n'.join(lines)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=Path('output'))
    args = parser.parse_args()
    report = asyncio.run(evaluate())
    save(report, args.output)
    failures = sum(not r['expectation_passed'] for r in report['rows'])
    print(f"{len(report['rows'])} execuções; {failures} divergências; saída: {args.output}")
    if failures:
        raise SystemExit(1)
