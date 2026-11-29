import tempfile
import unittest
from pathlib import Path
from ref05.benchmark import summarize, write_case_report, validate_batch


class BenchmarkTests(unittest.TestCase):
    def test_batch_validation_uses_manifest_count(self):
        manifest=dict(records=2,batch_id='abc')
        records=[dict(id='FAKE-abc-01'),dict(id='FAKE-abc-02'),dict(id='OTHER')]
        self.assertEqual(validate_batch(records,manifest),2)
        with self.assertRaises(RuntimeError):
            validate_batch(records[:1],manifest)
        with self.assertRaises(ValueError):
            validate_batch(records,dict(manifest,records=True))

    def test_nearest_rank_and_expected_timeout(self):
        rows=[dict(http_ms=t,expected_ok=True,reason='prazo_global_esgotado' if t==100 else 'ok') for t in (1,2,3,100)]
        stats=summarize(rows)
        self.assertEqual(stats['median_ms'],2.5)
        self.assertEqual(stats['p95_ms'],100)
        self.assertEqual(stats['failures'],0)
        self.assertEqual(stats['timeouts'],1)

    def test_report_keeps_acts_and_budgets_separate(self):
        rows=[dict(case='ausente',act=act,budget=budget,http_status=201,http_ms=5,expected_ok=True,reason='orcamento_esgotado')
              for act,budget in [('nascimento',.25),('casamento',.25),('nascimento',1.)]]
        with tempfile.TemporaryDirectory() as d:
            write_case_report(rows,Path(d))
            report=(Path(d)/'benchmark_casos.md').read_text()
            self.assertEqual(report.count('| ausente |'),3)
