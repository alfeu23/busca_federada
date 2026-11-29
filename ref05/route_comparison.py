"""Avaliação pareada de rotas congeladas sobre snapshot sintético somente leitura."""
import argparse
import asyncio
import csv
import hashlib
import json
import math
import os
import random
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from pathlib import Path
from statistics import mean
from sqlalchemy import select
from .db import database, Node, SyntheticRecord, Dataset, Execution
from .matching import compare, normalize
from .prioritizer import prioritize, VERSION
from .routes import CATALOG, load_route, run_route
from .search import Query, Person, Record, Response

ACTS = ('nascimento', 'casamento', 'obito')
SCENARIOS = ('dados_completos', 'nome_parcial', 'sem_pistas', 'regiao_incorreta',
             'ano_incorreto', 'homonimos', 'erro_digitacao')
BUDGETS = (.25, .5, .75, 1.)


@dataclass(frozen=True)
class Case:
    id: str
    scenario: str
    target: dict
    person: Person


def replay_cases(records, report):
    """Reexecuta as mesmas entradas para isolar expansão da base e alterações do núcleo."""
    wanted={c['target_id'] for c in report['cases']}
    targets={r['id']:r for r in records if r['id'] in wanted}
    if len(targets)!=len(wanted):
        raise ValueError('Há alvos anteriores ausentes do snapshot atual')
    cases=[]
    for saved in report['cases']:
        target=targets[saved['target_id']]
        name=target['name']
        if saved['scenario'] in {'nome_parcial','sem_pistas'}:
            name=name.split()[0]
        if saved['scenario']=='erro_digitacao':
            name=('X' if normalize(name)[0]!='x' else 'Z')+name[1:]
        if hashlib.sha256(normalize(name).encode()).hexdigest()!=saved['query_name_hash']:
            raise ValueError('A consulta anterior não pode ser reproduzida exatamente')
        cases.append(Case(saved['id'],saved['scenario'],target,Person(name,saved['year'],saved['region'])))
    return cases


def build_cases(records, excluded, per_cell=40, seed=20261121):
    """Um alvo por caso, sem reposição entre cenários e sem exemplos anteriores."""
    rng = random.Random(seed)
    counts = Counter((r['act'], normalize(r['name'])) for r in records if r['name'])
    used = set(excluded)
    cases = []
    for scenario in SCENARIOS:
        for act in ACTS:
            pool = []
            for r in records:
                if r['id'] in used or r['act'] != act or not r['id'].startswith('FAKE-') or not r['name']:
                    continue
                if scenario == 'sem_pistas':
                    if r['event_year'] is not None and r['region'] is not None:
                        continue
                elif r['event_year'] is None or r['region'] is None:
                    continue
                if scenario == 'homonimos' and counts[(act, normalize(r['name']))] < 2:
                    continue
                pool.append(r)
            pool.sort(key=lambda r: r['id'])
            if len(pool) < per_cell:
                raise ValueError(f'Amostra insuficiente para {scenario}/{act}: {len(pool)}')
            for target in rng.sample(pool, per_cell):
                used.add(target['id'])
                name, year, region = target['name'], target['event_year'], target['region']
                if scenario in {'nome_parcial', 'sem_pistas'}:
                    name = name.split()[0]
                if scenario in {'sem_pistas', 'homonimos'}:
                    year, region = None, None
                if scenario == 'regiao_incorreta':
                    region = rng.choice([f'R{i}' for i in range(1, 7) if f'R{i}' != region])
                if scenario == 'ano_incorreto':
                    year = 2000 + (year - 2000 + 13) % 27
                if scenario == 'erro_digitacao':
                    name = ('X' if normalize(name)[0] != 'x' else 'Z') + name[1:]
                    if compare(Person(name), target['name'], None, None) is not None:
                        raise AssertionError('Controle de erro de digitação não removeu correspondência')
                cases.append(Case(f'C{len(cases)+1:04}', scenario, target, Person(name, year, region)))
    return cases


def shuffled_order(nodes, case_id, repeat, seed):
    digest = hashlib.sha256(f'{seed}:{case_id}:{repeat}'.encode()).digest()
    order = sorted(n['id'] for n in nodes)
    random.Random(int.from_bytes(digest[:8], 'big')).shuffle(order)
    return order


def response_fixture(case, prepared):
    """Conteúdo dos nós simulado a partir do snapshot; alvo não é usado para responder."""
    replies = defaultdict(list)
    fragments = normalize(case.person.name).split()
    act = case.target['act']
    for row, normalized in prepared[act]:
        if all(f in normalized for f in fragments):
            score = compare(case.person, row['name'], row['event_year'], row['region'])
            if score is not None:
                replies[row['node_id']].append(Record(row['id'], row['act'], row['token'], score))
    return {node: Response('candidatos', tuple(items)) for node, items in replies.items()}


def paired_bootstrap(case_values, strata, repeats=1000, seed=123):
    """IC pareado estratificado; sementes aleatórias já foram agregadas por alvo."""
    if not case_values:
        return [None, None]
    grouped = defaultdict(list)
    for case_id, value in case_values.items():
        grouped[strata[case_id]].append(value)
    rng = random.Random(seed)
    samples = []
    count = len(case_values)
    for _ in range(repeats):
        total = sum(sum(rng.choices(values, k=len(values))) for values in grouped.values())
        samples.append(total / count)
    samples.sort()
    return [samples[int(.025*(repeats-1))], samples[int(.975*(repeats-1))]]


def aggregate(rows):
    cells = defaultdict(list)
    for r in rows:
        cells[(r['case'], r['strategy'], r['budget'])].append(r)
    collapsed = []
    metrics = ('target_found', 'top1', 'top5', 'reciprocal_rank', 'candidate_recall',
               'nodes', 'avoided_fraction', 'request_bytes', 'response_bytes', 'core_ms', 'mandatory_completion')
    for group in cells.values():
        first = group[0]
        item = {k:first[k] for k in ('case','act','scenario','strategy','budget','recoverable')}
        for metric in metrics:
            vals = [r[metric] for r in group if r[metric] is not None]
            item[metric] = mean(vals) if vals else None
        collapsed.append(item)
    summary = []
    for scenario in ('todos', 'recuperaveis') + SCENARIOS:
        for budget in BUDGETS:
            for strategy in ('fixed','rules','random'):
                selected = [r for r in collapsed if r['budget']==budget and r['strategy']==strategy
                            and (scenario=='todos' or scenario=='recuperaveis' and r['recoverable']
                                 or r['scenario']==scenario)]
                if not selected:
                    continue
                item = dict(scenario=scenario, budget=budget, strategy=strategy, cases=len(selected))
                for metric in metrics:
                    values = [r[metric] for r in selected if r[metric] is not None]
                    item[metric] = mean(values) if values else None
                summary.append(item)
    return collapsed, summary


def comparisons(collapsed, bootstrap_repeats):
    index = {(r['case'],r['strategy'],r['budget']):r for r in collapsed}
    strata = {r['case']:(r['scenario'],r['act']) for r in collapsed}
    results = []
    for scope in ('todos','recuperaveis') + SCENARIOS:
        for budget in BUDGETS:
            rules = [r for r in collapsed if r['strategy']=='rules' and r['budget']==budget
                     and (scope=='todos' or scope=='recuperaveis' and r['recoverable'] or r['scenario']==scope)]
            for baseline in ('fixed','random'):
                for metric in ('target_found', 'top1', 'candidate_recall'):
                    differences = {r['case']:r[metric]-index[r['case'],baseline,budget][metric]
                                   for r in rules if r[metric] is not None and index[r['case'],baseline,budget][metric] is not None}
                    if differences:
                        results.append(dict(scope=scope, budget=budget, baseline=baseline, metric=metric,
                            cases=len(differences), difference=mean(differences.values()),
                            ci95=paired_bootstrap(differences,strata,bootstrap_repeats)))
    return results


def write_report(report, output):
    output.mkdir(parents=True, exist_ok=True)
    (output/'comparacao.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    for name, rows in [('execucoes',report['rows']),('resumo',report['summary']),('diferencas_pareadas',report['paired_differences'])]:
        with (output/f'{name}.csv').open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    lines=['# Comparação ampliada de estratégias de busca','',
        f"Snapshot: {report['manifest']['records']} registros e {report['manifest']['nodes']} nós. {len(report['cases'])} alvos distintos reservados; {len(report['rows'])} execuções do núcleo.",
        '', '## Recuperação em todos os cenários', '',
        'Inclui o controle de erro de digitação, sem correção aproximada de nomes no sistema atual.', '',
        '| Orçamento | Fixa | Regras | Aleatória |', '|---|---:|---:|---:|']
    for budget in BUDGETS:
        rates={r['strategy']:r['target_found'] for r in report['summary'] if r['scenario']=='todos' and r['budget']==budget}
        lines.append(f"| {budget:.0%} | {rates['fixed']:.1%} | {rates['rules']:.1%} | {rates['random']:.1%} |")
    lines += ['', '## Recuperação nos casos com nome recuperável', '',
        'As linhas abaixo excluem somente o controle de erro de digitação, cujo alvo não satisfaz a comparação atual. Os resultados com todos os casos e por cenário estão no JSON e no CSV.', '',
        '| Orçamento | Fixa | Regras | Aleatória (média de sementes) | Regras − fixa, IC 95% (pp) | Regras − aleatória, IC 95% (pp) |',
        '|---|---:|---:|---:|---:|---:|']
    for budget in BUDGETS:
        rates = {r['strategy']:r['target_found'] for r in report['summary'] if r['scenario']=='recuperaveis' and r['budget']==budget}
        diffs = {r['baseline']:r for r in report['paired_differences'] if r['scope']=='recuperaveis' and r['budget']==budget and r['metric']=='target_found'}
        def fmt(d): return f"{d['difference']*100:+.1f} [{d['ci95'][0]*100:+.1f}; {d['ci95'][1]*100:+.1f}]"
        lines.append(f"| {budget:.0%} | {rates['fixed']:.1%} | {rates['rules']:.1%} | {rates['random']:.1%} | {fmt(diffs['fixed'])} | {fmt(diffs['random'])} |")
    lines += ['', '## Cenários com orçamento de 25%', '',
        '| Cenário | Casos | Fixa: alvo | Regras: alvo | Aleatória: alvo |', '|---|---:|---:|---:|---:|']
    for scenario in SCENARIOS:
        selected = {r['strategy']:r for r in report['summary'] if r['scenario']==scenario and r['budget']==.25}
        lines.append(f"| {scenario} | {selected['rules']['cases']} | {selected['fixed']['target_found']:.1%} | {selected['rules']['target_found']:.1%} | {selected['random']['target_found']:.1%} |")
    lines += ['', '## Ranking e contatos nos casos com nome recuperável', '',
        '| Orçamento | Top1: fixa | Top1: regras | Top1: aleatória | Nós consultados por estratégia |',
        '|---|---:|---:|---:|---:|']
    for budget in BUDGETS:
        selected={r['strategy']:r for r in report['summary'] if r['scenario']=='recuperaveis' and r['budget']==budget}
        lines.append(f"| {budget:.0%} | {selected['fixed']['top1']:.1%} | {selected['rules']['top1']:.1%} | {selected['random']['top1']:.1%} | {selected['rules']['nodes']:.0f} |")
    lines += ['', '## Protocolo e limites', '', *['- '+line for line in report['protocol']], '',
        'Amostra, versões congeladas, hashes, métricas por ato/cenário/orçamento e IC pareados estão nos artefatos. Os alvos e IDs de referência nunca são entregues ao priorizador. Não houve ajuste das regras a partir destes resultados.']
    (output/'relatorio.md').write_text('\n'.join(lines)+'\n')


async def evaluate(nodes, records, excluded, args, manifest):
    eligible = sorted(n['id'] for n in nodes)
    replay=getattr(args,'replay_cases',None)
    cases = replay_cases(records,json.loads(replay.read_text())) if replay else build_cases(records,excluded,args.per_cell,args.sample_seed)
    prepared=defaultdict(list)
    for row in records:
        if row['name'] and row['node_id'] in eligible:
            prepared[row['act']].append((row,normalize(row['name'])))
    rows=[]
    violations=[]
    started=time.perf_counter()
    routes={act:load_route(act,CATALOG/'apresentacao') for act in ACTS}
    for index,case in enumerate(cases):
        route=routes[case.target['act']]
        query=Query(case.id,route.act,purpose=route.purpose,region=case.person.region,
                    year=case.person.year,person=case.person)
        fixtures=response_fixture(case,prepared)
        truth={r.id for response in fixtures.values() for r in response.records}
        recoverable=case.target['id'] in truth
        async def consult(node, request):
            return fixtures.get(node,Response('sem_resultado'))
        orders=[('fixed',None,eligible),('rules',None,prioritize(query,nodes))]
        orders += [('random',repeat,shuffled_order(nodes,case.id,repeat,args.order_seed)) for repeat in range(args.random_repeats)]
        for strategy,repeat,order in orders:
            for fraction in BUDGETS:
                policy=replace(route.policy,fraction=fraction)
                result=await run_route(query,eligible,order,consult,route=route,policy=policy)
                ranked=sorted(result.candidates,key=lambda r:(tuple(-v for v in r.comparison),r.id))
                ids=[r.id for r in ranked]
                found=set(ids)
                position=ids.index(case.target['id'])+1 if case.target['id'] in found else None
                if result.confirmed or result.state!='inconclusivo' or not found<=truth or len(result.contacted)>math.ceil(fraction*len(nodes)):
                    violations.append(dict(case=case.id,strategy=strategy,budget=fraction,reason='invariante'))
                if fraction==1 and (found!=truth or (recoverable and position is None)):
                    violations.append(dict(case=case.id,strategy=strategy,budget=fraction,reason='cobertura_total'))
                mandatory=[c for c in result.checklist if c['kind']=='obrigatoria']
                rows.append(dict(case=case.id,scenario=case.scenario,act=route.act,strategy=strategy,
                    random_repeat=repeat,budget=fraction,recoverable=recoverable,
                    target_found=position is not None,top1=position==1,top5=position is not None and position<=5,
                    reciprocal_rank=1/position if position else 0,candidate_recall=len(found&truth)/len(truth) if truth else None,
                    candidates=len(found),reference_candidates=len(truth),nodes=len(result.contacted),
                    avoided_fraction=1-len(result.contacted)/len(nodes),request_bytes=result.request_bytes,
                    response_bytes=result.response_bytes,core_ms=result.elapsed_ms,
                    mandatory_completion=mean(c['state']=='concluida' for c in mandatory),
                    reason=result.reason))
        if (index+1)%20==0:
            print(f'{index+1}/{len(cases)} alvos; {len(rows)} execuções',flush=True)
    collapsed,summary=aggregate(rows)
    paired=comparisons(collapsed,args.bootstrap_repeats)
    protocol=[
        f'{args.per_cell} alvos por ato/cenário; sete cenários; três atos; seleção sem reposição com semente {args.sample_seed}.',
        'Excluídos dos alvos os IDs que apareceram nos resultados da avaliação HTTP anterior. A reserva é retrospectiva; não é dataset de população externa.',
        'Sem treinamento ou ajuste: regras, comparação de nomes e rotas congeladas antes da seleção; hashes registrados.',
        'Fixa: ID crescente. Regras: implementação existente. Aleatória: permutação independente por caso e semente, reutilizada entre os quatro orçamentos.',
        f'{args.random_repeats} ordens aleatórias por caso. Cada alvo tem o mesmo peso: ordens aleatórias são promediadas antes de comparar estratégias.',
        f'IC de 95% por bootstrap pareado estratificado por cenário/ato, {args.bootstrap_repeats} reamostragens dos alvos. ICs exploratórios, sem correção de múltiplas comparações.',
        'Região e ano incorretos alteram pistas, não removem o alvo da referência. Erro de digitação modifica um caractere do nome e é um controle explicitamente não recuperável pela comparação atual.',
        'Homônimos: nome completo repetido no mesmo ato, sem pistas de ano/região. Sem pistas: nome parcial de registros com ano ou região ausente.',
        'Recall de candidatos mede a regra de comparação, não identidade civil. Recuperação do alvo usa ID externo; top1 e MRR avaliam posição do alvo conhecido.',
        'Execução do núcleo real e checklist v2 com respostas pré-calculadas dos nós, sem latência artificial, HTTP ou PostgreSQL durante a busca; tempos não são benchmark de produção.',
        'Mesmo teto, lote, concorrência e prazo em todas as estratégias; sem falhas simuladas nesta comparação. API e banco não são modificados.',
        'Busca por pessoa não para ao encontrar candidato. Contatos são iguais no mesmo orçamento; ganhos de cobertura não equivalem a economia já executada.',
        'A amostra tem quotas iguais, incluindo cenários adversos. Sua média não representa frequência desses cenários em uma população real.',
        'Metadados dos nós cobrem todos os anos de 2000 a 2026; o período não discrimina os nós neste dataset. Dados sintéticos de uma família de geração, não validação externa.',
        'Não foram usados modelos externos, credenciais de provedores ou chamadas pagas.']
    if replay:
        protocol[0]='Reexecução das mesmas entradas e IDs-alvo de '+str(replay)+'. Não é uma nova reserva de teste intocada.'
    report=dict(manifest=manifest,protocol=protocol,duration_seconds=time.perf_counter()-started,
        sample_seed=args.sample_seed,random_order_seed=args.order_seed,random_repeats=args.random_repeats,
        prioritizer_version=VERSION,source_hashes={name:hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in ('prioritizer.py','matching.py','search.py','routes.py','route_comparison.py')},
        route_hashes={act:hashlib.sha256((CATALOG/'apresentacao'/f'{act}.json').read_bytes()).hexdigest() for act in ACTS},
        excluded_target_count=len(excluded),cases=[dict(id=c.id,scenario=c.scenario,act=c.target['act'],target_id=c.target['id'],
            query_name_hash=hashlib.sha256(normalize(c.person.name).encode()).hexdigest(),year=c.person.year,region=c.person.region) for c in cases],
        violations=violations,summary=summary,paired_differences=paired,rows=rows)
    write_report(report,args.output)
    print(f'Concluído: {len(cases)} alvos, {len(rows)} execuções, {len(violations)} violações, {report["duration_seconds"]:.1f}s.',flush=True)
    if violations:
        raise SystemExit(1)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exclude-report',type=Path,default=Path('output/benchmark_100000/benchmark_100000.json'))
    parser.add_argument('--output',type=Path,default=Path('output/comparacao_ampliada'))
    parser.add_argument('--per-cell',type=int,default=40)
    parser.add_argument('--sample-seed',type=int,default=20261121)
    parser.add_argument('--order-seed',type=int,default=7319)
    parser.add_argument('--random-repeats',type=int,default=10)
    parser.add_argument('--bootstrap-repeats',type=int,default=1000)
    parser.add_argument('--replay-cases',type=Path)
    args=parser.parse_args()
    if min(args.per_cell,args.random_repeats,args.bootstrap_repeats)<1:
        parser.error('Contagens precisam ser positivas')
    old=json.loads(args.exclude_report.read_text())
    old_ids={r['query_id'] for r in old['rows'] if r.get('query_id') and r['family']=='exemplos'}
    engine,sessions=database()
    with engine.connect().execution_options(isolation_level='REPEATABLE READ') as connection:
        from sqlalchemy.orm import Session
        with Session(connection) as session:
            from sqlalchemy import text
            session.execute(text('SET TRANSACTION READ ONLY'))
            dataset=session.scalars(select(Dataset)).first()
            if dataset is None or dataset.manifest.get('synthetic') is not True:
                raise RuntimeError('Exige banco exclusivamente sintético')
            nodes=sorted([dict(n.metadata_json) for n in session.scalars(select(Node)) if n.metadata_json['enabled']],key=lambda n:n['id'])
            if not nodes:
                raise RuntimeError('Sem nós elegíveis')
            columns=[getattr(SyntheticRecord,k) for k in ('id','node_id','act','token','name','event_year','region')]
            records=[dict(row) for row in session.execute(select(*columns).order_by(SyntheticRecord.id)
                .execution_options(yield_per=2000)).mappings()]
            saved=list(session.scalars(select(Execution).where(Execution.id.in_(old_ids))))
            if {r.id for r in saved} != old_ids:
                raise RuntimeError('Histórico anterior incompleto: não é possível reservar alvos com segurança')
            excluded={r['id'] for e in saved for group in ('confirmed','candidates') for r in (e.result or {}).get(group,[])}
            manifest=dict(dataset_version=dataset.id,records=len(records),nodes=len(nodes),
                generated_batches=[b['batch_id'] for b in dataset.manifest.get('generated_batches',[])],
                snapshot_hash=hashlib.sha256(json.dumps(dict(nodes=nodes,records=records),sort_keys=True,ensure_ascii=False).encode()).hexdigest(),
                database_read_only=True,python_version=__import__('platform').python_version())
    engine.dispose()
    asyncio.run(evaluate(nodes,records,excluded,args,manifest))


if __name__=='__main__':
    main()
