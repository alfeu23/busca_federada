"""Allowlisted node metadata only. Provider judgments cannot confirm identity."""
import asyncio
import math
import os
import time
import httpx
from .prioritizer import prioritize, compatibility, VERSION
from .search import payload_bytes


async def order_nodes(query, nodes, *, provider=None, transport=None, fraction=.5):
    from .search import Policy
    Policy(fraction=fraction)
    began = time.perf_counter()
    baseline = prioritize(query, nodes)
    info = dict(provider='rules', model=None, fallback_reason=None, request_bytes=0)
    requested = provider or os.getenv('SEARCH_PRIORITIZER', 'hybrid')
    info.update(requested_provider=requested, skip_reason=None, scores={})
    def finish(order, reason=None):
        info['fallback_reason'] = reason
        info['elapsed_ms'] = (time.perf_counter() - began) * 1000
        info['version'] = 'hybrid-v1' if requested == 'hybrid' else (VERSION if info['provider'] == 'rules' else 'jev-routing-v1')
        return order, info
    provider = requested
    if provider == 'rules':
        return finish(baseline)
    if provider not in {'jev', 'hybrid'}:
        return finish(baseline, 'invalid_provider')
    selected = baseline
    if provider == 'hybrid':
        by_id = {n['id']: n for n in nodes}
        budget = math.ceil(fraction * len(nodes))
        if not nodes or budget == len(nodes) or compatibility(query, by_id[baseline[budget-1]]) != compatibility(query, by_id[baseline[budget]]):
            info['skip_reason'] = 'no_boundary_tie'
            return finish(baseline)
        if query.region is None and query.year is None:
            info['skip_reason'] = 'missing_routing_clues'
            return finish(baseline)
        key = compatibility(query, by_id[baseline[budget-1]])
        selected = [n for n in baseline if compatibility(query, by_id[n]) == key]
        nodes = [by_id[n] for n in selected]
    if not os.getenv('TYPESAFE_API_KEY'):
        return finish(baseline, 'missing_credentials')
    if not nodes or (query.region is None and query.year is None):
        return finish(baseline, 'missing_routing_clues')
    state = dict(act=query.act, nodes=[{k: n[k] for k in
                 ('id', 'acts', 'region', 'year_start', 'year_end')} for n in nodes])
    state.update({k: v for k, v in dict(region=query.region, year=query.year).items() if v is not None})
    body = dict(model=os.getenv('JEV_MODEL', 'jev-latest'), state=state,
        questions={n['id']: dict(type='score',
            instructions=f"Rate node {n['id']} coverage compatibility with the supplied act, region and year. Missing clues are neutral. This is routing, not identity confirmation.",
            criteria=['Incompatible coverage', 'Unknown coverage', 'Partially compatible', 'Compatible coverage']) for n in nodes})
    info['request_bytes'] = payload_bytes(body)
    try:
        async with asyncio.timeout(.8):
            async with httpx.AsyncClient(transport=transport, timeout=.8) as client:
                response = await client.post('https://api.typesafe.ai/v1/systemone', json=body,
                    headers={'Authorization': 'Bearer ' + os.environ['TYPESAFE_API_KEY']})
                response.raise_for_status()
                data = response.json()
        answers = data['answers']
        if set(answers) != set(selected) or not isinstance(data['model'], str) or not data['model']:
            raise ValueError()
        scores = {}
        for node, answer in answers.items():
            score = answer['score']
            if answer['type'] != 'score' or type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 3:
                raise ValueError()
            scores[node] = score
        info.update(provider=provider, model=data['model'], scores=scores)
        ranked = iter(sorted(selected, key=lambda node: (-scores[node], node)))
        return finish([next(ranked) if node in scores else node for node in baseline])
    except (TimeoutError, httpx.TimeoutException):
        return finish(baseline, 'timeout')
    except Exception:
        return finish(baseline, 'provider_or_contract_error')
