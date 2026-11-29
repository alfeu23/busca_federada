"""Orquestração em rodadas; priorização e confirmação são independentes."""
import asyncio
import json
import math
from dataclasses import dataclass, field
from typing import Awaitable, Callable


@dataclass(frozen=True)
class Person:
    name: str
    year: int | None = None
    region: str | None = None


@dataclass(frozen=True)
class Query:
    id: str
    act: str
    token: str | None = None
    purpose: str | None = None
    region: str | None = None
    year: int | None = None
    person: Person | None = None


@dataclass(frozen=True)
class NodeRequest:
    """Contrato local: token legado ou pistas pessoais para comparação no nó."""
    id: str
    act: str
    token: str | None
    purpose: str | None

    person: Person | None = None

    def payload(self) -> dict:
        from dataclasses import asdict
        return {key: value for key, value in asdict(self).items() if value is not None}


def payload_bytes(payload: dict) -> int:
    """Volume lógico em UTF-8; não inclui cabeçalhos ou overhead de rede."""
    return len(json.dumps(payload, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":")).encode("utf-8"))


@dataclass(frozen=True)
class Record:
    id: str
    act: str
    token: str
    comparison: tuple = ()


@dataclass(frozen=True)
class Response:
    state: str
    records: tuple[Record, ...] = ()


@dataclass(frozen=True)
class Policy:
    fraction: float = .5
    batch_size: int = 3
    concurrency: int = 4
    deadline_ms: int = 5000
    node_timeout_ms: int = 800
    version: str = "ref05-piloto-1"

    def __post_init__(self):
        if (type(self.fraction) not in (float, int) or
                not math.isfinite(self.fraction) or not 0 < self.fraction <= 1):
            raise ValueError("fraction deve estar em (0, 1]")
        if not isinstance(self.version, str) or not self.version.strip():
            raise ValueError("versão da política é obrigatória")
        for value in (self.batch_size, self.concurrency,
                      self.deadline_ms, self.node_timeout_ms):
            if type(value) is not int or value <= 0:
                raise ValueError("limites devem ser inteiros positivos")


@dataclass
class Result:
    state: str
    reason: str
    confirmed: list[Record] = field(default_factory=list)
    candidates: list[Record] = field(default_factory=list)
    contacted: list[str] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)
    route_version: str = ""
    model_version: str | None = None
    elapsed_ms: float = 0
    query_id: str = ""
    purpose: str | None = None
    policy_version: str = ""
    checklist: list[dict] = field(default_factory=list)
    route_complete: bool = False
    confirmed_sources: dict[str, list[str]] = field(default_factory=dict)
    candidate_sources: dict[str, list[str]] = field(default_factory=dict)
    request_bytes: int = 0
    response_bytes: int = 0


async def search(query: Query, eligible: list[str], ordered: list[str],
                 consult: Callable[[str, NodeRequest], Awaitable[Response]],
                 policy: Policy = Policy(), model_version: str | None = None,
                 *, route_version: str | None = None) -> Result:
    """eligible deve vir da autorização; ordered é uma permutação desse universo.

    A resposta do nó precisa listar todos os candidatos da consulta. Erros,
    respostas parciais e timeouts impedem concluir ausência no escopo.
    """
    if len(set(eligible)) != len(eligible):
        raise ValueError("nós elegíveis duplicados")
    if len(ordered) != len(eligible) or set(ordered) != set(eligible):
        raise ValueError("ordenação deve conter exatamente os nós elegíveis")
    if not isinstance(query.id, str) or not query.id.strip():
        raise ValueError("identificador de consulta inválido")
    if query.act not in {"nascimento", "casamento", "obito"}:
        raise ValueError("tipo de ato não suportado")
    if query.token is not None and (not isinstance(query.token, str) or not query.token.strip()):
        raise ValueError("token vazio não é uma chave válida")
    if query.purpose is not None and (not isinstance(query.purpose, str) or not query.purpose.strip()):
        raise ValueError("finalidade inválida")
    if query.person is not None and query.token is not None:
        raise ValueError("token e pessoa são mutuamente exclusivos")
    node_query = NodeRequest(query.id, query.act, query.token, query.purpose, query.person)
    loop = asyncio.get_running_loop()
    start = loop.time()
    deadline = start + policy.deadline_ms / 1000
    budget = math.ceil(policy.fraction * len(eligible))
    result = Result("inconclusivo", "sem_nos_elegiveis",
                    route_version=route_version or policy.version,
                    model_version=model_version, query_id=query.id,
                    purpose=query.purpose, policy_version=policy.version)
    failed = False
    seen_confirmed, seen_candidates = set(), set()
    semaphore = asyncio.Semaphore(policy.concurrency)

    def audit(event_type, **details):
        result.events.append(dict(type=event_type, query_id=query.id,
            route_version=result.route_version, policy_version=policy.version,
            model_version=model_version, elapsed_ms=(loop.time() - start) * 1000,
            **details))

    async def contact(node: str, round_id: int):
        async with semaphore:
            remaining = deadline - loop.time()
            if remaining <= 0:
                return
            result.contacted.append(node)
            began = loop.time()
            state, records = "erro", ()
            transferred = 0
            request_size = payload_bytes(node_query.payload())
            result.request_bytes += request_size
            try:
                reply = await asyncio.wait_for(consult(node, node_query),
                    min(policy.node_timeout_ms / 1000, remaining))
                valid_states = {"encontrado", "candidatos", "sem_resultado",
                                "indisponivel", "erro", "parcial"}
                if not isinstance(reply, Response) or reply.state not in valid_states:
                    raise ValueError("contrato inválido")
                if not isinstance(reply.records, tuple) or any(
                    not isinstance(r, Record) or not r.id or not r.token
                    or not isinstance(r.id, str) or not isinstance(r.token, str)
                    or not isinstance(r.act, str) for r in reply.records
                ):
                    raise ValueError("registros inválidos")
                if reply.state == "sem_resultado" and reply.records:
                    raise ValueError("resposta contraditória")
                if reply.state in {"encontrado", "candidatos"} and not reply.records:
                    raise ValueError("resposta sem evidência")
                state = reply.state
                transferred = payload_bytes(dict(state=state,
                    records=[vars(r) for r in reply.records]))
                records = reply.records if state not in {"erro", "indisponivel"} else ()
            except TimeoutError:
                state = "timeout"
            except Exception:
                state = "erro"
            result.response_bytes += transferred
            audit("contact", node=node, state=state,
                duration_ms=(loop.time() - began) * 1000, round=round_id,
                reason="consulta_na_ordem_priorizada",
                request_fields=list(node_query.payload()),
                request_bytes=request_size, response_bytes=transferred)
            return node, state, records

    def finish(state, reason):
        result.state, result.reason = state, reason
        result.elapsed_ms = (loop.time() - start) * 1000
        audit("termination", state=state, reason=reason,
              attempts=len(result.contacted), budget=budget)
        return result

    expansion_reasons = []
    for offset in range(0, budget, policy.batch_size):
        if loop.time() >= deadline:
            return finish("inconclusivo", "prazo_global_esgotado")
        batch = ordered[offset:min(offset + policy.batch_size, budget)]
        if offset:
            audit("expansion", round=offset // policy.batch_size + 1,
                reason="evidencia_insuficiente_com_limites",
                evidence_reasons=expansion_reasons,
                next_nodes=batch, remaining_budget=budget - len(result.contacted),
                remaining_ms=max(0, (deadline - loop.time()) * 1000))
        else:
            audit("start", reason="primeira_rodada", eligible_count=len(eligible),
                  budget=budget)
        replies = await asyncio.gather(*(contact(n, offset // policy.batch_size + 1)
                                         for n in batch))
        evidence_reasons = set()
        for reply in replies:
            if reply is None:
                continue
            node, state, records = reply
            failed |= state in {"erro", "timeout", "indisponivel", "parcial"}
            if state in {"erro", "timeout", "indisponivel", "parcial"}:
                evidence_reasons.add("falha_ou_resposta_parcial")
            elif state == "sem_resultado":
                evidence_reasons.add("resposta_vazia")
            for record in records:
                confirmed = (query.person is None and query.token is not None and record.token == query.token
                             and record.act == query.act)
                target = result.confirmed if confirmed else result.candidates
                seen = seen_confirmed if confirmed else seen_candidates
                sources = result.confirmed_sources if confirmed else result.candidate_sources
                if node not in sources.setdefault(record.id, []):
                    sources[record.id].append(node)
                try:
                    unseen = record not in seen
                    if unseen:
                        seen.add(record)
                except TypeError:
                    # Preserve equality for legacy/unhashable comparison payloads.
                    unseen = record not in target
                if unseen:
                    target.append(record)
                if not confirmed:
                    evidence_reasons.add("candidatos_nao_confirmados")
        if query.token is None:
            evidence_reasons.add("sem_chave_inequivoca")
        expansion_reasons = sorted(evidence_reasons)
        if result.confirmed:
            return finish("encontrado", "correspondencia_suficiente")
        if loop.time() >= deadline:
            return finish("inconclusivo", "prazo_global_esgotado")

    if not eligible:
        return finish("inconclusivo", "sem_nos_elegiveis")
    if len(result.contacted) < len(eligible):
        return finish("inconclusivo", "orcamento_esgotado")
    if failed:
        return finish("inconclusivo", "nos_esgotados_com_falhas")
    if query.person is not None:
        return finish("inconclusivo", "candidatos_nao_confirmados" if result.candidates else "sem_candidatos_com_pistas")
    if query.token is None:
        return finish("inconclusivo", "sem_chave_inequivoca")
    if result.candidates:
        return finish("inconclusivo", "candidatos_nao_confirmados")
    return finish("nao_encontrado_no_escopo", "nos_esgotados_sem_correspondencia")
