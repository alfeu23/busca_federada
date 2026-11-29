# Avaliação após a carga de 1 milhão de registros

Foram acrescentados 1.000.000 de registros ao PostgreSQL local persistente `.local-pg`, porta 55432, preservando os anteriores: **1.101.809 registros em 60 nós**. O volume Docker não foi alterado. A carga foi conferida em `carga.json`.

## Execuções concluídas

- 62 testes de regressão aprovados, sem skips, em banco temporário isolado (`regressao.log`).
- 40.320 execuções comparativas: as mesmas 840 consultas anteriores, com regras, ordem fixa e dez ordens aleatórias.
- 756 medições HTTP: 420 dos exemplos anteriores, 252 dos novos exemplos e 84 de ausência, falhas, validação e histórico.
- Zero divergências verificadas no benchmark HTTP e zero violações no ensaio comparativo. Os nove encerramentos pelo prazo global foram induzidos nos testes de falha.

## Tempo HTTP nos mesmos exemplos anteriores

| Orçamento | Média antes, 101.809 registros | Média atual, 1.101.809 registros | p95 atual |
|---|---:|---:|---:|
| 25% | 58.5 ms | 368.8 ms | 613.1 ms |
| 50% | 108.6 ms | 706.5 ms | 1055.3 ms |
| 75% | 148.7 ms | 922.7 ms | 1336.9 ms |
| 100% | 176.5 ms | 1015.2 ms | 1494.9 ms |

Nas 672 consultas dos exemplos antigos e novos, a média foi 854.1 ms. As medições são locais, sequenciais e incluem gravação final; não são teste de múltiplos usuários.

## Recuperação e identificação

A recuperação do alvo permaneceu igual nas consultas repetidas: 67,6%, 86,4%, 96,7% e 100% nos quatro orçamentos, considerando os 720 casos sem erro de digitação. Os 120 controles de digitação continuam sem recuperação. Incluindo-os, o resultado em cobertura completa é 85,7%.

Com cobertura completa, o alvo em primeiro lugar caiu de **65,1% para 53,9%** entre os 720 recuperáveis. No grupo de nome parcial com ano/região corretos, top1 caiu de 56,7% para zero, com média de 6.283 candidatos. O desempate técnico por ID também afeta esse resultado: novos IDs podem preceder os antigos quando há empate de evidências.

Foi otimizada apenas a deduplicação em memória, preservando igualdade, ordem e fontes. Uma sondagem por nome comum passou de 5.696 ms com apenas 21 nós, interrompida por prazo, para 1.397 ms com os 60 nós. São sondagens únicas, não uma estimativa estatística de aceleração. Regras de ranking, roteamento, prazo e orçamento não foram ampliadas.

A comparação temporal antes/depois combina crescimento da base e otimização do núcleo; não isola somente o efeito de volume. A reexecução usa os mesmos alvos, não uma nova amostra reservada. Não demonstra identificação de todos os novos registros.

## Arquivos

- [Benchmark HTTP completo](http/benchmark_1000000.md).
- [Tempos de cada caso](http/benchmark_casos.md).
- [Recuperação e identificação explicadas](recuperacao_e_identificacao.md).
- [Comparação entre estratégias](comparacao/relatorio.md).
- [Carga conferida](carga.json).
- [Log dos 62 testes](regressao.log).
- [Manifesto e exemplos do milhão](../pessoas_teste_1000000.md).
