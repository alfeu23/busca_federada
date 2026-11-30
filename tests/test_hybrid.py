import unittest
import os
from unittest.mock import patch
import httpx
from ref05.jev import order_nodes
from ref05.search import Query

class HybridTests(unittest.IsolatedAsyncioTestCase):
    async def test_boundary_and_priority(self):
        nodes=[dict(id=n, acts=['nascimento'], region=r, year_start=1900, year_end=2026) for n,r in [('A','SC'),('B','SC'),('C','SP')]]
        q=Query('private','nascimento',region='SC')
        calls=[]
        def handler(request):
            import json
            body=json.loads(request.content); calls.append(body)
            self.assertEqual(set(body['questions']),{'A','B'})
            return httpx.Response(200,json={'model':'test','answers':{'A':{'type':'score','score':0},'B':{'type':'score','score':3}}})
        with patch.dict(os.environ,{'TYPESAFE_API_KEY':'secret'}):
            order,info=await order_nodes(q,nodes,provider='hybrid',fraction=.25,transport=httpx.MockTransport(handler))
            self.assertEqual(order,['B','A','C']);self.assertEqual(info['provider'],'hybrid')
            for fraction in (2/3,1):
                order,info=await order_nodes(q,nodes,provider='hybrid',fraction=fraction,transport=httpx.MockTransport(handler))
                self.assertEqual(order,['A','B','C']);self.assertIsNotNone(info['skip_reason'])
            self.assertEqual(len(calls),1)
            def timeout(request):raise httpx.ReadTimeout('secret')
            order,info=await order_nodes(q,nodes,provider='hybrid',fraction=.25,transport=httpx.MockTransport(timeout))
            self.assertEqual(order,['A','B','C']);self.assertEqual(info['fallback_reason'],'timeout')
