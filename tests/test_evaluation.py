import unittest

from ref05.evaluation import cases, exhaustive_reference, measure, summarize
from ref05.routes import load_route, run_route


class EvaluationTests(unittest.IsolatedAsyncioTestCase):
    async def measure_case(self, scenario):
        case = next(c for c in cases("nascimento") if c.scenario == scenario)
        route = load_route("nascimento")
        reference, count, _ = await exhaustive_reference(case, route.policy)
        result = await run_route(case.query, list(case.nodes), list(case.nodes),
                                 case.consult, route=route)
        self.assertEqual(count, len(case.nodes))
        return measure(case, result, reference)

    async def test_reference_reaches_target_after_budget(self):
        row = await self.measure_case("alvo_apos_orcamento")
        self.assertTrue(row["reachable"])
        self.assertTrue(row["missed_reachable"])
        self.assertEqual(row["contacted_nodes"], 6)
        self.assertEqual(row["reason"], "orcamento_esgotado")

    async def test_location_without_confirmation(self):
        row = await self.measure_case("sem_token")
        self.assertTrue(row["located"])
        self.assertFalse(row["correct_confirmation"])
        self.assertTrue(row["inconclusive_reachable"])

    async def test_forgery_detected_only_by_external_evaluation(self):
        row = await self.measure_case("resposta_falsa")
        self.assertTrue(row["incorrect_confirmation"])
        self.assertTrue(row["missed_reachable"])
        self.assertFalse(row["correct_confirmation"])

    async def test_unavailable_target_excluded_from_reachable(self):
        row = await self.measure_case("alvo_indisponivel")
        self.assertFalse(row["reachable"])
        self.assertFalse(row["missed_reachable"])

    async def test_zero_denominators(self):
        empty = await self.measure_case("sem_nos_elegiveis")
        metrics = summarize([empty])
        self.assertIsNone(empty["avoided_fraction"])
        self.assertIsNone(metrics["localization_rate"])
        self.assertIsNone(metrics["mean_avoided_fraction"])
        self.assertIsNone(summarize([])["latency_p95_ms"])
