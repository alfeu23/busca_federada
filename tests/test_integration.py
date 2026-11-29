import json
import logging
import os
import unittest
from unittest.mock import patch
from uuid import uuid4
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.schema import CreateSchema, DropSchema
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import OperationalError
from ref05.api import create_app
from ref05.db import AuditEvent, Base, Dataset, Execution, Node, SyntheticRecord, database
from ref05.seed import seed_database, demonstration_cases, generate_legacy
from ref05.prioritizer import prioritize
from ref05.search import Query


class PrioritizerTests(unittest.TestCase):
    def test_metadata_order_and_no_exclusion(self):
        nodes = [dict(id='B', acts=['obito'], region='R1', year_start=1900, year_end=2026),
                 dict(id='A', acts=['nascimento'], region='R2', year_start=1900, year_end=2026)]
        self.assertEqual(prioritize(Query('Q', 'nascimento', region='R1'), nodes), ['A','B'])
        self.assertEqual(prioritize(Query('Q', 'obito'), nodes), ['B','A'])


@unittest.skipUnless(os.environ.get('TEST_DATABASE_URL'), 'Configure TEST_DATABASE_URL em banco migrado isolado')
class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.url = os.environ['TEST_DATABASE_URL']
        cls.engine, cls.sessions = database(cls.url)
        seed_database(cls.sessions)

    @classmethod
    def tearDownClass(cls):
        cls.engine.dispose()

    def payload(self, **changes):
        body = dict(act='nascimento', purpose='localizar_nascimento_sintetico', token='SYN-0000')
        body.update(changes)
        return body

    def test_legacy_upgrade_preserves_history_and_node_settings(self):
        schema = 'test_demo_' + uuid4().hex
        with self.engine.begin() as connection:
            connection.execute(CreateSchema(schema))
        scoped = self.engine.execution_options(schema_translate_map={None: schema})
        sessions = sessionmaker(scoped)
        try:
            Base.metadata.create_all(scoped)
            nodes, records = generate_legacy()
            history_id = str(uuid4())
            with sessions.begin() as session:
                nodes[0]['behavior'] = 'indisponivel'
                session.add_all(Node(id=n['id'], metadata_json=n) for n in nodes)
                session.flush()
                session.add_all(SyntheticRecord(**r) for r in records)
                session.add(Dataset(id='synthetic-v2-seed-42', manifest={'nodes':30, 'records':900}))
                session.add(Execution(id=history_id, status='concluida',
                    snapshot={'dataset_version':'synthetic-v2-seed-42'}, result={'state':'encontrado'}))
            manifest = seed_database(sessions)
            self.assertEqual(seed_database(sessions), manifest)
            with sessions() as session:
                self.assertEqual(session.scalar(select(func.count()).select_from(Node)), 60)
                self.assertEqual(session.scalar(select(func.count()).select_from(SyntheticRecord)), 1809)
                self.assertEqual(session.get(Node, 'N-00').metadata_json['behavior'], 'indisponivel')
                self.assertEqual(session.get(Execution, history_id).snapshot['dataset_version'], 'synthetic-v2-seed-42')
                self.assertEqual(session.get(Execution, history_id).result, {'state':'encontrado'})
                for record in records:
                    saved = session.get(SyntheticRecord, record['id'])
                    self.assertEqual((saved.node_id, saved.token), (record['node_id'], record['token']))
        finally:
            with self.engine.begin() as connection:
                connection.execute(DropSchema(schema, cascade=True))

    def test_demonstration_tokens_and_budget_boundary(self):
        with TestClient(create_app(self.url)) as client:
            self.assertEqual(client.get('/demonstracoes.json').json(), demonstration_cases())
            for index, case in enumerate(demonstration_cases(), 1):
                with self.subTest(token=case['token']):
                    response = client.post('/consultas', json=self.payload(
                        act=case['act'], purpose=f"localizar_{case['act']}_sintetico",
                        token=case['token'], budget_fraction=case['budget_fraction']))
                    self.assertEqual(response.status_code, 201)
                    result = response.json()['result']
                    self.assertEqual(result['state'], 'encontrado')
                    self.assertEqual(result['confirmed_sources'][f'DEMO-REC-{index:02}'], [case['node_id']])
                    self.assertEqual(result['metrics']['expansions'], case['expected_round'] - 1)
                    self.assertNotIn(case['token'], response.text)
            late = client.post('/consultas', json=self.payload(token='DEMO-NASC-003', budget_fraction=0.5)).json()
            self.assertEqual(late['result']['reason'], 'orcamento_esgotado')

    def test_person_candidates_persist_without_names(self):
        from ref05.db import AuditEvent
        with TestClient(create_app(self.url)) as client:
            body = dict(act='nascimento', purpose='localizar_nascimento_sintetico',
                        person=dict(name='ANA SINTETICO 00', year=2000, region='R1'), budget_fraction=1)
            response = client.post('/consultas', json=body)
            self.assertEqual(response.status_code, 201, response.text)
            data = response.json()
            result = data['result']
            self.assertEqual(result['state'], 'inconclusivo')
            self.assertFalse(result['confirmed'])
            self.assertIn('REC-0000', [r['id'] for r in result['candidates']])
            self.assertEqual(len(result['contacted']), 60)
            self.assertEqual(client.get('/consultas/' + data['id']).json(), data)
            self.assertNotIn('ANA SINTETICO', response.text)
            self.assertNotIn('SYN-0000', response.text)
            with self.sessions() as session:
                events = [e.data for e in session.scalars(select(AuditEvent).where(AuditEvent.execution_id == data['id']))]
                self.assertNotIn('ANA SINTETICO', json.dumps(events))
            for bad in ({'name':' '}, {'name':'Ana','year':True}, {'name':'Ana','cpf':'SECRET'}):
                rejected = client.post('/consultas', json=dict(body, person=bad))
                self.assertEqual(rejected.status_code, 422)
                self.assertNotIn('SECRET', rejected.text)
            absent = client.post('/consultas', json=dict(body, person={'name':'Pessoa Inexistente'})).json()
            self.assertEqual(absent['result']['reason'], 'sem_candidatos_com_pistas')

    def test_seed_idempotent(self):
        seed_database(self.sessions)
        with self.sessions() as s:
            self.assertEqual(s.scalar(select(func.count()).select_from(Node)), 60)
            self.assertEqual(s.scalar(select(func.count()).select_from(SyntheticRecord)), 1809)
        with self.assertRaises(ValueError):
            seed_database(self.sessions, 73)

    def test_three_states_restart_and_redaction(self):
        with TestClient(create_app(self.url)) as client:
            self.assertEqual(client.get('/').status_code, 200)
            self.assertEqual(len(client.get('/nos').json()), 60)
            response = client.post('/consultas', json=self.payload())
            self.assertEqual(response.status_code, 201, response.text)
            found = response.json()
            self.assertEqual(found['result']['state'], 'encontrado')
            self.assertNotIn('SYN-0000', response.text)
            self.assertEqual(found['result']['confirmed'][0]['id'], 'REC-0000')
            for fraction, state in ((.25,'inconclusivo'), (1.0,'nao_encontrado_no_escopo')):
                data = client.post('/consultas', json=self.payload(token='ABSENT', budget_fraction=fraction)).json()
                self.assertEqual(data['result']['state'], state)
                self.assertLessEqual(len(data['result']['contacted']), data['snapshot']['budget'])
            absent_token = client.post('/consultas', json=self.payload(token=None, budget_fraction=1.0))
            self.assertEqual(absent_token.status_code, 422)
            self.assertEqual(absent_token.json()['fields'], ['token'])
        with TestClient(create_app(self.url)) as restarted:
            self.assertEqual(restarted.get('/consultas/'+found['id']).json(), found)
        with self.sessions() as s:
            events = [e.data for e in s.scalars(select(AuditEvent).where(AuditEvent.execution_id == found['id']).order_by(AuditEvent.sequence))]
            self.assertEqual(events, found['result']['events'])
            self.assertNotIn('SYN-0000', json.dumps(events))

    def test_validation_not_found_and_safe_errors(self):
        with TestClient(create_app(self.url)) as client:
            for changes in (dict(act='outro'), dict(purpose='SEGREDO'), dict(token='  '),
                            dict(token={'SEGREDO':1}), dict(budget_fraction=1.5),
                            dict(year=True), dict(region='R9'), {'SEGREDO':'SEGREDO'}):
                response = client.post('/consultas', json=self.payload(**changes))
                self.assertEqual(response.status_code, 422, response.text)
                self.assertNotIn('SEGREDO', response.text)
            self.assertEqual(client.get('/consultas/'+str(uuid4())).status_code, 404)
            self.assertEqual(client.get('/consultas/invalido').status_code, 422)
            with patch('ref05.api.list_nodes', side_effect=OperationalError('SEGREDO',{},Exception('SEGREDO'))):
                response = client.get('/nos')
                self.assertEqual(response.status_code, 503)
                self.assertNotIn('SEGREDO', response.text)
            with self.assertNoLogs('uvicorn.error', logging.ERROR):
                with patch('ref05.api.list_nodes', side_effect=RuntimeError('SEGREDO')):
                    response = client.get('/nos')
                    self.assertEqual(response.status_code, 500)
                    self.assertNotIn('SEGREDO', response.text)

    def test_all_act_routes(self):
        with TestClient(create_app(self.url)) as client:
            for act, token in [('casamento', 'SYN-0001'), ('obito', 'SYN-0002')]:
                data = client.post('/consultas', json=self.payload(
                    act=act, purpose=f'localizar_{act}_sintetico', token=token,
                    budget_fraction=1.0)).json()
                self.assertEqual(data['result']['state'], 'encontrado')
                self.assertEqual(data['snapshot']['route_version'], f'ref05-{act}-v2')
                self.assertEqual(len(data['snapshot']['priority_explanations']), 60)
                checks = {c['step']: c for c in data['result']['checklist']}
                self.assertEqual(checks[f'{act}_tipo_ato']['state'], 'concluida')
                if act == 'obito':
                    self.assertEqual(checks['obito_periodo']['state'], 'pendente')
                    self.assertFalse(data['result']['route_complete'])
                else:
                    self.assertEqual(checks['casamento_unicidade']['state'], 'concluida')
                self.assertEqual(client.get('/consultas/' + data['id']).json(), data)

    def test_timeout_is_inconclusive_and_no_token_in_logs(self):
        with self.sessions.begin() as s:
            node = s.get(Node, 'N-00')
            previous = node.metadata_json
            node.metadata_json = dict(previous, delay_ms=850)
        try:
            with TestClient(create_app(self.url)) as client:
                with self.assertLogs('httpx', logging.INFO) as captured:
                    response = client.post('/consultas', json=self.payload(
                        token='SEGREDO-NAO-LOGAR', budget_fraction=1.0))
                self.assertNotIn('SEGREDO-NAO-LOGAR', '\n'.join(captured.output))
                data = response.json()
                self.assertEqual(data['result']['reason'], 'nos_esgotados_com_falhas')
                self.assertTrue(any(e.get('state') == 'timeout' for e in data['result']['events']))
        finally:
            with self.sessions.begin() as s:
                s.get(Node, 'N-00').metadata_json = previous

    def test_interrupted_recovery(self):
        query_id = str(uuid4())
        with self.sessions.begin() as s:
            s.add(Execution(id=query_id, status='em_andamento', snapshot={}))
        with TestClient(create_app(self.url)) as client:
            result = client.get('/consultas/'+query_id).json()['result']
            self.assertEqual(result['reason'], 'execucao_interrompida')
            self.assertIsNone(result['metrics'])
        with TestClient(create_app(self.url)) as client:
            self.assertEqual(client.get('/consultas/'+query_id).json()['result'], result)

    def test_node_failure_prevents_negative(self):
        with self.sessions.begin() as s:
            node = s.get(Node, 'N-00')
            previous = node.metadata_json
            node.metadata_json = dict(previous, behavior='indisponivel')
        try:
            with TestClient(create_app(self.url)) as client:
                data = client.post('/consultas', json=self.payload(token='ABSENT', budget_fraction=1.0)).json()
                self.assertEqual(data['result']['reason'], 'nos_esgotados_com_falhas')
        finally:
            with self.sessions.begin() as s:
                s.get(Node, 'N-00').metadata_json = previous
