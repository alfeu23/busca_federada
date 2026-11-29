# Lote de 100.000 registros sintéticos

Lote adicional com 100.000 registros, 60 nós e 21 exemplos de consulta. São
registros de atos; nomes iguais não representam necessariamente a mesma pessoa.
Nascimento: 33.334; casamento: 33.333; óbito: 33.333.

Há nomes completos e parciais nos exemplos, homônimos, pistas divergentes e campos
ausentes. Taxas configuradas: 10% de ausência por campo e 20% de probabilidade de
reutilizar um nome. Os dados foram gerados localmente com Faker pt_BR.

## Carga no banco

**Carga concluída no PostgreSQL local persistente do projeto**, porta 55432: 100.000 registros acrescentados, total 101.809 registros. O volume Docker não foi alterado. Resultados em `output/benchmark_100000/benchmark_100000.md`.

Para carregar também em uma instalação Docker:
Inicie o Docker Desktop e execute na raiz do projeto:

```sh
./scripts/docker.sh up
docker compose exec app python -m ref05.fake_data --records 100000 --nodes 60 --seed 20261118 --missing-rate 0.1 --homonym-rate 0.2 --output /tmp/pessoas_teste_100000.json --load-db
```

O comando reproduz este lote com a versão Faker fixada no projeto e faz carga
aditiva e idempotente, preservando registros anteriores e histórico. Não é
necessário carregar os lotes menores antes. Com apenas a carga padrão, o banco
passará a 101.809 registros; se houver lotes adicionais, o total será maior.

## Consultas pela interface

Abra http://127.0.0.1:8000 e escolha **Dados parciais da pessoa**. Copie ato, nome,
ano e região de `output/consultas_teste_100000.json`. Use orçamento 100% para tentar
cobrir todos os nós. Falhas e prazo ainda podem limitar a busca. O resultado por
pessoa é um conjunto de candidatos, sem confirmação de identidade.

Os candidatos esperados abrangem somente este lote. Outros lotes podem acrescentar
resultados. O número de registros não garante que o prazo atual da aplicação seja
suficiente: isso deve ser medido após a carga, sem confundir timeout com ausência.

| Ato | Nome sintético | Ano | Região |
|---|---|---|---|
| nascimento | Nicolas Fernandes Barbosa | Sem pista | R6 |
| casamento | Caleb | 2022 | R3 |
| obito | NICOLAS FERNANDES BARBOSA | 2006 | R1 |
| nascimento | Rael Garcia Dias | Sem pista | Sem pista |
| casamento | Maya Santos Lima | 2000 | R6 |
| obito | Lucas Cunha Rocha | 2012 | R4 |

## Verificação

Conferidos 100.000 IDs e tokens únicos, vínculo dos registros aos 60 nós, contagens
por ato e todos os 21 conjuntos de candidatos esperados, recalculados sobre o lote.

```json
{
  "records": 100000,
  "nodes": 60,
  "acts": {
    "nascimento": 33334,
    "casamento": 33333,
    "obito": 33333
  },
  "missing_fields": {
    "name": 10063,
    "event_year": 10057,
    "region": 10041
  },
  "distinct_known_names": 72243,
  "repeated_names": 12004,
  "examples": 21,
  "batch_id": "94b1fa4d2f079787",
  "seed": 20261118,
  "file_bytes": 25032483
}
```
