# Recuperação e identificação após acrescentar 1 milhão de registros

Base anterior: 101.809 registros. Base ampliada: **1.101.809 registros**, nos mesmos 60 nós. Foram repetidas exatamente as mesmas 840 entradas, IDs-alvo e ordens aleatórias; não se trata de uma nova amostra reservada. Foram 40.320 execuções do núcleo sobre snapshot somente leitura.

## Recuperação do alvo com regras

| Orçamento | Antes: 720 recuperáveis | Depois: 720 recuperáveis | Depois: todos os 840 |
|---|---:|---:|---:|
| 25% | 67.6% | 67.6% | 58.0% |
| 50% | 86.4% | 86.4% | 74.0% |
| 75% | 96.7% | 96.7% | 82.9% |
| 100% | 100.0% | 100.0% | 85.7% |

As decisões de recuperação coincidiram nas 40.320 execuções pareadas. Isso é esperado quando os nós-alvo, metadados, ordens e limites de contatos permanecem iguais e não há timeout: a busca por pessoa percorre todo o orçamento e a localização do alvo não depende da quantidade de outros registros. A invariância não demonstra identificação de todos os novos registros nem validação em uma nova população.

Os 120 controles de erro de digitação continuam sem recuperar o alvo. Com orçamento completo, as três estratégias recuperam 720/840, ou 85,7%, considerando todos os cenários.

## Ranking e tamanho das listas com orçamento de 100%

| Cenário (120 casos cada) | Top1 antes | Top1 depois | Média de candidatos antes | Média depois | Mediana depois |
|---|---:|---:|---:|---:|---:|
| Dados completos | 100.0% | 100.0% | 1.2 | 1.9 | 1.0 |
| Nome parcial com pistas | 56.7% | 0.0% | 598.5 | 6283.1 | 1253.5 |
| Primeiro nome sem pistas | 0.0% | 0.0% | 567.1 | 5986.9 | 1238.0 |
| Região incorreta | 100.0% | 100.0% | 1.3 | 2.6 | 1.0 |
| Ano incorreto | 90.0% | 85.0% | 1.3 | 1.9 | 1.0 |
| Homônimos | 44.2% | 38.3% | 2.5 | 3.1 | 2.0 |
| Erro de digitação | 0.0% | 0.0% | 0.0 | 0.0 | 0.0 |

**Top1 geral nos 720 recuperáveis: 65,1% → 53,9% (469 → 388 alvos em primeiro).** Incluindo os erros de digitação, top1 é 46,2% dos 840 casos.

No grupo de nome parcial com ano/região corretos, o alvo continua presente em todas as listas com cobertura completa, mas nenhum dos 120 ficou em primeiro. Apenas 19 ficaram no top5. As respostas passaram de aproximadamente 598 para 6.283 candidatos em média. No grupo sem pistas, top1 e top5 foram zero; o maior conjunto tinha 28.414 candidatos.

A queda mostra ambiguidade no algoritmo atual, mas também é sensível ao desempate técnico por ID. Os novos IDs FAKE-4f76... precedem os antigos FAKE-94b1... em ordem lexical; quando vários registros têm as mesmas evidências nominais, temporais e regionais, registros novos podem vir antes do alvo antigo por esse critério. Não se deve interpretar o ID como evidência de identidade nem o percentual como taxa de acerto para pessoas reais.

## Efeito da otimização

Foi otimizada a detecção de duplicatas: busca em conjunto para registros hasháveis, com preservação da igualdade de valores, ordem de inserção e fontes; o comportamento legado não hashável usa o caminho anterior. Regras de priorização, comparação nominal, verificações, orçamento e prazos permaneceram iguais. Os hashes do priorizador, comparador e rotas foram conferidos com a avaliação anterior.

As medições de tempo novas utilizam o núcleo otimizado. Portanto, a comparação temporal com a base anterior combina expansão de dados e mudança de implementação. Não isola o efeito do volume. A recuperação/ranking continua baseada no mesmo critério, e a reexecução controla as entradas e os alvos.

## Artefatos

- `comparacao/relatorio.md`: estratégias, orçamentos e ICs da reexecução.
- `comparacao/comparacao.json`: amostra exata, hashes e todas as execuções.
- `comparacao/execucoes.csv`: resultados por execução.
- `comparacao_escala.csv`: comparação de ranking e listas por cenário.
- `search_antes.py` e `search_otimizado.py`: versões do núcleo antes e depois da otimização.
