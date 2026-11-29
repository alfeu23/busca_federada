# Relatório explicado do desenvolvimento e dos resultados

Esta coleção apresenta o projeto REF-05 em textos separados por tema, sem organização por slides. O objetivo é fornecer material de leitura e consulta para explicar o desenvolvimento, defender os resultados e reconhecer os limites da implementação.

Os textos usam o código e os artefatos já produzidos. Não houve uma nova carga ou nova avaliação durante sua elaboração. Os resultados mais recentes de recuperação são os da comparação ampliada com 840 alvos; os resultados de tempo integrado são os do benchmark HTTP com 504 medições.

## Documentos

| Arquivo | Conteúdo |
|---|---|
| [01 — Contexto e evolução](01_contexto_e_evolucao.md) | Problema, objetivo, etapas de desenvolvimento e mudança de uma demonstração inicial para aplicação avaliada |
| [02 — Arquitetura e execução](02_arquitetura_e_execucao.md) | Fluxo da consulta, componentes, orçamento, rodadas, persistência e limites da federação simulada |
| [03 — Rotas e verificações](03_rotas_verificacoes_e_explicacoes.md) | Diferenças entre atos, checklist, significado dos estados, explicações e controles parciais |
| [04 — Dados sintéticos e carga](04_dados_sinteticos_e_carga.md) | Formação dos 101.809 registros, campos ausentes, nomes repetidos e hipóteses do gerador |
| [05 — Metodologia de avaliação](05_metodologia_de_avaliacao.md) | Separação dos experimentos, amostragem, métricas, referências, denominadores e intervalos |
| [06 — Resultados de priorização](06_resultados_de_priorizacao.md) | Recuperação por orçamento, comparação entre estratégias, ganhos e prejuízo de pistas erradas |
| [07 — Identificação e dados escassos](07_identificacao_e_dados_escassos.md) | Top1, top5, tamanho das listas, homônimos, digitação e por que recuperar não basta |
| [08 — Desempenho e confiabilidade](08_desempenho_e_confiabilidade.md) | Tempos HTTP, ausência, falhas, histórico, interpretação do p95 e testes de regressão |
| [09 — Conclusões e REF-05](09_conclusoes_e_atendimento_ref05.md) | Atendimento ao enunciado, contribuição comprovada, lacunas e alcance das conclusões |

## Números de referência

- Base carregada: 101.809 registros de atos em 60 nós; não são 101.809 identidades consolidadas.
- Benchmark integrado: 504 medições HTTP, das quais 420 correspondem aos exemplos em quatro orçamentos.
- Comparação ampliada: 840 alvos distintos e 40.320 execuções do núcleo, com regras congeladas.
- Conjunto recuperável pelo comparador: 720 alvos; outros 120 são controles de erro de digitação.
- Recuperação por regras com 25% dos nós: 67,6% entre os 720 recuperáveis; 58,0% entre todos os 840.
- Recuperação com 100% dos nós: 100% entre os 720 recuperáveis; 85,7% entre todos os 840.
- Top1 com 100% dos nós: 65,1% entre os 720 recuperáveis; 55,8% entre todos os 840.
- Última execução registrada da suíte completa: 60 testes aprovados, sem testes ignorados.

Os percentuais não são intercambiáveis. O capítulo 05 explica os denominadores; o capítulo 07 explica a diferença entre ter o alvo na lista e identificar a pessoa correta. Para uma leitura centrada em resultados, comece pelos capítulos 06, 07 e 08 e depois consulte o método.

## Fontes principais

- [Relatório da comparação ampliada](../../output/comparacao_ampliada/relatorio.md).
- [Dados completos da comparação](../../output/comparacao_ampliada/comparacao.json).
- [Relatório HTTP](../../output/benchmark_100000/benchmark_100000.md).
- [Código do projeto](../../ref05).
