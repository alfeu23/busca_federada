"""Application service and persisted simulated nodes."""
import asyncio
import math
import psycopg
from dataclasses import asdict, replace
from datetime import timezone
from sqlalchemy import select
from .db import AuditEvent, Dataset, Execution, Node, now
from .prioritizer import VERSION, prioritize, explain
from .jev import order_nodes
from .matching import compare
import time
from .routes import CATALOG, load_route, run_route
from .search import Record, Response


def app_route(act):
    return load_route(act, CATALOG / 'apresentacao')


def public_result(result):
    data = asdict(result)
    for group in ('confirmed', 'candidates'):
        records = []
        for record in data[group]:
            safe = dict(id=record['id'], act=record['act'])
            if record['comparison']:
                exact, distance, region_match = record['comparison']
                safe['comparison'] = dict(exact_name=bool(exact),
                    year_distance=None if distance == -10000 else -distance,
                    region_match=None if region_match == -1 else bool(region_match))
            records.append(safe)
        data[group] = records
    data['metrics'] = dict(
        contacted_nodes=len(result.contacted), elapsed_ms=result.elapsed_ms,
        expansions=sum(e['type'] == 'expansion' for e in result.events),
        transmitted_fields=sum(len(e['request_fields']) for e in result.events if e['type'] == 'contact'),
        request_bytes=result.request_bytes, response_bytes=result.response_bytes)
    return data


def list_nodes(sessions):
    with sessions() as session:
        return [n.metadata_json for n in session.scalars(select(Node).order_by(Node.id))]


def envelope(execution):
    return dict(id=execution.id, status=execution.status,
                created_at=execution.created_at.astimezone(timezone.utc).isoformat(),
                finished_at=execution.finished_at.astimezone(timezone.utc).isoformat() if execution.finished_at else None,
                snapshot=execution.snapshot, result=execution.result)


def get_execution(sessions, query_id):
    with sessions() as session:
        row = session.get(Execution, query_id)
        return envelope(row) if row else None


def recover(sessions):
    with sessions.begin() as session:
        for row in session.scalars(select(Execution).where(Execution.status == 'em_andamento')):
            event = dict(type='termination', query_id=row.id, state='inconclusivo',
                         reason='execucao_interrompida', metrics_complete=False)
            row.status = 'concluida'
            row.finished_at = now()
            row.result = dict(state='inconclusivo', reason='execucao_interrompida',
                              confirmed=[], candidates=[], contacted=[], events=[event],
                              metrics=None, metrics_complete=False)
            session.add(AuditEvent(execution_id=row.id, sequence=0, data=event))


def prepare(sessions, query, fraction, routing=None, prepared_nodes=None):
    nodes = prepared_nodes if prepared_nodes is not None else [n for n in list_nodes(sessions) if n['enabled']]
    route = app_route(query.act)
    if query.person:
        version = f'ref05-{query.act}-person-v2'
        route = replace(route, version=version, policy=replace(route.policy, version=version),
                        request_fields=('id', 'act', 'purpose', 'person'))
    policy = replace(route.policy, fraction=fraction)
    ordered = routing[0] if routing else prioritize(query, nodes)
    node_by_id = {n['id']: n for n in nodes}
    with sessions.begin() as session:
        dataset = session.scalars(select(Dataset)).first()
        if not dataset:
            raise LookupError('dados_nao_carregados')
        snapshot = dict(parameters=dict(act=query.act, purpose=query.purpose,
                        region=query.region, year=query.year, has_token=query.token is not None, has_person=query.person is not None),
                        dataset_version=dataset.id, generated_batches=[b['batch_id'] for b in dataset.manifest.get('generated_batches', [])], prioritizer_version=routing[1]['version'] if routing else VERSION,
                        route_version=route.version, policy=asdict(policy),
                        budget=math.ceil(fraction * len(nodes)),
                        eligible=[n['id'] for n in nodes], ordered=ordered,
                        nodes=nodes, routing=routing[1] if routing else None,
                        priority_explanations=[dict(explain(query, node_by_id[node]), jev_score=routing[1].get('scores', {}).get(node) if routing else None) for node in ordered],
                        verifications=list(route.verifications))
        session.add(Execution(id=query.id, status='em_andamento', snapshot=snapshot))
    return nodes, ordered, route, policy


async def read_records(sessions, node, request):
    url = sessions.kw['bind'].url.set(drivername='postgresql')
    async with await psycopg.AsyncConnection.connect(
        url.render_as_string(hide_password=False), connect_timeout=3,
        options='-c statement_timeout=3000') as connection:
        async with connection.cursor() as cursor:
            sql = 'SELECT id, act, token' + (', name, event_year, region' if request.person else '') + ' FROM synthetic_records WHERE node_id = %s AND act = %s'
            params = [node, request.act]
            if request.token is not None:
                sql += ' AND token = %s'
                params.append(request.token)
            await cursor.execute(sql + ' ORDER BY id', params)
            rows = await cursor.fetchall()
            if request.person is None:
                return tuple(Record(*row) for row in rows)
            candidates = []
            for rid, act, token, name, year, region in rows:
                comparison = compare(request.person, name, year, region)
                if comparison is not None:
                    candidates.append(Record(rid, act, token, comparison))
            return tuple(sorted(candidates, key=lambda r: (tuple(-v for v in r.comparison), r.id)))


class StoredNodes:
    def __init__(self, sessions, nodes):
        self.sessions = sessions
        self.nodes = {n['id']: n for n in nodes}

    async def __call__(self, node, request):
        metadata = self.nodes[node]
        await asyncio.sleep(metadata['delay_ms'] / 1000)
        if metadata['behavior'] in {'indisponivel', 'erro'}:
            return Response(metadata['behavior'])
        records = await read_records(self.sessions, node, request)
        if metadata['behavior'] == 'parcial':
            return Response('parcial', records[:1])
        return Response('candidatos' if records else 'sem_resultado', records)


def finish(sessions, query_id, result):
    with sessions.begin() as session:
        row = session.get(Execution, query_id)
        row.status = 'concluida'
        row.finished_at = now()
        row.result = result
        session.add_all(AuditEvent(execution_id=query_id, sequence=i, data=e)
                        for i, e in enumerate(result['events']))
        session.flush()
        return envelope(row)


async def execute(sessions, query, fraction, allowed=None, owner=None):
    began = time.perf_counter()
    metadata = [n for n in await asyncio.to_thread(list_nodes, sessions) if n['enabled'] and (allowed is None or n['region'] in allowed)]
    routing = await order_nodes(query, metadata, fraction=fraction)
    nodes, ordered, route, policy = await asyncio.to_thread(prepare, sessions, query, fraction, routing, metadata)
    with sessions.begin() as session:
        row = session.get(Execution, query.id)
        row.snapshot = dict(row.snapshot, owner=owner)
    try:
        result = await run_route(query, [n['id'] for n in nodes], ordered,
                                 StoredNodes(sessions, nodes), route=route, policy=policy, model_version=routing[1]['model'])
        if query.person:
            result.candidates.sort(key=lambda r: (tuple(-v for v in r.comparison), r.id))
        data = public_result(result)
        data['metrics']['inference_ms'] = routing[1]['elapsed_ms']
        data['metrics']['execution_ms'] = (time.perf_counter() - began) * 1000
    except asyncio.CancelledError:
        raise
    except Exception:
        data = dict(state='inconclusivo', reason='erro_de_execucao', confirmed=[],
                    candidates=[], contacted=[], metrics=None, metrics_complete=False,
                    events=[dict(type='termination', state='inconclusivo', reason='erro_de_execucao')])
    envelope_data = await asyncio.to_thread(finish, sessions, query.id, data)
    return envelope_data
