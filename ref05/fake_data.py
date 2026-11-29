from .places import CITIES
"""Generate offline Brazilian synthetic records and optional additive database loads."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import random

from faker import Faker, VERSION as FAKER_VERSION

from .matching import compare, normalize
from .search import Person


def generate_fake_data(records=10000, nodes=60, seed=1234,
                       missing_rate=.1, homonym_rate=.15):
    if type(records) is not int or records < 1:
        raise ValueError('records must be a positive integer')
    if type(nodes) is not int or not 1 <= nodes <= 10000:
        raise ValueError('nodes must be between 1 and 10000')
    if type(seed) is not int:
        raise ValueError('seed must be an integer')
    for rate in (missing_rate, homonym_rate):
        if type(rate) not in (int, float) or not math.isfinite(rate) or not 0 <= rate <= 1:
            raise ValueError('rates must be finite numbers between 0 and 1')
    config = dict(generator='fake-person-v1', faker_version=FAKER_VERSION,
                  locale='pt_BR', seed=seed, records=records, nodes=nodes,
                  missing_rate=float(missing_rate), homonym_rate=float(homonym_rate))
    batch = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:16]
    rng = random.Random(seed)
    fake = Faker('pt_BR')
    fake.seed_instance(seed)
    acts = ('nascimento', 'casamento', 'obito')
    catalog = [dict(id=f'N-{i:02}', acts=list(acts), region=CITIES[i % 6],
                    year_start=1900 + i % 3 * 30, year_end=2026,
                    enabled=True, behavior='normal', delay_ms=2) for i in range(nodes)]
    data, names = [], []
    for i in range(records):
        name = rng.choice(names) if names and rng.random() < homonym_rate else f'{fake.first_name()} {fake.last_name()} {fake.last_name()}'
        names.append(name)
        node = catalog[min(rng.randrange(nodes), rng.randrange(nodes))]
        row = dict(id=f'FAKE-{batch}-{i:08}', token=f'FAKE-TOKEN-{batch}-{i:08}',
                   node_id=node['id'], act=acts[i % 3], name=name,
                   event_year=rng.randint(2000, 2026), region=node['region'])
        for field in ('name', 'event_year', 'region'):
            if rng.random() < missing_rate:
                row[field] = None
        data.append(row)
    examples = []
    for i, target in enumerate(r for r in data if r['name'] is not None):
        if i >= 20:
            break
        kind = ('full_name', 'partial_name', 'accents_and_case', 'missing_clues', 'conflicting_clues')[i % 5]
        person = dict(name=target['name'], year=target['event_year'], region=target['region'])
        if kind == 'partial_name':
            person['name'] = target['name'].split()[0]
        elif kind == 'accents_and_case':
            person['name'] = normalize(target['name']).upper()
        elif kind == 'missing_clues':
            person.update(year=None, region=None)
        elif kind == 'conflicting_clues':
            person.update(year=2000 if target['event_year'] != 2000 else 2026,
                          region=CITIES[5] if target['region'] != CITIES[5] else CITIES[0])
        examples.append(dict(scenario=kind, target_id=target['id'], request=dict(
            act=target['act'], purpose=f"localizar_{target['act']}_sintetico",
            person=person, budget_fraction=1)))
    examples.append(dict(scenario='absent', target_id=None, request=dict(act='nascimento',
        purpose='localizar_nascimento_sintetico', person=dict(name='ZZZ_INEXISTENTE_SYNTHETIC'), budget_fraction=1)))
    for example in examples:
        request = example['request']
        person = Person(**request['person'])
        matches = [(r, compare(person, r['name'], r['event_year'], r['region']))
                   for r in data if r['act'] == request['act']]
        matches = [(r, score) for r, score in matches if score is not None]
        matches.sort(key=lambda pair: (tuple(-v for v in pair[1]), pair[0]['id']))
        example['expected_candidate_ids'] = [r['id'] for r, _ in matches]
    manifest = dict(config, batch_id=batch, synthetic=True,
        acts=dict(Counter(r['act'] for r in data)),
        missing_fields={k: sum(r[k] is None for r in data) for k in ('name', 'event_year', 'region')},
        expected_candidates_scope='This generated batch only; all nodes healthy and fully searched.')
    return dict(manifest=manifest, nodes=catalog, records=data, examples=examples)


def load_database(sessions, bundle):
    """Transactionally append this generated batch; identical repeats are no-ops."""
    from sqlalchemy import func, insert, select
    from .db import Dataset, Node, SyntheticRecord
    with sessions.begin() as session:
        dataset = session.scalars(select(Dataset).with_for_update()).first()
        if dataset is None or dataset.manifest.get('synthetic') is not True:
            raise ValueError('Initialize a synthetic database with ref05.seed first')
        for node in bundle['nodes']:
            if session.get(Node, node['id']) is None:
                session.add(Node(id=node['id'], metadata_json=node))
        session.flush()
        added = 0
        for offset in range(0, len(bundle['records']), 1000):
            chunk = bundle['records'][offset:offset + 1000]
            existing = {r.id: r for r in session.scalars(select(SyntheticRecord).where(
                SyntheticRecord.id.in_([r['id'] for r in chunk])))}
            new = []
            for record in chunk:
                saved = existing.get(record['id'])
                if saved is None:
                    new.append(record)
                elif any(getattr(saved, k) != v for k, v in record.items()):
                    raise ValueError('Synthetic batch conflicts with existing data; nothing was committed')
            if new:
                session.execute(insert(SyntheticRecord), new, execution_options={'render_nulls': True})
                added += len(new)
        manifest = dict(dataset.manifest)
        batches = {b['batch_id']: b for b in manifest.get('generated_batches', [])}
        batches[bundle['manifest']['batch_id']] = bundle['manifest']
        manifest.update(generated_batches=list(batches.values()),
                        records=session.scalar(select(func.count()).select_from(SyntheticRecord)),
                        nodes=session.scalar(select(func.count()).select_from(Node)))
        dataset.manifest = manifest
    return added


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--records', type=int, default=10000)
    parser.add_argument('--nodes', type=int, default=60)
    parser.add_argument('--seed', type=int, default=1234)
    parser.add_argument('--missing-rate', type=float, default=.1)
    parser.add_argument('--homonym-rate', type=float, default=.15)
    parser.add_argument('--output', type=Path, default=Path('output/fake_people.json'))
    parser.add_argument('--load-db', action='store_true', help='Append to the synthetic DATABASE_URL database')
    args = parser.parse_args()
    try:
        bundle = generate_fake_data(args.records, args.nodes, args.seed, args.missing_rate, args.homonym_rate)
    except ValueError as exc:
        parser.error(str(exc))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with args.output.open('x', encoding='utf-8') as stream:
            json.dump(bundle, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
    except FileExistsError:
        try:
            identical = json.loads(args.output.read_text(encoding='utf-8')) == bundle
        except (ValueError, UnicodeError):
            identical = False
        if not identical:
            parser.error('Output already exists with different contents; choose another --output')
    print(f"Wrote {len(bundle['records'])} synthetic records and {len(bundle['examples'])} examples to {args.output}")
    if args.load_db:
        from .db import database
        import os
        url = os.environ.get('DATABASE_URL')
        if not url and os.environ.get('POSTGRES_PASSWORD'):
            from sqlalchemy import URL
            url = URL.create('postgresql+psycopg',
                username=os.environ.get('POSTGRES_USER', 'ref05'),
                password=os.environ['POSTGRES_PASSWORD'],
                host=os.environ.get('POSTGRES_HOST', 'db'), port=5432,
                database=os.environ.get('POSTGRES_DB', 'ref05')).render_as_string(hide_password=False)
        engine, sessions = database(url)
        try:
            print(f'Added {load_database(sessions, bundle)} records to the synthetic database')
        finally:
            engine.dispose()


if __name__ == '__main__':
    main()
