# Benchmark HTTP — banco com 1,101,809 registros

Banco: 1,101,809 registros; 60 nós. 56 exemplos × 4 orçamentos × 3 repetições, além de ausência, falhas, validação e histórico.

| Família | Orçamento | Execuções | Média (ms) | Mediana (ms) | p95 (ms) | Máximo (ms) | Divergências |
|---|---:|---:|---:|---:|---:|---:|---:|
| exemplos | 0.25 | 105 | 368.8 | 423.8 | 613.1 | 637.2 | 0 |
| exemplos | 0.5 | 105 | 706.5 | 894.9 | 1055.3 | 1100.7 | 0 |
| exemplos | 0.75 | 105 | 922.7 | 1190.5 | 1336.9 | 1437.1 | 0 |
| exemplos | 1.0 | 105 | 1015.2 | 1312.3 | 1494.9 | 1545.8 | 0 |
| exemplos_novo_lote | 0.25 | 63 | 492.6 | 458.2 | 658.3 | 672.7 | 0 |
| exemplos_novo_lote | 0.5 | 63 | 960.5 | 950.0 | 1101.8 | 1132.5 | 0 |
| exemplos_novo_lote | 0.75 | 63 | 1254.3 | 1256.2 | 1408.5 | 1489.8 | 0 |
| exemplos_novo_lote | 1.0 | 63 | 1381.3 | 1383.4 | 1541.0 | 1550.2 | 0 |
| ausencia | 0.25 | 9 | 28.6 | 28.1 | 30.6 | 30.6 | 0 |
| ausencia | 1.0 | 9 | 98.6 | 98.7 | 100.2 | 100.2 | 0 |
| falhas | 1 | 45 | 1240.2 | 99.8 | 5007.9 | 5008.6 | 0 |
| validacao | — | 15 | 0.6 | 0.6 | 1.0 | 1.0 | 0 |
| validacao | 1.1 | 3 | 0.5 | 0.5 | 0.6 | 0.6 | 0 |
| historico | — | 3 | 2.3 | 2.2 | 2.7 | 2.7 | 0 |

Total: 756 medições; divergências: 0; prazo global atingido: 9.

Tempos são de HTTP local completo, incluindo gravação final. CSV/JSON contêm tempo do núcleo e do serviço quando disponíveis. Aquecimento excluído; sem teste de carga concorrente. Configurações dos nós restauradas ao final.

Exemplos: nove tokens, cinco casos de pessoa da interface, 21 exemplos do lote principal e 21 adicionais. Falhas artificiais são cenários esperados, não erros de infraestrutura. Não há alegação de cobertura de todas as entradas possíveis. Recall usa referência calculada sobre todo o banco antes das medições. Uma pessoa continua inconclusiva mesmo com recall completo.
