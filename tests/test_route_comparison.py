import unittest
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from collections import defaultdict
from ref05.route_comparison import (Case, build_cases, shuffled_order, response_fixture,
                                    paired_bootstrap, aggregate, evaluate, replay_cases, ACTS, SCENARIOS)
from ref05.search import Person
from ref05.matching import normalize, compare


def fixtures():
    rows=[]
    for act in ACTS:
        for i in range(70):
            rows.append(dict(id=f'FAKE-{act}-{i:03}',act=act,node_id=f'N-{i%3}',
                token=f'T-{act}-{i}',name=f'Pessoa {i//2} Teste',
                event_year=None if i>=50 else 2000+i%27,
                region=None if i>=50 else f'R{i%6+1}'))
    return rows


class RouteComparisonTests(unittest.TestCase):
    def test_reserved_unique_and_reproducible_targets(self):
        records=fixtures();excluded={r['id'] for r in records[:5]}
        one=build_cases(records,excluded,per_cell=2,seed=99)
        self.assertEqual(one,build_cases(records,excluded,per_cell=2,seed=99))
        self.assertEqual(len(one),len(ACTS)*len(SCENARIOS)*2)
        ids={c.target['id'] for c in one}
        self.assertEqual(len(ids),len(one))
        self.assertFalse(ids & excluded)
        for c in one:
            if c.scenario=='erro_digitacao':
                self.assertIsNone(compare(c.person,c.target['name'],c.target['event_year'],c.target['region']))
            else:
                self.assertIsNotNone(compare(c.person,c.target['name'],c.target['event_year'],c.target['region']))
            if c.scenario=='regiao_incorreta':self.assertNotEqual(c.person.region,c.target['region'])
            if c.scenario=='ano_incorreto':self.assertNotEqual(c.person.year,c.target['event_year'])

    def test_response_fixture_matches_production_without_truth_leak(self):
        records=fixtures();prepared=defaultdict(list)
        for row in records:prepared[row['act']].append((row,normalize(row['name'])))
        target=records[0]
        person=Person('pessoa 1',2001,'R1')
        case=Case('C1','nome_parcial',target,person)
        responses=response_fixture(case,prepared)
        found={r.id for response in responses.values() for r in response.records}
        truth={r['id'] for r in records if r['act']==target['act'] and compare(person,r['name'],r['event_year'],r['region']) is not None}
        self.assertEqual(found,truth)
        altered=Case('C1','nome_parcial',dict(target,id='FORGED-TARGET'),person)
        self.assertEqual(responses,response_fixture(altered,prepared))

    def test_random_orders_are_permutations_and_repeatable(self):
        nodes=[dict(id=f'N{i}') for i in range(60)]
        a=shuffled_order(nodes,'C1',0,1)
        self.assertEqual(a,shuffled_order(nodes,'C1',0,1))
        self.assertEqual(set(a),{n['id'] for n in nodes})
        self.assertNotEqual(a,shuffled_order(nodes,'C1',1,1))

    def test_bootstrap_paired_strata(self):
        self.assertEqual(paired_bootstrap({'a':.5,'b':.5},{'a':'x','b':'y'},100),[.5,.5])
        values={'a':1,'b':-1,'c':0,'d':0};strata={'a':'x','b':'x','c':'y','d':'y'}
        self.assertEqual(paired_bootstrap(values,strata,100),paired_bootstrap(values,strata,100))

    def test_random_seeds_do_not_multiply_case_weight(self):
        rows=[]
        for case,hits in [('C1',[0,1,1,1]),('C2',[0,0,0,0])]:
            for hit in hits:
                rows.append(dict(case=case,strategy='random',budget=.25,scenario='dados_completos',
                    act='nascimento',recoverable=True,target_found=hit,top1=hit,top5=hit,
                    reciprocal_rank=hit,candidate_recall=hit,nodes=15,avoided_fraction=.75,
                    request_bytes=10,response_bytes=10,core_ms=1,mandatory_completion=0))
        collapsed,summary=aggregate(rows)
        self.assertEqual(len(collapsed),2)
        total=next(r for r in summary if r['scenario']=='todos')
        self.assertEqual(total['cases'],2)
        self.assertEqual(total['target_found'],.375)


class ComparisonCoreTests(unittest.IsolatedAsyncioTestCase):
    async def test_all_strategies_use_real_core_and_preserve_full_coverage(self):
        nodes=[dict(id=f'N-{i}',region=f'R{i+1}',acts=list(ACTS),year_start=2000,year_end=2026) for i in range(3)]
        with tempfile.TemporaryDirectory() as directory:
            args=SimpleNamespace(per_cell=1,sample_seed=123,order_seed=99,random_repeats=1,
                                 bootstrap_repeats=10,output=Path(directory))
            await evaluate(nodes,fixtures(),set(),args,{'records':210,'nodes':3})
            report=json.loads((Path(directory)/'comparacao.json').read_text())
            self.assertEqual(replay_cases(fixtures(),report),build_cases(fixtures(),set(),1,123))
            bad=json.loads(json.dumps(report))
            bad['cases'][0]['query_name_hash']='invalid'
            with self.assertRaises(ValueError):
                replay_cases(fixtures(),bad)
            missing_id=report['cases'][0]['target_id']
            with self.assertRaises(ValueError):
                replay_cases([r for r in fixtures() if r['id']!=missing_id],report)
            self.assertFalse(report['violations'])
            self.assertEqual(len(report['cases']),21)
            self.assertEqual(len(report['rows']),252)
            full=[r for r in report['summary'] if r['scenario']=='recuperaveis' and r['budget']==1]
            self.assertEqual(len(full),3)
            self.assertTrue(all(r['target_found']==1 for r in full))
            typo=[r for r in report['rows'] if r['scenario']=='erro_digitacao']
            self.assertTrue(all(not r['target_found'] and not r['recoverable'] for r in typo))
