# Lote adicional de 1 milhão de registros sintéticos

**Carga concluída no PostgreSQL local persistente do projeto, porta 55432.** O lote acrescentou 1.000.000 de registros e preservou os 101.809 anteriores, totalizando **1.101.809 registros e 60 nós**. O volume Docker não foi alterado.

## Composição do lote

| Ato | Registros novos |
|---|---:|
| nascimento | 333,334 |
| casamento | 333,333 |
| obito | 333,333 |

Semente: 20261122. Identificador do lote: `4f76a008be0f7faf`. Gerador Faker 40.40.0, locale pt_BR. Probabilidade de ausência de 10% por campo e de reutilização de nome de 20%.

| Campo | Ausências no novo lote |
|---|---:|
| name | 99,695 |
| event_year | 100,039 |
| region | 99,682 |

Os registros são atos sintéticos, não identidades consolidadas. Ausências podem se sobrepor, e nomes repetidos não demonstram que os registros são da mesma pessoa.

## Exemplos de consulta

Os 21 exemplos estão em `output/pessoas_teste_1000000_casos.json`, com o manifesto e as expectativas do lote. Este arquivo é uma versão compacta para consultar os exemplos sem abrir o JSON de aproximadamente 238 MiB que contém todos os registros.

Escolha o modo Dados parciais da pessoa na interface e copie o ato e os campos de person do exemplo. Os conjuntos esperados do arquivo cobrem somente o novo lote; o banco também possui registros anteriores.

| Ato | Nome sintético | Ano | Região |
|---|---|---|---|
| nascimento | Mirella da Costa Pires | 2007 | Sem pista |
| casamento | Hadassa | 2005 | R2 |
| obito | BRAYAN ARAUJO PIRES | 2008 | R2 |
| nascimento | Hellena Almeida Cavalcante | Sem pista | Sem pista |
| casamento | Luiza Monteiro Silva | 2000 | R6 |
| obito | Marina da Conceição Pires | 2019 | R2 |

## Reprodução da carga

O lote já está carregado. Repetir a mesma configuração não deve duplicar seus registros. No ambiente Python com DATABASE_URL apontando para o banco sintético:

```sh
python -m ref05.fake_data --records 1000000 --nodes 60 --seed 20261122 --missing-rate 0.1 --homonym-rate 0.2 --output output/pessoas_teste_1000000.json --load-db
```

## Resultados da reavaliação

Veja [o relatório da base ampliada](avaliacao_1000000/README.md) e [a comparação de recuperação e ranking](avaliacao_1000000/recuperacao_e_identificacao.md). Os relatórios anteriores foram preservados para comparação.
