import asyncio
import json
import os
import unittest
from unittest.mock import patch
import httpx
from ref05.api import Consultation
from ref05.jev import order_nodes
from ref05.matching import compare
from ref05.search import Person, Query, Record, Response, Policy, search
from ref05.service import public_result
from ref05.seed import generate

NODES = [dict(id=n, acts=['nascimento'], region=r, year_start=2000,
              year_end=2026, enabled=True) for n, r in [('A', 'R1'), ('B', 'R2')]]


class PersonTests(unittest.IsolatedAsyncioTestCase):
    def test_contract(self):
        base = dict(act='nascimento', purpose='localizar_nascimento_sintetico')
        self.assertEqual(Consultation(**base, person={'name': ' Ana '}).person.name, 'Ana')
        for extras in ({}, {'token': 'X', 'person': {'name': 'Ana'}},
                       {'person': {'name': ' '}}, {'person': {'name': 'A'}},
                       {'person': {'name': 'Ana', 'cpf': 'x'}},
                       {'person': {'name': 'Ana'}, 'year': 2000}):
            with self.subTest(extras=extras), self.assertRaises(ValueError):
                Consultation(**base, **extras)

    def test_matching(self):
        person = Person(' JOAO  sintetico ', 2010, 'R1')
        self.assertEqual(compare(person, 'João Sintético', 2012, 'R1'), (1, -2, 1))
        self.assertEqual(compare(Person('ana 00'), 'Ana Sintético 00', None, None), (0, -10000, -1))
        self.assertIsNone(compare(person, 'Maria', 2010, 'R1'))
        self.assertIsNone(compare(person, None, None, None))
        self.assertEqual(generate(), generate())

    async def test_candidates_never_confirm_and_do_not_stop_expansion(self):
        query = Query('Q', 'nascimento', person=Person('Private Name'))
        async def consult(node, request):
            self.assertEqual(request.person, query.person)
            return Response('candidatos', (Record(node, 'nascimento', 'PRIVATE_TOKEN', (1, -2, 1)),))
        result = await search(query, ['A', 'B'], ['A', 'B'], consult,
                              Policy(fraction=1, batch_size=1))
        self.assertEqual(result.contacted, ['A', 'B'])
        self.assertEqual(result.state, 'inconclusivo')
        self.assertFalse(result.confirmed)
        self.assertEqual(result.reason, 'candidatos_nao_confirmados')
        serialized = json.dumps(public_result(result))
        self.assertNotIn('Private Name', serialized)
        self.assertNotIn('PRIVATE_TOKEN', serialized)
        self.assertIn('year_distance', serialized)

    async def test_no_candidate_is_not_absence(self):
        async def consult(*args):
            return Response('sem_resultado')
        result = await search(Query('Q', 'nascimento', person=Person('Ana')), ['A'], ['A'], consult, Policy(fraction=1))
        self.assertEqual((result.state, result.reason), ('inconclusivo', 'sem_candidatos_com_pistas'))

    async def test_routing_allowlist_ties_and_failures(self):
        query = Query('SECRET_UUID', 'nascimento', region='R1', year=2000, person=Person('SECRET_NAME'))
        captured = []
        def handler(request):
            captured.append(json.loads(request.content))
            return httpx.Response(200, json={'model':'jev-test', 'answers': {
                'A': {'type':'score', 'score':1}, 'B': {'type':'score', 'score':3}}})
        with patch.dict(os.environ, {'TYPESAFE_API_KEY':'SECRET_KEY'}):
            ordered, info = await order_nodes(query, NODES, provider='jev', transport=httpx.MockTransport(handler))
            self.assertEqual(ordered, ['B', 'A'])
            self.assertEqual(info['provider'], 'jev')
            text = json.dumps(captured)
            for secret in ('SECRET_UUID', 'SECRET_NAME', 'SECRET_KEY', 'enabled'):
                self.assertNotIn(secret, text)
            for response in ({'model':'x', 'answers':{}}, {'model':'x', 'answers':{
                    'A':{'type':'score','score':float('nan')}, 'B':{'type':'score','score':0}}}):
                def invalid(request):
                    if not response['answers']:
                        return httpx.Response(200, json=response)
                    return httpx.Response(200, content=json.dumps(response))
                order, info = await order_nodes(query, NODES, provider='jev', transport=httpx.MockTransport(invalid))
                self.assertEqual(order, ['A', 'B'])
                self.assertEqual(info['fallback_reason'], 'provider_or_contract_error')
            def timeout(request):
                raise httpx.ReadTimeout('SECRET_NAME')
            _, info = await order_nodes(query, NODES, provider='jev', transport=httpx.MockTransport(timeout))
            self.assertEqual(info['fallback_reason'], 'timeout')
            self.assertNotIn('SECRET_NAME', json.dumps(info))
            def ties(request):
                return httpx.Response(200, json={'model':'x', 'answers':{n: {'type':'score','score':1} for n in ('A','B')}})
            order, _ = await order_nodes(query, NODES, provider='jev', transport=httpx.MockTransport(ties))
            self.assertEqual(order, ['A','B'])
            _, info = await order_nodes(Query('Q', 'nascimento'), NODES, provider='jev')
            self.assertEqual(info['fallback_reason'], 'missing_routing_clues')
        with patch.dict(os.environ, {'TYPESAFE_API_KEY':''}):
            _, info = await order_nodes(query, NODES, provider='jev')
            self.assertEqual(info['fallback_reason'], 'missing_credentials')
