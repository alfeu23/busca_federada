# Novo lote de pessoas sintéticas — 17/11/2026

Foram gerados 10.000 registros adicionais, distribuídos pelos 60 nós existentes.
São registros de atos; nomes repetidos não identificam necessariamente a mesma pessoa.
O lote é diferente do arquivo anterior `fake_people.json` e pode ser acrescentado
sem apagar registros, configurações ou histórico.

- Nascimento: 3.334 registros.
- Casamento: 3.333 registros.
- Óbito: 3.333 registros.
- Taxa configurada de ausência: 10% por campo, independentemente.
- Probabilidade configurada de reutilizar nome: 20%; não equivale à taxa final de homônimos.
- 21 consultas: nomes completos/parciais, acentos, pistas ausentes/conflitantes e ausência.

## Carregar no sistema com Docker

O lote exportado ainda não foi carregado: o Docker estava parado na geração.
Inicie Docker Desktop e, na raiz do projeto, execute:

```sh
./scripts/docker.sh up
docker compose exec app python -m ref05.fake_data --records 10000 --nodes 60 --seed 20261117 --missing-rate 0.1 --homonym-rate 0.2 --output /tmp/pessoas_teste_20261117.json --load-db
```

O gerador tem versão Faker fixada no projeto. O comando reproduz o lote exportado
e faz carga aditiva e idempotente. Em banco com apenas a carga padrão, o total
passa a 11.809 registros. Outros lotes anteriores alteram esse total.

## Consultar

Abra `http://127.0.0.1:8000`, selecione **Dados parciais da pessoa** e preencha
ato, nome e pistas de um exemplo de `consultas_teste_20261117.json`.
Use orçamento de 100% para tentar cobrir todos os nós; falhas e prazo podem limitar
a execução. O modo pessoa sempre retorna candidatos, sem confirmar identidade.
Os números esperados do arquivo abrangem apenas este lote, não os registros anteriores.

Exemplos para copiar após a carga:

| Ato | Nome | Ano | Região |
|---|---|---|---|
| nascimento | João Vitor Alves da Conceição | 2000 | R4 |
| casamento | Nathan | 2000 | R4 |
| obito | ANA CLARA CUNHA FERREIRA | 2023 | R3 |
| nascimento | Maria Flor Araújo Albuquerque | Sem pista | Sem pista |
| casamento | Daniela da Rocha da Paz | 2000 | R6 |
| obito | João Vitor Alves da Conceição | 2004 | R6 |

## Contagens verificadas

```json
{
  "records": 10000,
  "acts": {
    "nascimento": 3334,
    "casamento": 3333,
    "obito": 3333
  },
  "missing_fields": {
    "name": 1004,
    "event_year": 989,
    "region": 992
  },
  "distinct_known_names": 7259,
  "repeated_names": 1197,
  "examples": 21
}
```

Os 21 conjuntos de candidatos esperados foram recalculados e conferidos sobre o lote exportado.
