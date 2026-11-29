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


def prioritize(query, nodes):
    def key(n):
        return (-int(query.act in n['acts']),
                -int(query.region is not None and query.region == n['region']),
                -int(query.year is not None and n['year_start'] <= query.year <= n['year_end']),
                n['id'])
    return [n['id'] for n in sorted(nodes, key=key)]
