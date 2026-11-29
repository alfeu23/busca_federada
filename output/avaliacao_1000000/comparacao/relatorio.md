# Comparação ampliada de estratégias de busca

Snapshot: 1101809 registros e 60 nós. 840 alvos distintos reservados; 40320 execuções do núcleo.

## Recuperação em todos os cenários

Inclui o controle de erro de digitação, sem correção aproximada de nomes no sistema atual.

| Orçamento | Fixa | Regras | Aleatória |
|---|---:|---:|---:|
| 25% | 37.7% | 58.0% | 21.5% |
| 50% | 65.2% | 74.0% | 43.0% |
| 75% | 81.0% | 82.9% | 64.5% |
| 100% | 85.7% | 85.7% | 85.7% |

## Recuperação nos casos com nome recuperável

As linhas abaixo excluem somente o controle de erro de digitação, cujo alvo não satisfaz a comparação atual. Os resultados com todos os casos e por cenário estão no JSON e no CSV.

| Orçamento | Fixa | Regras | Aleatória (média de sementes) | Regras − fixa, IC 95% (pp) | Regras − aleatória, IC 95% (pp) |
|---|---:|---:|---:|---:|---:|
| 25% | 44.0% | 67.6% | 25.1% | +23.6 [+20.8; +26.4] | +42.5 [+39.8; +45.1] |
| 50% | 76.1% | 86.4% | 50.1% | +10.3 [+8.1; +12.6] | +36.3 [+33.5; +38.6] |
| 75% | 94.4% | 96.7% | 75.3% | +2.2 [+1.1; +3.5] | +21.4 [+19.7; +22.9] |
| 100% | 100.0% | 100.0% | 100.0% | +0.0 [+0.0; +0.0] | +0.0 [+0.0; +0.0] |

## Cenários com orçamento de 25%

| Cenário | Casos | Fixa: alvo | Regras: alvo | Aleatória: alvo |
|---|---:|---:|---:|---:|
| dados_completos | 120 | 44.2% | 100.0% | 27.5% |
| nome_parcial | 120 | 40.8% | 100.0% | 23.8% |
| sem_pistas | 120 | 39.2% | 39.2% | 25.5% |
| regiao_incorreta | 120 | 43.3% | 20.0% | 24.2% |
| ano_incorreto | 120 | 50.0% | 100.0% | 24.3% |
| homonimos | 120 | 46.7% | 46.7% | 25.4% |
| erro_digitacao | 120 | 0.0% | 0.0% | 0.0% |

## Ranking e contatos nos casos com nome recuperável

| Orçamento | Top1: fixa | Top1: regras | Top1: aleatória | Nós consultados por estratégia |
|---|---:|---:|---:|---:|
| 25% | 27.2% | 40.0% | 16.0% | 15 |
| 50% | 41.5% | 47.6% | 30.0% | 30 |
| 75% | 51.1% | 52.6% | 42.6% | 45 |
| 100% | 53.9% | 53.9% | 53.9% | 60 |

## Protocolo e limites

- Reexecução das mesmas entradas e IDs-alvo de output/comparacao_ampliada/comparacao.json. Não é uma nova reserva de teste intocada.
- Excluídos dos alvos os IDs que apareceram nos resultados da avaliação HTTP anterior. A reserva é retrospectiva; não é dataset de população externa.
- Sem treinamento ou ajuste: regras, comparação de nomes e rotas congeladas antes da seleção; hashes registrados.
- Fixa: ID crescente. Regras: implementação existente. Aleatória: permutação independente por caso e semente, reutilizada entre os quatro orçamentos.
- 10 ordens aleatórias por caso. Cada alvo tem o mesmo peso: ordens aleatórias são promediadas antes de comparar estratégias.
- IC de 95% por bootstrap pareado estratificado por cenário/ato, 1000 reamostragens dos alvos. ICs exploratórios, sem correção de múltiplas comparações.
- Região e ano incorretos alteram pistas, não removem o alvo da referência. Erro de digitação modifica um caractere do nome e é um controle explicitamente não recuperável pela comparação atual.
- Homônimos: nome completo repetido no mesmo ato, sem pistas de ano/região. Sem pistas: nome parcial de registros com ano ou região ausente.
- Recall de candidatos mede a regra de comparação, não identidade civil. Recuperação do alvo usa ID externo; top1 e MRR avaliam posição do alvo conhecido.
- Execução do núcleo real e checklist v2 com respostas pré-calculadas dos nós, sem latência artificial, HTTP ou PostgreSQL durante a busca; tempos não são benchmark de produção.
- Mesmo teto, lote, concorrência e prazo em todas as estratégias; sem falhas simuladas nesta comparação. API e banco não são modificados.
- Busca por pessoa não para ao encontrar candidato. Contatos são iguais no mesmo orçamento; ganhos de cobertura não equivalem a economia já executada.
- A amostra tem quotas iguais, incluindo cenários adversos. Sua média não representa frequência desses cenários em uma população real.
- Metadados dos nós cobrem todos os anos de 2000 a 2026; o período não discrimina os nós neste dataset. Dados sintéticos de uma família de geração, não validação externa.
- Não foram usados modelos externos, credenciais de provedores ou chamadas pagas.

Amostra, versões congeladas, hashes, métricas por ato/cenário/orçamento e IC pareados estão nos artefatos. Os alvos e IDs de referência nunca são entregues ao priorizador. Não houve ajuste das regras a partir destes resultados.
