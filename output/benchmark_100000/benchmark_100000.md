# Benchmark HTTP com lote de 100.000 registros

Banco: 101,809 registros; 60 nós. 35 exemplos × 4 orçamentos × 3 repetições, além de ausência, falhas, validação e histórico.

| Família | Orçamento | Execuções | Média (ms) | Mediana (ms) | p95 (ms) | Máximo (ms) | Divergências |
|---|---:|---:|---:|---:|---:|---:|---:|
| exemplos | 0.25 | 105 | 58.5 | 66.3 | 81.3 | 84.4 | 0 |
| exemplos | 0.5 | 105 | 108.6 | 130.9 | 144.0 | 146.2 | 0 |
| exemplos | 0.75 | 105 | 148.7 | 182.0 | 195.8 | 227.7 | 0 |
| exemplos | 1.0 | 105 | 176.5 | 216.2 | 230.7 | 296.7 | 0 |
| ausencia | 0.25 | 9 | 29.9 | 29.8 | 31.4 | 31.4 | 0 |
| ausencia | 1.0 | 9 | 101.8 | 102.0 | 103.5 | 103.5 | 0 |
| falhas | 1 | 45 | 1243.4 | 102.9 | 5008.7 | 5009.4 | 0 |
| validacao | — | 15 | 0.8 | 0.7 | 1.4 | 1.4 | 0 |
| validacao | 1.1 | 3 | 0.8 | 0.8 | 1.1 | 1.1 | 0 |
| historico | — | 3 | 2.7 | 2.7 | 2.8 | 2.8 | 0 |

Total: 504 medições; divergências: 0; prazo global atingido: 9.

Tempos são de HTTP local completo, incluindo gravação final. CSV/JSON contêm tempo do núcleo e do serviço quando disponíveis. Aquecimento excluído; sem teste de carga concorrente. Configurações dos nós restauradas ao final.

Os 35 exemplos são os nove tokens, cinco casos de pessoa da interface e 21 exemplos do lote. Falhas artificiais são cenários esperados, não erros de infraestrutura. Não há alegação de cobertura de todas as entradas possíveis. Recall usa referência calculada sobre todo o banco antes das medições. Uma pessoa continua inconclusiva mesmo com recall completo.

## Carga e ambiente desta execução

Os 100.000 registros foram carregados no banco persistente `.local-pg`, na porta
55432, preservando a carga anterior: **101.809 registros e 60 nós**. A contagem por
prefixo do lote confirmou os 100.000 registros. Ao final, todos os 60 nós estavam
novamente normais, com atraso de 2 ms.

A API usou priorização por regras, Python 3.13 e PostgreSQL 14.24 local. Docker
Desktop não disponibilizou o daemon; esta medição e carga não utilizaram o volume
Docker. A API local foi deixada em execução em http://127.0.0.1:8000.

A suíte de regressão teve **54 testes aprovados, sem skips**, executados em outro
PostgreSQL temporário isolado, sem modificar o banco carregado. Log: `regressao.log`.

Nas 420 medições dos exemplos: média **123,1 ms**, mediana **130,8 ms**, p95
**224,8 ms**, máximo **296,7 ms**. Não houve timeout nessas consultas. Com orçamento
100%, todos os candidatos da referência foram recuperados nos casos avaliados.
Os nove encerramentos por prazo global foram induzidos nos cenários de falha.

Para consultar cada cenário, veja `benchmark_casos.md`; para analisar cada repetição,
use `benchmark_100000.csv` ou `benchmark_100000.json`. Três repetições por cenário
são evidência preliminar, sem intervalos de confiança ou garantia de desempenho
em rede real e sob múltiplos usuários. Jev externo não foi chamado.

## Reproduzir

Com o mesmo banco local e a API em execução, no ambiente Python com dependências:

```sh
export DATABASE_URL="postgresql+psycopg://$(id -un)@127.0.0.1:55432/postgres"
python -m ref05.benchmark --bundle output/pessoas_teste_100000.json --output output/benchmark_100000_nova_execucao --repeats 3
```

O benchmark usa transações para configurar falhas temporárias e restaura a
configuração dos nós em `finally`. Execute em ambiente local de teste sem consultas
simultâneas de outros usuários. Ele acrescenta execuções ao histórico.
