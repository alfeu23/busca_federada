"""Held-out synthetic person searches; live Jev evaluation is explicitly opt-in."""
import argparse
import asyncio
import json
from pathlib import Path
import time
from statistics import mean
import math
from .jev import order_nodes
from .matching import compare
from .prioritizer import prioritize
from .search import Person, Query, Record, Response, Policy, search
from .seed import generate


async def evaluate(live=False):
    rows = []
    for seed in (101, 202):
        nodes, records = generate(seed)
        targets = records[::151]
        for target in targets:
            query = Query('evaluation', target['act'], region=target['region'],
                          year=target['event_year'], person=Person(target['name'].split()[0], target['event_year'], target['region']))
            truth = {r['id'] for r in records if r['act'] == query.act and
                     compare(query.person, r['name'], r['event_year'], r['region']) is not None}
            async def consult(node, request):
                candidates = []
                for r in records:
                    if r['node_id'] == node and r['act'] == request.act:
                        score = compare(request.person, r['name'], r['event_year'], r['region'])
                        if score is not None:
                            candidates.append(Record(r['id'], r['act'], r['token'], score))
                return Response('candidatos' if candidates else 'sem_resultado', tuple(candidates))
            for fraction in (.25, .5, .75, 1.):
                for strategy in ('fixed', 'rules', 'jev', 'hybrid'):
                    began = time.perf_counter()
                    info = dict(elapsed_ms=0, request_bytes=0, fallback_reason=None, model=None)
                    if strategy == 'fixed':
                        ordered = sorted(n['id'] for n in nodes)
                    elif strategy == 'rules':
                        ordered = prioritize(query, nodes)
                    elif live:
                        ordered, info = await order_nodes(query, nodes, provider=strategy, fraction=fraction)
                    else:
                        rows.append(dict(seed=seed, budget=fraction, strategy=strategy, skipped='live_provider_disabled'))
                        continue
                    result = await search(query, [n['id'] for n in nodes], ordered, consult, Policy(fraction=fraction))
                    found = {r.id for r in result.candidates}
                    rows.append(dict(seed=seed, budget=fraction, strategy=strategy,
                        candidate_recall=len(found & truth) / len(truth), target_retrieved=target['id'] in found,
                        contacted_nodes=len(result.contacted), request_bytes=result.request_bytes,
                        response_bytes=result.response_bytes, inference_bytes=info['request_bytes'],
                        inference_ms=info['elapsed_ms'], total_ms=(time.perf_counter()-began)*1000,
                        fallback_reason=info['fallback_reason'], model=info['model'],
                        query_case=f"{seed}-{target['id']}", provider=info.get('provider', strategy),
                        skip_reason=info.get('skip_reason'), scores=info.get('scores', {})))
    summary = {}
    for strategy in ('fixed', 'rules', 'jev', 'hybrid'):
        measured = [r for r in rows if r['strategy'] == strategy and 'skipped' not in r]
        if not measured:
            summary[strategy] = dict(skipped='live_provider_disabled')
            continue
        latency = sorted(r['total_ms'] for r in measured)
        summary[strategy] = dict(queries=len(measured),
            candidate_recall=mean(r['candidate_recall'] for r in measured),
            target_retrieval_rate=mean(r['target_retrieved'] for r in measured),
            mean_contacted_nodes=mean(r['contacted_nodes'] for r in measured),
            total_bytes=sum(r['request_bytes'] + r['response_bytes'] + r['inference_bytes'] for r in measured),
            fallback_frequency=mean(r['fallback_reason'] is not None for r in measured),
            mean_inference_ms=mean(r['inference_ms'] for r in measured),
            latency_p95_ms=latency[math.ceil(.95 * len(latency)) - 1])
    return dict(summary=summary, synthetic=True, held_out_seeds=[101,202], live_jev=live,
                scope='In-memory functional comparison; excludes PostgreSQL and HTTP overhead.', rows=rows,
                by_strategy_budget={f'{strategy}-{budget}': dict(
                    executions=len(group), target_retrieval_rate=mean(r['target_retrieved'] for r in group),
                    candidate_recall=mean(r['candidate_recall'] for r in group),
                    mean_total_ms=mean(r['total_ms'] for r in group),
                    fallbacks=sum(r['fallback_reason'] is not None for r in group),
                    skipped_calls=sum(r.get('skip_reason') is not None for r in group),
                    actual_providers={p: sum(r.get('provider') == p for r in group) for p in ('fixed','rules','jev','hybrid')})
                    for strategy in ('fixed','rules','jev','hybrid') for budget in (.25,.5,.75,1.)
                    if (group := [r for r in rows if r['strategy']==strategy and r['budget']==budget and 'skipped' not in r])})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--live-jev', action='store_true')
    parser.add_argument('--output', type=Path, default=Path('output/person_experiments.json'))
    args = parser.parse_args()
    report = asyncio.run(evaluate(args.live_jev))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(f"Saved {len(report['rows'])} rows to {args.output}")
