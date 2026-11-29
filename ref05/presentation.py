"""Demonstração REF-05 v2 sem banco, rede ou provedor pago."""
import argparse
import asyncio
import json
from dataclasses import asdict, replace
from pathlib import Path
from .routes import CATALOG, load_route, run_route
from .search import Query, Person, Record, Response


async def demonstrate():
    nodes = [f'N-{i:02}' for i in range(12)]
    definitions = [
        ('nascimento_imediato', 'nascimento', 'N-01', 0.5, False, False),
        ('casamento_imediato', 'casamento', 'N-01', 0.5, False, False),
        ('obito_com_pendencia', 'obito', 'N-01', 0.5, False, False),
        ('falha_e_expansao', 'nascimento', 'N-04', 0.5, True, False),
        ('limite_de_orcamento', 'nascimento', 'N-10', 0.25, False, False),
        ('pessoa_com_divergencia', 'nascimento', 'N-01', 0.5, False, True),
    ]
    results = []
    for name, act, target, fraction, failure, person in definitions:
        route = load_route(act, CATALOG / 'apresentacao')
        query = Query(name, act, None if person else 'TOKEN-DEMO', route.purpose,
                      'R1' if person else None, 2010 if person else None,
                      Person('Pessoa Sintética', 2010, 'R1') if person else None)
        async def consult(node, request):
            if failure and node == 'N-00':
                return Response('indisponivel')
            if node == target:
                return Response('candidatos', (Record('REGISTRO-DEMO', act, 'TOKEN-DEMO',
                                                     (1,-2,0) if person else ()),))
            return Response('sem_resultado')
        result = await run_route(query, nodes, nodes, consult, route=route,
                                 policy=replace(route.policy, fraction=fraction))
        data = asdict(result)
        for key in ('confirmed','candidates'):
            data[key] = [dict(id=r.id, act=r.act) for r in getattr(result, key)]
        results.append(dict(scenario=name, result=data,
            summary=dict(state=result.state, reason=result.reason, nodes=len(result.contacted),
                         avoided_nodes=len(nodes)-len(result.contacted),
                         expansions=sum(e['type']=='expansion' for e in result.events),
                         route_complete=result.route_complete)))
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('output/apresentacao_ref05.json'))
    args=parser.parse_args()
    report=asyncio.run(demonstrate())
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    for item in report:
        s=item['summary']
        print(f"{item['scenario']}: {s['state']} | {s['nodes']} nós | {s['expansions']} expansões | rota completa: {s['route_complete']}")
    print(f'Evidência: {args.output}')


if __name__=='__main__':
    main()
