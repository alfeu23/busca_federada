import asyncio
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from ref05.demo import demonstrate
from ref05.routes import load_route, run_route, CATALOG
from ref05.search import NodeRequest, Policy, Query, Record, Response


class RouteTests(unittest.IsolatedAsyncioTestCase):
    async def test_three_routes_and_failure_expansion(self):
        results = await demonstrate()
        self.assertEqual(len(results), 3)
        self.assertTrue(all(r.route_complete and r.state == "encontrado" for r in results))
        self.assertEqual([len(r.contacted) for r in results], [6, 3, 3])
        expansions = [e for e in results[0].events if e["type"] == "expansion"]
        self.assertEqual(len(expansions), 1)
        self.assertIn("falha_ou_resposta_parcial", expansions[0]["evidence_reasons"])
        self.assertIn("candidatos_nao_confirmados", expansions[0]["evidence_reasons"])
        self.assertEqual(results[0].confirmed_sources["REC-nascimento"], ["N-05"])
        self.assertTrue(all(r.events[-1]["type"] == "termination" for r in results))

    async def test_purpose_and_limits_before_contact(self):
        route = load_route("nascimento")
        async def consult(node, request):
            self.fail("não deve consultar")
        with self.assertRaises(ValueError):
            await run_route(Query("Q", route.act, "T", "outra_finalidade"),
                            ["N"], ["N"], consult)
        with self.assertRaises(ValueError):
            await run_route(Query("Q", route.act, "T", route.purpose),
                            ["N"], ["N"], consult, policy=Policy(fraction=1))

    async def test_minimized_payload_and_audit(self):
        route = load_route("casamento")
        async def consult(node, request):
            self.assertIsInstance(request, NodeRequest)
            self.assertEqual(set(request.payload()), {"id", "act", "purpose", "token"})
            self.assertFalse(hasattr(request, "region"))
            self.assertFalse(hasattr(request, "year"))
            return Response("encontrado", (Record("R", request.act, request.token),))
        result = await run_route(Query("Q", route.act, "SEGREDO", route.purpose, "R2", 2008),
                                 ["N"], ["N"], consult)
        self.assertNotIn("SEGREDO", json.dumps(result.events))
        self.assertGreater(result.request_bytes, 0)
        self.assertGreater(result.response_bytes, 0)
        self.assertEqual(result.checklist[1]["state"], "nao_executada")
        self.assertEqual(result.checklist[2]["state"], "nao_executada")

    async def test_checklist_negative_inconclusive_unexecuted(self):
        route = load_route("obito")
        full = replace(route.policy, fraction=1)
        route = replace(route, policy=full)
        async def empty(node, request):
            return Response("sem_resultado")
        for nodes, token, expected in [(["N"], "T", "sem_resultado"),
                                        (["N"], None, "inconclusiva"),
                                        ([], "T", "nao_executada")]:
            result = await run_route(Query("Q", route.act, token, route.purpose),
                                     nodes, nodes, empty, route=route)
            self.assertEqual(result.checklist[0]["state"], expected)
            self.assertFalse(result.route_complete)

    async def test_route_version_regression(self):
        old = load_route("nascimento")
        new = replace(old, version="ref05-nascimento-v2",
                      policy=replace(old.policy, version="ref05-nascimento-v2"))
        async def consult(node, request):
            if node == "N4":
                return Response("encontrado", (Record("R", request.act, "T"),))
            return Response("sem_resultado")
        nodes = [f"N{i}" for i in range(12)]
        query = Query("Q", old.act, "T", old.purpose)
        before = await run_route(query, nodes, nodes, consult, route=old)
        after = await run_route(query, nodes, nodes, consult, route=new)
        self.assertNotEqual(before.route_version, after.route_version)
        self.assertEqual((before.state, before.reason, before.contacted, before.checklist),
                         (after.state, after.reason, after.contacted, after.checklist))

    def test_invalid_route_fields_steps_and_budget(self):
        original = json.loads((CATALOG / "nascimento.json").read_text())
        mutations = [lambda d: d["request_fields"].append("region"),
                     lambda d: d["steps"].pop(0),
                     lambda d: d["policy"].update(fraction=1.5)]
        for mutate in mutations:
            data = json.loads(json.dumps(original))
            mutate(data)
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory)
                (path / "nascimento.json").write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    load_route("nascimento", path)

    async def test_concurrency_and_no_expansion_after_confirmation(self):
        route = load_route("nascimento")
        active = 0
        peak = 0
        async def consult(node, request):
            nonlocal active, peak
            active += 1
            peak = max(active, peak)
            try:
                await asyncio.sleep(.001)
                return Response("encontrado", (Record("R", request.act, "T"),))
            finally:
                active -= 1
        nodes = [str(i) for i in range(12)]
        result = await run_route(Query("Q", route.act, "T", route.purpose),
                                 nodes, nodes, consult,
                                 policy=replace(route.policy, concurrency=1))
        self.assertEqual(peak, 1)
        self.assertEqual(len(result.contacted), 3)
        self.assertFalse(any(e["type"] == "expansion" for e in result.events))
