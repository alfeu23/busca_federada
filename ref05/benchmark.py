"""Benchmark HTTP sequencial dos exemplos e falhas sobre o banco sintético local."""
import argparse
import csv
import json
import math
import os
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, median
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from sqlalchemy import URL, select, func
from .db import Node, SyntheticRecord, Dataset, database
from .matching import compare
from .search import Person


def request(base, path, body=None):
    began = time.perf_counter()
    req = Request(base + path, data=json.dumps(body).encode() if body is not None else None,
                  headers={'Content-Type':'application/json'})
    try:
        with urlopen(req, timeout=45) as response:
            code, data = response.status, json.load(response)
    except HTTPError as error:
        code, data = error.code, json.load(error)
    return code, data, (time.perf_counter() - began)*1000


def summarize(rows):
    times = sorted(r['http_ms'] for r in rows)
    return dict(executions=len(rows), mean_ms=mean(times), median_ms=median(times),
                p95_ms=times[math.ceil(.95*len(times))-1], max_ms=max(times),
                failures=sum(not r['expected_ok'] for r in rows),
                timeouts=sum(r.get('reason')=='prazo_global_esgotado' for r in rows))


def validate_batch(records, manifest):
    expected = manifest['records']
    if type(expected) is not int or expected < 1:
        raise ValueError('Contagem inválida no manifesto do lote')
    prefix = 'FAKE-' + manifest['batch_id'] + '-'
    actual = sum(r['id'].startswith(prefix) for r in records)
    if actual != expected:
        raise RuntimeError(f'Lote incompleto: esperados {expected} registros, encontrados {actual}')
    return actual


def run(args):
    url = os.getenv('DATABASE_URL')
    if not url:
        url = URL.create('postgresql+psycopg', username=os.getenv('POSTGRES_USER','ref05'),
            password=os.environ['POSTGRES_PASSWORD'], host=os.getenv('POSTGRES_HOST','db'),
            port=5432,database=os.getenv('POSTGRES_DB','ref05')).render_as_string(hide_password=False)
    engine, sessions = database(url)
    bundle = json.loads(args.bundle.read_text())
    with sessions() as session:
        dataset=session.scalars(select(Dataset)).first()
        if dataset is None or dataset.manifest.get('synthetic') is not True:
            raise RuntimeError('Benchmark exige banco sintético inicializado')
        saved={n.id:dict(n.metadata_json) for n in session.scalars(select(Node))}
        columns = [getattr(SyntheticRecord, key) for key in ('id','act','token','name','event_year','region')]
        records=[dict(row) for row in session.execute(select(*columns).execution_options(yield_per=2000)).mappings()]
    validate_batch(records, bundle['manifest'])
    def configure(behavior='normal', delay=2, one=False, restore=False):
        with sessions.begin() as session:
            for n in session.scalars(select(Node)):
                if restore:
                    n.metadata_json=saved[n.id]
                else:
                    n.metadata_json=dict(saved[n.id], enabled=True,
                        behavior=behavior if not one or n.id=='N-00' else 'normal',
                        delay_ms=delay if not one or n.id=='N-00' else 2)
    cases=[]
    static=Path(__file__).with_name('static')
    for i,e in enumerate(json.loads((static/'demonstracoes.json').read_text())):
        cases.append((f'token_{i+1:02}',dict(act=e['act'],purpose=f"localizar_{e['act']}_sintetico",token=e['token'])))
    for i,e in enumerate(json.loads((static/'person_demonstracoes.json').read_text())):
        cases.append((f'pessoa_interface_{i+1:02}',dict(act=e['act'],purpose=f"localizar_{e['act']}_sintetico",person=e['person'])))
    for i,e in enumerate(bundle['examples']):
        cases.append((f'lote_{i+1:02}_{e["scenario"]}',{k:v for k,v in e['request'].items() if k!='budget_fraction'}))
    extra_manifests=[]
    for batch_index,path in enumerate(getattr(args,'extra_cases',[])):
        extra=json.loads(path.read_text())
        validate_batch(records,extra['manifest'])
        extra_manifests.append(extra['manifest'])
        for i,e in enumerate(extra['examples']):
            cases.append((f'extra_{batch_index+1}_{i+1:02}_{e["scenario"]}',
                {k:v for k,v in e['request'].items() if k!='budget_fraction'}))
    truths={}
    for name,body in cases:
        if 'person' in body:
            person=Person(**body['person'])
            truths[name]={r['id'] for r in records if r['act']==body['act'] and compare(person,r['name'],r['event_year'],r['region']) is not None}
        else:
            truths[name]={r['id'] for r in records if r['act']==body['act'] and r['token']==body['token']}
    rows=[]
    def execute(name, family, body, expected_code=201, expected_reason=None, truth=None):
        code,data,elapsed=request(args.base,'/consultas',body)
        result=data.get('result') or {}; metrics=result.get('metrics') or {}
        found={r['id'] for k in ('confirmed','candidates') for r in result.get(k,[])}
        ok=code==expected_code and (expected_reason is None or result.get('reason')==expected_reason)
        if code==201 and 'person' in body:
            ok &= result.get('state')=='inconclusivo' and not result.get('confirmed')
        recall=None
        if truth is not None:
            recall=len(found & truth)/len(truth) if truth else None
            ok &= found <= truth
            if body.get('budget_fraction')==1 and result.get('reason') not in {'prazo_global_esgotado','nos_esgotados_com_falhas'}:
                ok &= found==truth
        row=dict(case=name,family=family,act=body.get('act'),budget=body.get('budget_fraction'),
            http_status=code,http_ms=elapsed,state=result.get('state'),reason=result.get('reason'),
            nodes=metrics.get('contacted_nodes'),search_ms=metrics.get('elapsed_ms'),
            execution_ms=metrics.get('execution_ms'),candidates=len(result.get('candidates',[])),
            expected_candidates=len(truth) if truth is not None else None,recall=recall,
            expansions=metrics.get('expansions'),expected_ok=bool(ok),query_id=data.get('id'))
        rows.append(row)
        if len(rows)%20==0: print(f'{len(rows)} execuções concluídas',flush=True)
        return data
    began=time.perf_counter()
    try:
        configure()
        request(args.base,'/consultas',dict(cases[0][1],budget_fraction=.25))
        for name,body in cases:
            for budget in (.25,.5,.75,1.):
                for _ in range(args.repeats):
                    execute(name,'exemplos_novo_lote' if name.startswith('extra_') else 'exemplos',
                            dict(body,budget_fraction=budget),truth=truths[name])
        for act in ('nascimento','casamento','obito'):
            base=dict(act=act,purpose=f'localizar_{act}_sintetico',token='ABSENT-BENCHMARK')
            for budget,reason in ((.25,'orcamento_esgotado'),(1.,'nos_esgotados_sem_correspondencia')):
                for _ in range(args.repeats):
                    execute('ausente_'+str(budget),'ausencia',dict(base,budget_fraction=budget),expected_reason=reason)
            for fault in ('indisponivel','erro','parcial','timeout','prazo_global'):
                configure(behavior=fault if fault in {'indisponivel','erro','parcial'} else 'normal',
                          delay=1000 if fault in {'timeout','prazo_global'} else 2,
                          one=fault!='prazo_global')
                try:
                    for _ in range(args.repeats):
                        execute(fault,'falhas',dict(base,budget_fraction=1),expected_reason=
                                'prazo_global_esgotado' if fault=='prazo_global' else 'nos_esgotados_com_falhas')
                finally: configure()
        base=dict(act='nascimento',purpose='localizar_nascimento_sintetico',token='SYN-0000')
        invalid=[dict(base,token=''),dict(base,year=1999),dict(base,purpose='incompativel'),
                 dict(base,budget_fraction=1.1),dict(base,person={'name':'Ana'}),dict(base,extra=True)]
        for i,body in enumerate(invalid):
            for _ in range(args.repeats): execute(f'entrada_invalida_{i+1}','validacao',body,expected_code=422)
        for row in [r for r in rows if r['query_id']][:3]:
            code,data,elapsed=request(args.base,'/consultas/'+row['query_id'])
            rows.append(dict(case='recuperar_historico',family='historico',act=None,budget=None,
                http_status=code,http_ms=elapsed,expected_ok=code==200 and data['id']==row['query_id']))
    finally:
        configure(restore=True)
        engine.dispose()
    groups=defaultdict(list)
    for row in rows: groups[(row['family'],row.get('budget'))].append(row)
    report=dict(created_at=datetime.now(timezone.utc).isoformat(),synthetic=True,
        dataset_records=len(records),dataset_nodes=len(saved),batch_id=bundle['manifest']['batch_id'],
        extra_batches=[m['batch_id'] for m in extra_manifests],
        repetitions=args.repeats,example_cases=len(cases),duration_seconds=time.perf_counter()-began,
        scope='HTTP local sequencial; inclui persistência; aquecimento excluído; configurações dos nós restauradas.',
        summary=summarize(rows),groups=[dict(family=k[0],budget=k[1],**summarize(v)) for k,v in groups.items()],rows=rows)
    write_case_report(rows, args.output)
    args.output.mkdir(parents=True,exist_ok=True)
    report_name = getattr(args, 'report_name', 'benchmark_100000')
    (args.output/f'{report_name}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with (args.output/f'{report_name}.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    lines=[f'# Benchmark HTTP — banco com {len(records):,} registros','',
        f"Banco: {len(records):,} registros; {len(saved)} nós. {len(cases)} exemplos × 4 orçamentos × {args.repeats} repetições, além de ausência, falhas, validação e histórico.",
        '', '| Família | Orçamento | Execuções | Média (ms) | Mediana (ms) | p95 (ms) | Máximo (ms) | Divergências |',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for g in report['groups']:
        lines.append(f"| {g['family']} | {g['budget'] if g['budget'] is not None else '—'} | {g['executions']} | {g['mean_ms']:.1f} | {g['median_ms']:.1f} | {g['p95_ms']:.1f} | {g['max_ms']:.1f} | {g['failures']} |")
    lines+=['',f"Total: {len(rows)} medições; divergências: {report['summary']['failures']}; prazo global atingido: {report['summary']['timeouts']}.",
        '', 'Tempos são de HTTP local completo, incluindo gravação final. CSV/JSON contêm tempo do núcleo e do serviço quando disponíveis. Aquecimento excluído; sem teste de carga concorrente. Configurações dos nós restauradas ao final.',
        '', f'Exemplos: nove tokens, cinco casos de pessoa da interface, {len(bundle["examples"])} exemplos do lote principal e {sum(len(json.loads(p.read_text())["examples"]) for p in getattr(args,"extra_cases",[]))} adicionais. Falhas artificiais são cenários esperados, não erros de infraestrutura. Não há alegação de cobertura de todas as entradas possíveis. Recall usa referência calculada sobre todo o banco antes das medições. Uma pessoa continua inconclusiva mesmo com recall completo.']
    (args.output/f'{report_name}.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(report['summary']),flush=True)
    if report['summary']['failures']: raise SystemExit(1)


def write_case_report(rows, output):
    groups = defaultdict(list)
    for row in rows:
        groups[(row['case'], row.get('act'), row.get('budget'))].append(row)
    lines = ['# Tempos por caso e orçamento', '',
        'HTTP completo local, sem concorrência entre consultas. Cada linha agrega as repetições do mesmo caso.', '',
        '| Caso | Ato | Orçamento | Repetições | Mediana (ms) | p95 (ms) | Estados / motivos | Divergências |',
        '|---|---|---:|---:|---:|---:|---|---:|']
    for (case, act, budget), measured in groups.items():
        stats = summarize(measured)
        reasons = ', '.join(sorted({r.get('reason') or str(r['http_status']) for r in measured}))
        lines.append(f"| {case} | {act or '—'} | {budget if budget is not None else '—'} | {len(measured)} | {stats['median_ms']:.1f} | {stats['p95_ms']:.1f} | {reasons} | {stats['failures']} |")
    output.mkdir(parents=True, exist_ok=True)
    (output/'benchmark_casos.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',type=Path,required=True)
    parser.add_argument('--output',type=Path,default=Path('output/benchmark_100000'))
    parser.add_argument('--base',default='http://127.0.0.1:8000')
    parser.add_argument('--repeats',type=int,default=3)
    parser.add_argument('--report-name', default='benchmark_100000')
    parser.add_argument('--extra-cases',type=Path,action='append',default=[])
    args=parser.parse_args()
    if args.repeats<1: parser.error('--repeats deve ser positivo')
    run(args)
