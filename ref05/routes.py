"""Catálogo declarativo de rotas para atos inteiramente sintéticos."""
import json
from dataclasses import dataclass
from pathlib import Path

from .search import Policy, Query, Result, search


CATALOG = Path(__file__).with_name("routes")
ACTS = {"nascimento", "casamento", "obito"}
FIELDS = ("id", "act", "purpose", "token")
STEP_KINDS = {
    "localizar_registro": ("obrigatoria", "sempre"),
    "resumir_candidatos": ("opcional", "existem_candidatos"),
    "expandir_busca": ("condicional", "evidencia_insuficiente_com_limites"),
}


@dataclass(frozen=True)
class Step:
    id: str
    kind: str
    condition: str


@dataclass(frozen=True)
class Route:
    act: str
    version: str
    purpose: str
    policy: Policy
    request_fields: tuple[str, ...]
    steps: tuple[Step, ...]
    verifications: tuple[dict, ...] = ()


def load_route(act: str, catalog: Path = CATALOG) -> Route:
    if act not in ACTS:
        raise ValueError("tipo de ato não suportado")
    data = json.loads((catalog / f"{act}.json").read_text(encoding="utf-8"))
    expected = {"act", "version", "purpose", "request_fields", "steps", "policy"}
    if set(data) not in (expected, expected | {"verifications"}) or data["act"] != act:
        raise ValueError("contrato de rota inválido")
    if any(not isinstance(data[name], str) or not data[name].strip()
           for name in ("version", "purpose")):
        raise ValueError("rota deve declarar versão e finalidade")
    if data["request_fields"] != list(FIELDS):
        raise ValueError("campos transmitidos fora do contrato minimizado")
    steps = tuple(Step(**item) for item in data["steps"])
    if len(steps) != len(STEP_KINDS) or {s.id for s in steps} != set(STEP_KINDS):
        raise ValueError("etapas da rota inválidas")
    if any((s.kind, s.condition) != STEP_KINDS[s.id] for s in steps):
        raise ValueError("regra de etapa inválida")
    if "version" in data["policy"]:
        raise ValueError("a versão da política é a versão da rota")
    policy = Policy(**data["policy"], version=data["version"])
    verifications = data.get('verifications', [])
    allowed = {'tipo_ato', 'identificacao', 'unicidade', 'periodo', 'regiao'}
    if not isinstance(verifications, list):
        raise ValueError('verificações inválidas')
    seen = set()
    for check in verifications:
        if (not isinstance(check, dict) or set(check) != {'id', 'label', 'rule', 'required', 'condition'}
                or not isinstance(check['id'], str) or not check['id'] or check['id'] in seen
                or not isinstance(check['label'], str) or not check['label'].strip()
                or check['rule'] not in allowed or type(check['required']) is not bool
                or check['condition'] not in {'sempre', 'ano_informado', 'regiao_informada'}):
            raise ValueError('contrato de verificação inválido')
        seen.add(check['id'])
    return Route(act, data["version"], data["purpose"], policy,
                 tuple(data["request_fields"]), steps, tuple(verifications))


def verify_route(query, result, checks):
    """Verificações de evidência sintética; não certificam fatos civis."""
    records = result.confirmed + result.candidates
    sources = result.confirmed_sources | result.candidate_sources
    for check in checks:
        condition = check['condition']
        applicable = not ((condition == 'ano_informado' and query.year is None)
                         or (condition == 'regiao_informada' and query.region is None))
        state, reason = 'pendente', 'Não há registro recuperado para verificar.'
        rule = check['rule']
        if not applicable:
            state, reason = 'nao_executada', 'A pista necessária não foi informada.'
        elif rule == 'identificacao':
            if result.confirmed:
                state, reason = 'concluida', 'Token sintético e ato correspondem; não comprova identidade civil.'
            else:
                reason = 'Os candidatos exigem confirmação independente de identidade.'
        elif records:
            if rule == 'tipo_ato':
                ok = all(r.act == query.act for r in records)
                state = 'concluida' if ok else 'divergente'
                reason = 'Tipo do registro compatível.' if ok else 'Há registro de outro tipo de ato.'
            elif rule == 'unicidade':
                unique = len({r.id for r in records}) == 1
                state = 'concluida' if unique else 'pendente'
                reason = ('Um candidato no escopo consultado; não prova unicidade na federação.'
                          if unique else 'Há múltiplos candidatos; é necessário desambiguar.')
            elif rule in {'periodo', 'regiao'}:
                clue = query.year if rule == 'periodo' else query.region
                index, missing = (1, -10000) if rule == 'periodo' else (2, -1)
                values = [r.comparison[index] for r in records if len(r.comparison) == 3]
                if clue is None:
                    reason = 'Informe a pista exigida pela rota para realizar esta verificação.'
                elif len(values) != len(records) or missing in values:
                    reason = 'A resposta não contém evidência suficiente para comparar a pista.'
                else:
                    ok = all(v == (0 if rule == 'periodo' else 1) for v in values)
                    state = 'concluida' if ok else 'divergente'
                    reason = 'Pista compatível com todos os candidatos.' if ok else 'Há candidatos com pista divergente.'
        result.checklist.append(dict(step=check['id'], label=check['label'],
            kind='obrigatoria' if check['required'] else 'condicional',
            state=state, reason=reason, sources=sorted({n for r in records for n in sources.get(r.id, [])})))


async def run_route(query: Query, eligible: list[str], ordered: list[str],
                    consult, *, route: Route | None = None,
                    policy: Policy | None = None,
                    model_version: str | None = None) -> Result:
    """A lista de nós autorizados e a ordenação são entradas externas.

    Uma política de execução pode reduzir os limites da rota, nunca ampliá-los.
    Para experimentar outro teto, criar explicitamente outra versão de rota.
    """
    route = route or load_route(query.act)
    if query.act != route.act or query.purpose != route.purpose:
        raise ValueError("ato ou finalidade não autorizado pela rota")
    policy = policy or route.policy
    if any(getattr(policy, key) > getattr(route.policy, key) for key in
           ("fraction", "batch_size", "concurrency", "deadline_ms", "node_timeout_ms")):
        raise ValueError("política de execução amplia os limites da rota")
    result = await search(query, eligible, ordered, consult, policy, model_version,
                          route_version=route.version)
    for step in route.steps:
        if step.id == "localizar_registro":
            state = ("concluida" if result.state == "encontrado" else
                     "sem_resultado" if result.state == "nao_encontrado_no_escopo" else
                     "nao_executada" if not result.contacted else "inconclusiva")
            reason = result.reason
        elif step.id == "resumir_candidatos":
            state = "concluida" if result.candidates else "nao_executada"
            reason = "candidatos_preservados" if result.candidates else "sem_candidatos"
        else:
            expanded = any(e["type"] == "expansion" for e in result.events)
            state = "concluida" if expanded else "nao_executada"
            reason = "expansao_executada" if expanded else "expansao_nao_executada"
        result.checklist.append(dict(step=step.id, kind=step.kind, state=state,
                                     reason=reason))
    verify_route(query, result, route.verifications)
    result.route_complete = all(s["state"] == "concluida" for s in result.checklist
                                if s["kind"] == "obrigatoria")
    return result
