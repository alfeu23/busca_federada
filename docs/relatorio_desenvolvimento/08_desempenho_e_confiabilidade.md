# Desempenho, falhas e confiabilidade funcional

## Ambiente e alcance das medições

Os testes de desempenho utilizaram a API FastAPI em execução local, com priorização por regras e PostgreSQL 14.24. O ambiente Python utilizado foi 3.13. O banco continha 101.809 registros em 60 nós simulados no mesmo sistema.

A API não enviou consultas para uma rede real de serventias. Os contatos foram leituras locais, com atraso padrão configurado de 2 ms nos nós. As medições não demonstram latência de uma federação geograficamente distribuída ou capacidade de atender vários usuários ao mesmo tempo.

O tempo HTTP foi medido no cliente e incluiu a espera pela execução e a gravação final do resultado. Esse tempo é diferente da métrica interna do orquestrador, que mede apenas sua parte do trabalho. Preparação, persistência e transporte não podem ser atribuídos integralmente ao núcleo de busca.

## Resultados das consultas normais

Foram realizadas 420 medições dos 35 exemplos em quatro orçamentos, com três repetições por combinação. A distribuição foi de 105 medições por orçamento.

| Orçamento | Média | Mediana | p95 | Máximo |
|---|---:|---:|---:|---:|
| 25% | 58,5 ms | 66,3 ms | 81,3 ms | 84,4 ms |
| 50% | 108,6 ms | 130,9 ms | 144,0 ms | 146,2 ms |
| 75% | 148,7 ms | 182,0 ms | 195,8 ms | 227,7 ms |
| 100% | 176,5 ms | 216,2 ms | 230,7 ms | 296,7 ms |

Considerando os quatro orçamentos, a média foi de 123,1 ms, a mediana de 130,8 ms e o p95 de 224,8 ms. Não houve timeout nesses exemplos. O p95 corresponde a um valor abaixo do qual ficaram pelo menos aproximadamente 95% das observações, conforme o método de posto mais próximo usado no benchmark. Não é o pior tempo nem uma garantia para toda consulta futura.

O crescimento do tempo com o orçamento é coerente com o aumento dos contatos. Porém, as médias combinam modos de busca diferentes: tokens podem encerrar em rodadas iniciais, enquanto consultas por pessoa continuam até o limite. Assim, a média de um orçamento não descreve exclusivamente uma varredura de 15, 30, 45 ou 60 nós por nome.

## Ausência de registro e cobertura do escopo

Os testes de ausência utilizaram tokens sem correspondência. Com orçamento parcial, a execução precisou permanecer inconclusiva porque parte dos nós não foi consultada. Com cobertura completa e respostas normais, foi possível declarar ausência no escopo.

Nos casos medidos, a média foi de 29,9 ms para ausência com 25% de orçamento e de 101,8 ms com 100%. Essa diferença não deve ser interpretada como melhora ao desistir cedo: os dois resultados têm força de conclusão diferente. O primeiro informa limite atingido; o segundo, ausência no escopo consultado sem falhas.

## Falhas controladas

O benchmark completo teve 504 medições, incluindo 45 execuções de falhas nos três atos. Foram simuladas indisponibilidade, erro, resposta parcial, timeout individual e esgotamento do prazo global. As configurações originais dos nós foram restauradas ao término.

Os nove casos que forçaram o prazo global encerraram em torno de cinco segundos. O máximo observado no conjunto foi de 5.009,4 ms. Uma pequena diferença além do limite nominal é compatível com encerramento, limpeza e persistência fora do trecho exato coberto pelo prazo.

A média dos casos de falha foi de 1.243,4 ms e o p95 de 5.008,7 ms. Esses valores não devem ser combinados com as consultas normais para afirmar que o serviço normalmente demora cinco segundos. São situações produzidas justamente para exercitar limites e verificar respostas inconclusivas.

## Validação e recuperação de histórico

Foram medidas entradas com token inválido, ano fora dos limites, finalidade incompatível, orçamento inválido, conflito entre token e pessoa e campos adicionais. As respostas foram rejeitadas com HTTP 422. Os tempos ficaram próximos ou abaixo de 1 ms na maioria das medições locais; isso mede rejeição de entrada, não recuperação de registros.

A recuperação de três resultados persistidos apresentou média de 2,7 ms. O histórico retorna uma execução existente, sem refazer a busca. Sua latência é, portanto, naturalmente diferente da criação de uma nova consulta.

## O que significa não ter divergências

As 504 medições não apresentaram divergências em relação às expectativas verificadas pelo benchmark. Isso inclui falhas esperadas: um timeout deliberado, devolvido como inconclusivo, é um comportamento correto do teste, não um sucesso de localização.

Esse resultado não significa ausência universal de defeitos. Significa que, nas entradas e condições executadas, o código produziu os estados e as propriedades esperados. Também não significa que todos os registros foram identificados corretamente ou que o sistema nunca retornará um candidato inadequado.

## Regressão automatizada

Após a inclusão do avaliador ampliado, a suíte completa passou com 60 testes e sem testes ignorados. A execução utilizou outro PostgreSQL temporário isolado, preservando a base carregada com 101.809 registros.

As verificações abrangem contrato da API, rotas, orçamento, concorrência, timeout, checklist, comparação de nomes, geração e carga, persistência, recuperação após reinicialização, erros sanitizados e o próprio método de avaliação. Testar o avaliador é importante para não produzir um ganho artificial por contagem incorreta das sementes aleatórias ou inclusão indevida do ID-alvo nas respostas.

Os resultados apresentados aqui foram lidos dos artefatos dessas execuções. A elaboração desta documentação não realizou um novo benchmark nem uma nova carga.

## Evidências relacionadas

- [Relatório HTTP completo](../../output/benchmark_100000/benchmark_100000.md).
- [Medições individuais em CSV](../../output/benchmark_100000/benchmark_100000.csv).
- [Log da suíte com 60 testes](../../output/comparacao_ampliada/regressao.log).
