"""Regressão das rotas v2 e dos limites de evidência sintética."""
import json
import tempfile
import unittest
from pathlib import Path
from ref05.routes import CATALOG, load_route, run_route
from ref05.search import Person, Query, Record, Response
from ref05.prioritizer import explain


class PresentationTests(unittest.IsolatedAsyncioTestCase):
    async def test_reproducible_presentation(self):
        from ref05.presentation import demonstrate
        cases = {c['scenario']: c for c in await demonstrate()}
        expanded = cases['falha_e_expansao']['summary']
        self.assertEqual((expanded['state'], expanded['nodes'], expanded['expansions']), ('encontrado', 6, 1))
        self.assertEqual(cases['limite_de_orcamento']['summary']['reason'], 'orcamento_esgotado')
        self.assertFalse(cases['obito_com_pendencia']['summary']['route_complete'])
        self.assertNotIn('TOKEN-DEMO', json.dumps(cases))

    async def run_case(self, act, records, *, year=None, region=None, person=False):
        route = load_route(act, CATALOG / 'apresentacao')
        query = Query('Q', act, None if person else 'T', route.purpose,
                      region, year, Person('Nome privado', year, region) if person else None)
        async def consult(node, request):
            return Response('candidatos' if records else 'sem_resultado', tuple(records))
        return await run_route(query, ['A'], ['A'], consult, route=route)

    async def test_distinct_routes_and_legacy_preserved(self):
        routes = [load_route(a, CATALOG / 'apresentacao') for a in ('nascimento','casamento','obito')]
        self.assertEqual(len({tuple(c['id'] for c in r.verifications) for r in routes}), 3)
        self.assertFalse(load_route('nascimento').verifications)
        result = await self.run_case('nascimento', [Record('R', 'nascimento', 'T')])
        self.assertTrue(result.route_complete)
        self.assertEqual(result.checklist[-1]['state'], 'nao_executada')

    async def test_death_found_does_not_hide_missing_temporal_evidence(self):
        result = await self.run_case('obito', [Record('R', 'obito', 'T')], year=2010)
        self.assertEqual(result.state, 'encontrado')
        self.assertFalse(result.route_complete)
        self.assertEqual(result.checklist[-2]['state'], 'pendente')

    async def test_marriage_ambiguity(self):
        result = await self.run_case('casamento', [Record('R1','casamento','X'), Record('R2','casamento','Y')], person=True)
        check = next(c for c in result.checklist if c['step'] == 'casamento_unicidade')
        self.assertEqual(check['state'], 'pendente')
        self.assertFalse(result.route_complete)

    async def test_person_temporal_and_region_divergence_and_privacy(self):
        for comparison, expected in [((1,0,1), 'concluida'), ((1,-2,0),'divergente'), ((1,-10000,-1),'pendente')]:
            with self.subTest(comparison=comparison):
                result = await self.run_case('nascimento', [Record('R','nascimento','PRIVATE',comparison)], year=2010, region='R1', person=True)
                self.assertEqual(result.checklist[-2]['state'], expected)
                self.assertEqual(result.checklist[-1]['state'], expected)
                self.assertEqual(result.checklist[-1]['sources'], ['A'])
                self.assertFalse(result.route_complete)
                self.assertNotIn('Nome privado', json.dumps(result.checklist))
                self.assertNotIn('PRIVATE', json.dumps(result.checklist))

    def test_invalid_rules_rejected(self):
        original = json.loads((CATALOG/'apresentacao'/'nascimento.json').read_text())
        for field, value in [('rule','send_all_records'), ('required','true'), ('condition','unknown')]:
            data=json.loads(json.dumps(original)); data['verifications'][0][field]=value
            with tempfile.TemporaryDirectory() as directory:
                path=Path(directory); (path/'nascimento.json').write_text(json.dumps(data))
                with self.assertRaises(ValueError): load_route('nascimento', path)

    def test_priority_explanations_do_not_expose_clues(self):
        item=explain(Query('Q','nascimento',region='R1',year=2008), dict(id='A',acts=['nascimento'],region='R1',year_start=2000,year_end=2020))
        self.assertEqual(item['reasons'], ['Ato coberto','Região compatível','Período compatível'])
        self.assertNotIn('2008',json.dumps(item))
