from .places import CITIES
"""Carga idempotente: python -m ref05.seed --seed 42."""
import argparse
import json
from pathlib import Path
import random
from sqlalchemy import select
from .db import Dataset, Node, SyntheticRecord, database

ACTS = ('nascimento', 'casamento', 'obito')


def generate_legacy(seed=42):
    rng = random.Random(seed)
    nodes = [dict(id=f'N-{i:02}', acts=list(ACTS), region=CITIES[i % 6],
                  year_start=1900 + (i % 3) * 30, year_end=2026,
                  enabled=True, behavior='normal', delay_ms=2) for i in range(30)]
    records = []
    for i in range(900):
        node = rng.choices(nodes, weights=[30 - j for j in range(30)])[0]
        records.append(dict(id=f'REC-{i:04}', node_id=node['id'], act=ACTS[i % 3],
                            token=f'SYN-{i:04}'))
    records[0]['node_id'] = 'N-00'
    return nodes, records


def demonstration_cases():
    return json.loads(Path(__file__).with_name('static').joinpath('demonstracoes.json').read_text())


def generate(seed=42):
    nodes, records = generate_legacy(seed)
    nodes += [dict(id=f'N-{i:02}', acts=list(ACTS), region=CITIES[i % 6],
                   year_start=1900 + (i % 3) * 30, year_end=2026,
                   enabled=True, behavior='normal', delay_ms=2) for i in range(30, 60)]
    rng = random.Random(seed + 1000)
    for i in range(900, 1800):
        node = rng.choices(nodes[30:], weights=list(range(30, 0, -1)))[0]
        records.append(dict(id=f'REC-{i:04}', node_id=node['id'], act=ACTS[i % 3],
                            token=f'SYN-{i:04}'))
    for index, case in enumerate(demonstration_cases(), 1):
        records.append(dict(id=f'DEMO-REC-{index:02}', node_id=case['node_id'],
                            act=case['act'], token=case['token']))
    for i, record in enumerate(records):
        record.update(name=f'{("Ana", "João", "Maria", "José")[i % 4]} Sintético {i % 100:02}',
                      event_year=2000 + i % 27, region=CITIES[i % 6])
    return nodes, records


def seed_database(sessions, seed=42):
    version = f'synthetic-v4-seed-{seed}'
    legacy_version = f'synthetic-v2-seed-{seed}'
    with sessions.begin() as session:
        existing = session.scalars(select(Dataset)).first()
        if existing:
            if existing.id == version:
                return existing.manifest
            if existing.id not in (legacy_version, f'synthetic-v3-seed-{seed}'):
                raise ValueError('Banco já possui outra semente; use um banco vazio para outra carga.')
        nodes, records = generate(seed)
        for node in nodes:
            if session.get(Node, node['id']) is None:
                session.add(Node(id=node['id'], metadata_json=node))
        session.flush()
        for record in records:
            saved = session.get(SyntheticRecord, record['id'])
            if saved is None:
                session.add(SyntheticRecord(**record))
            elif any(getattr(saved, key) != record[key] for key in ('node_id', 'act', 'token')):
                raise ValueError('Conflito no cadastro sintético; a carga foi cancelada sem sobrescrever registros.')
            else:
                for key in ('name', 'event_year', 'region'):
                    if getattr(saved, key) is None:
                        setattr(saved, key, record[key])
        manifest = dict(version=version, seed=seed, nodes=len(nodes), records=len(records),
                        demonstration_tokens=len(demonstration_cases()), synthetic=True)
        if existing:
            existing.id = version
            existing.manifest = manifest
        else:
            session.add(Dataset(id=version, manifest=manifest))
        return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    engine, sessions = database()
    try:
        print(seed_database(sessions, args.seed))
    finally:
        engine.dispose()
