"""Allowlisted node metadata only. Provider judgments cannot confirm identity."""
import asyncio
import math
import os
import time
import httpx
from .prioritizer import prioritize, VERSION
from .search import payload_bytes


async def order_nodes(query, nodes, *, provider=None, transport=None):
    began = time.perf_counter()
    baseline = prioritize(query, nodes)
    info = dict(provider='rules', model=None, fallback_reason=None, request_bytes=0)
    def finish(order, reason=None):
        info['fallback_reason'] = reason
        info['elapsed_ms'] = (time.perf_counter() - began) * 1000
        info['version'] = VERSION if info['provider'] == 'rules' else 'jev-routing-v1'
        return order, info
    provider = provider or os.getenv('SEARCH_PRIORITIZER', 'rules')
    if provider == 'rules':
        return finish(baseline)
    if provider != 'jev':
        return finish(baseline, 'invalid_provider')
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
        if set(answers) != set(baseline) or not isinstance(data['model'], str) or not data['model']:
            raise ValueError()
        scores = {}
        for node, answer in answers.items():
            score = answer['score']
            if answer['type'] != 'score' or type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 3:
                raise ValueError()
            scores[node] = score
        info.update(provider='jev', model=data['model'])
        return finish(sorted(baseline, key=lambda node: -scores[node]))
    except (TimeoutError, httpx.TimeoutException):
        return finish(baseline, 'timeout')
    except Exception:
        return finish(baseline, 'provider_or_contract_error')
