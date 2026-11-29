"""Avaliação externa da parada; a verdade de referência nunca entra na busca."""
import asyncio
import argparse
import json
import math
from collections import Counter
from dataclasses import dataclass, replace
from statistics import mean
from pathlib import Path

from .routes import load_route, run_route
from .search import NodeRequest, Query, Record, Response, Result


@dataclass(frozen=True)
class Case:
    query: Query
    scenario: str
    nodes: tuple[str, ...]
    replies: dict[str, Response]
    relevant_ids: frozenset[str]

    async def consult(self, node: str, request: NodeRequest) -> Response:
        return self.replies.get(node, Response("sem_resultado"))


def cases(act: str) -> list[Case]:
    """Casos pequenos e determinísticos; não são o dataset experimental final."""
    route = load_route(act)
    nodes = tuple(f"N-{i:02}" for i in range(12))
    target = Record(f"REC-{act}", act, "T-alvo")
    other = Record(f"OUTRO-{act}", act, "T-outro")
    found = Response("encontrado", (target,))
    candidate = Response("candidatos", (other,))
    definitions = [
        ("primeira_rodada", {nodes[1]: found}, True, True, nodes),
        ("falha_e_expansao", {nodes[0]: Response("indisponivel"),
                              nodes[1]: candidate, nodes[4]: found}, True, True, nodes),
        ("alvo_apos_orcamento", {nodes[8]: found}, True, True, nodes),
        ("sem_token", {nodes[4]: found}, True, False, nodes),
        ("sem_registro", {}, False, True, nodes),
        ("alvo_indisponivel", {nodes[0]: Response("indisponivel")}, True, True, nodes),
        ("candidatos_ambiguos", {nodes[1]: candidate}, False, True, nodes),
        ("resposta_falsa", {nodes[0]: Response("encontrado",
             (Record(f"FORJADO-{act}", act, "T-alvo"),)), nodes[4]: found}, True, True, nodes),
        ("resposta_parcial", {nodes[0]: Response("parcial")}, False, True, nodes),
        ("sem_nos_elegiveis", {}, False, True, ()),
    ]
    return [Case(Query(f"Q-{act}-{name}", act, "T-alvo" if token else None,
                       route.purpose, region="R2", year=2008),
                 name, eligible, replies,
                 frozenset({target.id}) if exists else frozenset())
            for name, replies, exists, token, eligible in definitions]


async def exhaustive_reference(case: Case, policy) -> tuple[set[str], int, float]:
    """Consulta TODOS os elegíveis, sem parada antecipada por confirmação.

    Disponibilidade e timeout por nó são iguais aos da busca progressiva.
    Não há teto de fan-out nem prazo global nesta referência de alcançabilidade.
    """
    semaphore = asyncio.Semaphore(policy.concurrency)
    loop = asyncio.get_running_loop()
    began = loop.time()
    request = NodeRequest(case.query.id, case.query.act, case.query.token, case.query.purpose)

    async def contact(node):
        async with semaphore:
            try:
                reply = await asyncio.wait_for(case.consult(node, request),
                                               policy.node_timeout_ms / 1000)
            except Exception:
                return set()
            if reply.state in {"erro", "indisponivel"}:
                return set()
            return {r.id for r in reply.records} & case.relevant_ids

    responses = await asyncio.gather(*(contact(n) for n in case.nodes))
    reached = set().union(*responses)
    return reached, len(case.nodes), (loop.time() - began) * 1000


def measure(case: Case, result: Result, reference_ids: set[str]) -> dict:
    """Mede localização e confirmação separadamente, inclusive sem chave."""
    retrieved = {r.id for r in result.confirmed + result.candidates}
    confirmed = {r.id for r in result.confirmed}
    located = bool(retrieved & reference_ids)
    reachable = bool(reference_ids)
    mandatory = [s for s in result.checklist if s["kind"] == "obrigatoria"]
    contacts = [e for e in result.events if e["type"] == "contact"]
    return dict(query_id=case.query.id, act=case.query.act, scenario=case.scenario,
        has_token=case.query.token is not None, route_version=result.route_version,
        state=result.state, reason=result.reason, reachable=reachable,
        located=located, correct_confirmation=bool(confirmed & case.relevant_ids),
        incorrect_confirmation=bool(confirmed - case.relevant_ids),
        premature_negative=(result.state == "nao_encontrado_no_escopo" and reachable),
        missed_reachable=reachable and not located,
        inconclusive_reachable=result.state == "inconclusivo" and reachable,
        eligible_nodes=len(case.nodes), contacted_nodes=len(result.contacted),
        avoided_fraction=(1 - len(result.contacted) / len(case.nodes)) if case.nodes else None,
        elapsed_ms=result.elapsed_ms,
        expansions=sum(e["type"] == "expansion" for e in result.events),
        mandatory_completion=(sum(s["state"] == "concluida" for s in mandatory) /
                              len(mandatory)) if mandatory else None,
        transmitted_fields=sum(len(e["request_fields"]) for e in contacts),
        request_bytes=result.request_bytes, response_bytes=result.response_bytes)


def summarize(rows: list[dict]) -> dict:
    reachable = [r for r in rows if r["reachable"]]
    token_reachable = [r for r in reachable if r["has_token"]]
    found = [r for r in rows if r["state"] == "encontrado"]
    negative = [r for r in rows if r["state"] == "nao_encontrado_no_escopo"]
    latency = sorted(r["elapsed_ms"] for r in rows)
    avoidance = [r["avoided_fraction"] for r in rows if r["avoided_fraction"] is not None]
    completion = [r["mandatory_completion"] for r in rows if r["mandatory_completion"] is not None]
    exposure = [r["avoided_fields_fraction"] for r in rows
                if r.get("avoided_fields_fraction") is not None]
    return dict(queries=len(rows), reachable_queries=len(reachable),
        localization_rate=(sum(r["located"] for r in reachable) / len(reachable)) if reachable else None,
        confirmation_rate_with_token=(sum(r["correct_confirmation"] for r in token_reachable) /
                                      len(token_reachable)) if token_reachable else None,
        incorrect_confirmations=sum(r["incorrect_confirmation"] for r in rows),
        incorrect_confirmation_rate=(sum(r["incorrect_confirmation"] for r in found) /
                                     len(found)) if found else None,
        premature_negatives=sum(r["premature_negative"] for r in rows),
        premature_negative_rate=(sum(r["premature_negative"] for r in negative) /
                                 len(negative)) if negative else None,
        missed_reachable=sum(r["missed_reachable"] for r in rows),
        inconclusive_reachable=sum(r["inconclusive_reachable"] for r in rows),
        mean_contacted_nodes=mean(r["contacted_nodes"] for r in rows) if rows else None,
        mean_avoided_fraction=mean(avoidance) if avoidance else None,
        mean_avoided_fields_fraction=mean(exposure) if exposure else None,
        expansion_rate=sum(r["expansions"] > 0 for r in rows) / len(rows) if rows else None,
        mean_mandatory_completion=mean(completion) if completion else None,
        latency_p95_ms=latency[math.ceil(.95 * len(latency)) - 1] if latency else None,
        transmitted_fields=sum(r["transmitted_fields"] for r in rows),
        logical_payload_bytes=sum(r["request_bytes"] + r["response_bytes"] for r in rows),
        terminations=dict(Counter(r["reason"] for r in rows)))


async def evaluate() -> dict:
    rows = []
    fractions = (.25, .5, .75, 1.)
    for act in ("nascimento", "casamento", "obito"):
        base_route = load_route(act)
        for fraction in fractions:
            version = f"{base_route.version}-avaliacao-K{int(fraction * 100)}"
            policy = replace(base_route.policy, fraction=fraction, version=version)
            route = replace(base_route, policy=policy, version=version)
            for case in cases(act):
                reference, count, latency = await exhaustive_reference(case, policy)
                result = await run_route(case.query, list(case.nodes), list(case.nodes),
                                         case.consult, route=route)
                row = measure(case, result, reference)
                reference_fields = len(NodeRequest(case.query.id, case.query.act,
                    case.query.token, case.query.purpose).payload()) * count
                row.update(budget_fraction=fraction, reference_contacted_nodes=count,
                           reference_elapsed_ms=latency,
                           reference_transmitted_fields=reference_fields,
                           avoided_fields_fraction=(1 - row["transmitted_fields"] /
                               reference_fields) if reference_fields else None)
                rows.append(row)
    return dict(manifest=dict(version="ref05-fixtures-v1", synthetic=True,
        fixture_cases_per_act=10, acts=["nascimento", "casamento", "obito"],
        budget_fractions=list(fractions), ordering="fixa_por_identificador",
        probabilistic_model=False, deterministic_cases=True,
        scope="Verificação funcional da política; não é o experimento final da proposta",
        adversarial_note="Resposta falsa é injetada para expor o limite da confirmação por token"),
        summary=summarize(rows),
        by_budget={str(f): summarize([r for r in rows if r["budget_fraction"] == f])
                   for f in fractions},
        by_act={act: summarize([r for r in rows if r["act"] == act])
                for act in ("nascimento", "casamento", "obito")},
        by_token={str(token): summarize([r for r in rows if r["has_token"] == token])
                  for token in (True, False)},
        by_scenario={name: summarize([r for r in rows if r["scenario"] == name])
                     for name in sorted({r["scenario"] for r in rows})}, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Avaliação funcional das rotas REF-05")
    parser.add_argument("--output", type=Path, help="Salvar relatório JSON neste caminho")
    args = parser.parse_args()
    report = evaluate()
    report = asyncio.run(report)
    serialized = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized + "\n", encoding="utf-8")
        print(f"Relatório salvo em {args.output}: {len(report['rows'])} execuções sintéticas")
    else:
        print(serialized)
