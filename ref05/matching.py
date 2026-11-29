"""Local, deterministic candidate comparison; never proves identity."""
import unicodedata


def normalize(name):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD', name.casefold())
                            if not unicodedata.combining(c)).split())


def compare(person, name, year, region):
    if name is None:
        return None
    query, candidate = normalize(person.name), normalize(name)
    if not all(fragment in candidate for fragment in query.split()):
        return None
    return (int(query == candidate),
            -abs(person.year - year) if person.year is not None and year is not None else -10000,
            int(person.region == region) if person.region is not None and region is not None else -1)
