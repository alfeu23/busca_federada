"""Regras v1: apenas metadados; nenhuma leitura dos registros ou da verdade."""
VERSION = 'regras-v1'


def explain(query, node):
    """Motivos públicos de compatibilidade, sem pistas pessoais ou probabilidades."""
    return dict(node=node['id'], reasons=[
        'Ato coberto' if query.act in node['acts'] else 'Ato fora da cobertura declarada',
        'Região sem pista' if query.region is None else
        'Região compatível' if query.region == node['region'] else 'Região diferente da pista',
        'Período sem pista' if query.year is None else
        'Período compatível' if node['year_start'] <= query.year <= node['year_end'] else 'Período diferente da pista'])


def compatibility(query, node):
    return (-int(query.act in node['acts']),
            -int(query.region is not None and query.region == node['region']),
            -int(query.year is not None and node['year_start'] <= query.year <= node['year_end']))


def prioritize(query, nodes):
    return [n['id'] for n in sorted(nodes, key=lambda n: (*compatibility(query, n), n['id']))]
