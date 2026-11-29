"""HTTP contract validation without an active database."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from fastapi.testclient import TestClient

from ref05.api import create_app


class InputContractTests(unittest.TestCase):
    def setUp(self):
        recovery = patch('ref05.api.recover')
        recovery.start()
        self.addCleanup(recovery.stop)
        principal = patch('ref05.auth.principal', return_value=SimpleNamespace(username='admin', admin=1))
        principal.start()
        self.addCleanup(principal.stop)
        self.client = TestClient(create_app('postgresql+psycopg://localhost:1/unused'))
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.body = dict(act='nascimento', person={'name':'Ana Sintético'})
        self.client.headers['X-Requested-With'] = 'BuscaFederada'


    def test_person_required_and_token_rejected(self):
        payloads = [{'act':'nascimento'}, dict(self.body, token='SEGREDO'), dict(self.body, person=None), dict(self.body, person={'name':' '})]
        with patch('ref05.api.execute') as execute:
            for payload in payloads:
                response = self.client.post('/consultas', json=payload)
                self.assertEqual(response.status_code, 422)
                self.assertNotIn('SEGREDO', response.text)
            execute.assert_not_called()

    def test_optional_year_accepts_omission_null_and_bounds(self):
        payloads = [self.body] + [dict(self.body, person=dict(self.body['person'], year=year)) for year in (None, 2000, 2013, 2026)]
        with patch('ref05.api.execute', return_value={}) as execute:
            for payload in payloads:
                with self.subTest(year=payload['person'].get('year')):
                    response = self.client.post('/consultas', json=payload)
                    self.assertEqual(response.status_code, 201, response.text)
                    query = execute.call_args.args[1]
                    self.assertEqual(query.year, payload['person'].get('year'))
                    self.assertIsNone(query.token)
                    self.assertIsNotNone(query.person)

    def test_invalid_year_rejected_before_search(self):
        with patch('ref05.api.execute') as execute:
            for year in (1999, 2027, True, 2000.5, '2000', '', {'SEGREDO': 1}):
                with self.subTest(year=year):
                    response = self.client.post('/consultas', json=dict(self.body, person=dict(self.body['person'], year=year)))
                    self.assertEqual(response.status_code, 422)
                    self.assertEqual(response.json()['fields'], ['year'])
                    self.assertIn('2000', response.json()['message'])
                    self.assertIn('2026', response.json()['message'])
                    self.assertNotIn('SEGREDO', response.text)
            execute.assert_not_called()
