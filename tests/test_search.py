import asyncio
import unittest
from ref05.search import Policy, Query, Record, Response, search


class SearchTests(unittest.IsolatedAsyncioTestCase):
    async def test_deduplication_preserves_values_order_and_sources(self):
        first=Record('R','nascimento','OTHER',(1,-2,1))
        different=Record('R','nascimento','OTHER',(1,-3,1))
        legacy=Record('L','nascimento','OTHER',[1,-2,1])
        response=Response('candidatos',(first,first,different,legacy,legacy))
        result=await self.run_search({'0':response,'3':response})
        self.assertEqual(result.candidates,[first,different,legacy])
        self.assertEqual(result.candidate_sources,{'R':['0','3'],'L':['0','3']})
        confirmed=Record('C','nascimento','T')
        found=await self.run_search({'0':Response('encontrado',(confirmed,confirmed)),
                                     '1':Response('encontrado',(confirmed,))})
        self.assertEqual(found.confirmed,[confirmed])
        self.assertEqual(found.confirmed_sources,{'C':['0','1']})

    async def run_search(self, replies=None, token="T", policy=None, count=6):
        nodes = [str(i) for i in range(count)]
        async def consult(node, query):
            return (replies or {}).get(node, Response("sem_resultado"))
        return await search(Query("Q", "nascimento", token), nodes, nodes,
                            consult, policy or Policy(fraction=1))

    async def test_confirmation_and_expansion(self):
        exact = Response("encontrado", (Record("R", "nascimento", "T"),))
        first = await self.run_search({"0": exact})
        self.assertEqual((first.state, len(first.contacted)), ("encontrado", 3))
        later = await self.run_search({"3": exact})
        self.assertEqual((later.state, len(later.contacted)), ("encontrado", 6))

    async def test_candidate_does_not_confirm(self):
        candidate = Response("encontrado", (Record("R", "nascimento", "other"),))
        result = await self.run_search({"0": candidate})
        self.assertEqual(result.reason, "candidatos_nao_confirmados")
        self.assertEqual(len(result.contacted), 6)

    async def test_missing_token(self):
        result = await self.run_search(token=None)
        self.assertEqual(result.reason, "sem_chave_inequivoca")

    async def test_empty_scope_and_exhaustion(self):
        self.assertEqual((await self.run_search(count=0)).reason, "sem_nos_elegiveis")
        self.assertEqual((await self.run_search()).state, "nao_encontrado_no_escopo")

    async def test_budget_includes_failures_and_short_batch(self):
        result = await self.run_search({"0": Response("erro")},
                                      policy=Policy(fraction=.5), count=7)
        self.assertEqual(len(result.contacted), 4)
        self.assertEqual(result.reason, "orcamento_esgotado")

    async def test_failure_and_invalid_contract(self):
        for reply in (Response("indisponivel"), Response("parcial"),
                      Response("encontrado"), None):
            result = await self.run_search({"0": reply})
            self.assertEqual(result.reason, "nos_esgotados_com_falhas")

    async def test_wrong_act(self):
        result = await self.run_search({"0": Response("candidatos",
                    (Record("R", "obito", "T"),))})
        self.assertFalse(result.confirmed)

    async def test_timeout_and_deadline(self):
        async def slow(node, query):
            await asyncio.sleep(.1)
            return Response("sem_resultado")
        nodes = ["0", "1", "2", "3"]
        timeout = await search(Query("Q", "nascimento", "T"), nodes, nodes,
            slow, Policy(fraction=1, node_timeout_ms=5))
        self.assertEqual(timeout.reason, "nos_esgotados_com_falhas")
        deadline = await search(Query("Q", "nascimento", "T"), nodes, nodes,
            slow, Policy(fraction=1, deadline_ms=10, concurrency=1))
        self.assertEqual(deadline.reason, "prazo_global_esgotado")
        self.assertLess(len(deadline.contacted), 4)

    async def test_authorization_and_duplicates(self):
        async def consult(node, query):
            self.fail("não deve consultar")
        for eligible, ordered in [(["a"], ["b"]), (["a"], ["a", "a"]),
                                   (["a", "a"], ["a", "a"])]:
            with self.assertRaises(ValueError):
                await search(Query("Q", "nascimento"), eligible, ordered, consult)


if __name__ == "__main__":
    unittest.main()
