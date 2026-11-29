"""Southern Brazil geographic catalog; permissions expand only downwards."""
PLACES = []
for state, region, cities in (
    ('SC', 'Grande Florianópolis', ('Florianópolis', 'São José')),
    ('RS', 'Região Metropolitana de Porto Alegre', ('Porto Alegre', 'Canoas')),
    ('PR', 'Região Metropolitana de Curitiba', ('Curitiba', 'São José dos Pinhais')),
):
    import unicodedata
    def slug(value):
        return ''.join(c for c in unicodedata.normalize('NFD', value.lower()) if unicodedata.category(c) != 'Mn').replace(' ', '-')
    parent = f'{state.lower()}-{slug(region)}'
    PLACES.append(dict(id=parent, name=region, state=state, parent_id=None))
    PLACES.extend(dict(id=f'{state.lower()}-{slug(city)}', name=city, state=state, parent_id=parent) for city in cities)
CATALOG = {p['id']: p for p in PLACES}
CITIES = [p['id'] for p in PLACES if p['parent_id']]
LEGACY = {f'R{i+1}': city for i, city in enumerate(CITIES)}

def expand(grants):
    return {city for city in CITIES if city in grants or CATALOG[city]['parent_id'] in grants}
