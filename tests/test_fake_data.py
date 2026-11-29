import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ref05.fake_data import generate_fake_data, load_database, main
from ref05.matching import compare
from ref05.search import Person


class FakeDataTests(unittest.TestCase):
    def test_reproducible_schema_and_examples(self):
        bundle = generate_fake_data(records=200, nodes=7, seed=5)
        self.assertEqual(bundle, generate_fake_data(records=200, nodes=7, seed=5))
        other = generate_fake_data(records=200, nodes=7, seed=6)
        self.assertNotEqual(bundle['manifest']['batch_id'], other['manifest']['batch_id'])
        self.assertEqual(len({r['id'] for r in bundle['records']}), 200)
        self.assertEqual(len({r['token'] for r in bundle['records']}), 200)
        node_ids = {n['id'] for n in bundle['nodes']}
        for record in bundle['records']:
            self.assertIn(record['node_id'], node_ids)
            self.assertEqual(set(record), {'id', 'token', 'node_id', 'act', 'name', 'event_year', 'region'})
            self.assertTrue(record['event_year'] is None or 2000 <= record['event_year'] <= 2026)
        for example in bundle['examples']:
            request = example['request']
            person = Person(**request['person'])
            expected = {r['id'] for r in bundle['records'] if r['act'] == request['act'] and compare(
                person, r['name'], r['event_year'], r['region']) is not None}
            self.assertEqual(set(example['expected_candidate_ids']), expected)
            if example['target_id']:
                self.assertIn(example['target_id'], expected)
        self.assertEqual(bundle['examples'][-1]['expected_candidate_ids'], [])

    def test_missing_and_homonym_extremes(self):
        missing = generate_fake_data(records=30, missing_rate=1)
        self.assertTrue(all(r['name'] is None and r['event_year'] is None and r['region'] is None for r in missing['records']))
        homonyms = generate_fake_data(records=30, missing_rate=0, homonym_rate=1)
        self.assertEqual(len({r['name'] for r in homonyms['records']}), 1)
        self.assertEqual(len(homonyms['examples'][0]['expected_candidate_ids']), 10)

    def test_invalid_options(self):
        for options in ({'records':0}, {'nodes':0}, {'records':True}, {'missing_rate':float('nan')},
                        {'homonym_rate':1.01}, {'missing_rate':-.1}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                generate_fake_data(**options)

    def test_cli_export_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'test.json'
            argv = ['fake_data', '--records', '12', '--output', str(output)]
            with patch('sys.argv', argv):
                main()
            self.assertEqual(len(json.loads(output.read_text())['records']), 12)
            with patch('sys.argv', argv):
                main()
            with patch('sys.argv', argv + ['--seed', '999']), self.assertRaises(SystemExit):
                main()


@unittest.skipUnless(os.environ.get('TEST_DATABASE_URL'), 'Requires isolated migrated PostgreSQL')
class FakeLoadTests(unittest.TestCase):
    def test_append_idempotency_and_conflict_rollback(self):
        from sqlalchemy import select
        from ref05.db import database, Dataset, Node, SyntheticRecord
        from ref05.seed import seed_database
        engine, sessions = database(os.environ['TEST_DATABASE_URL'])
        try:
            seed_database(sessions)
            bundle = generate_fake_data(records=31, nodes=61, seed=88001, missing_rate=.25)
            from uuid import uuid4
            from sqlalchemy.schema import CreateSchema, DropSchema
            from sqlalchemy.orm import sessionmaker
            from ref05.db import Base
            schema = 'fake_' + uuid4().hex
            with engine.begin() as connection:
                connection.execute(CreateSchema(schema))
            scoped = engine.execution_options(schema_translate_map={None:schema})
            isolated = sessionmaker(scoped)
            try:
                Base.metadata.create_all(scoped)
                with self.assertRaises(ValueError):
                    load_database(isolated, bundle)
                seed_database(isolated)
                with isolated.begin() as session:
                    node = session.get(Node, 'N-00')
                    node.metadata_json = dict(node.metadata_json, behavior='indisponivel')
                self.assertEqual(load_database(isolated, bundle), 31)
                self.assertEqual(load_database(isolated, bundle), 0)
                with isolated() as session:
                    self.assertEqual(session.scalars(select(Dataset)).first().manifest['records'], 1840)
                    first = bundle['records'][0]
                    self.assertEqual(session.get(SyntheticRecord, first['id']).name, first['name'])
                    self.assertIsNotNone(session.get(SyntheticRecord, 'REC-0000'))
                    self.assertIsNotNone(session.get(Node, 'N-60'))
                    self.assertEqual(session.get(Node, 'N-00').metadata_json['behavior'], 'indisponivel')
                bundle['records'][0]['name'] = 'changed'
                with self.assertRaises(ValueError):
                    load_database(isolated, bundle)
                with isolated() as session:
                    self.assertNotEqual(session.get(SyntheticRecord, bundle['records'][0]['id']).name, 'changed')
            finally:
                with engine.begin() as connection:
                    connection.execute(DropSchema(schema, cascade=True))
        finally:
            engine.dispose()
