"""Três rotas executáveis; nascimento inclui falha controlada e expansão."""
import asyncio
import json
from dataclasses import asdict

from .routes import load_route, run_route
from .search import Query, Record, Response


async def demonstrate():
    results = []
    nodes = [f"N-{i:02}" for i in range(1, 31)]
    for act in ("nascimento", "casamento", "obito"):
        route = load_route(act)

        async def consult(node, request):
            await asyncio.sleep(.001)
            if request.act == "nascimento" and node == "N-01":
                return Response("indisponivel")
            if request.act == "nascimento" and node == "N-02":
                return Response("candidatos", (Record("REC-9", request.act, "T-9"),))
            target_node = "N-05" if request.act == "nascimento" else "N-02"
            if node == target_node:
                return Response("encontrado", (Record(f"REC-{request.act}",
                                                       request.act, "T-81"),))
            return Response("sem_resultado")

        query = Query(f"Q-{act}", act, "T-81", route.purpose,
                      region="R2", year=2008)
        results.append(await run_route(query, nodes, nodes, consult, route=route))
    return results


async def main():
    print(json.dumps([asdict(r) for r in await demonstrate()],
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
