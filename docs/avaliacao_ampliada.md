# Avaliação ampliada da priorização REF-05

## Pergunta

Com o mesmo orçamento, ordenar nós por compatibilidade recupera mais registros-alvo
que consultar por ID crescente ou em ordem aleatória? Quanto esse efeito muda com
pistas ausentes/incorretas, homônimos e erros de digitação?

## Protocolo executável

O comando lê um snapshot consistente e somente leitura do PostgreSQL sintético já
carregado. Não altera registros, políticas, rotas, configurações dos nós ou histórico.
A busca subsequente ocorre em memória com o núcleo real, checklist v2 e respostas de
nós calculadas com a função de comparação de produção. Isto avalia a política; o
benchmark HTTP com 101.809 registros continua sendo a evidência de tempo integrado.

```sh
export DATABASE_URL="postgresql+psycopg://$(id -un)@127.0.0.1:55432/postgres"
python -m ref05.route_comparison
```

O histórico referenciado por `--exclude-report` deve existir no mesmo banco. Alvos
que apareceram nos resultados anteriores são excluídos da seleção. A semente de
seleção é 20261121, diferente da geração dos registros. As regras e o comparador
não foram treinados; são congelados antes da seleção, com hashes registrados.
Esta é uma reserva retrospectiva de alvos do mesmo gerador sintético; não constitui
validação em população externa ou prova de que o dataset nunca foi inspecionado.

São 840 alvos distintos, sem reposição entre grupos: 40 alvos para cada combinação
de três atos e sete cenários. Os cenários têm o mesmo peso por construção:

| Cenário | Nome | Pistas |
|---|---|---|
| Dados completos | Completo | Ano e região corretos |
| Nome parcial | Primeiro nome | Ano e região corretos |
| Sem pistas | Primeiro nome | Sem ano/região; fonte com pelo menos um desses campos ausente |
| Região incorreta | Completo | Região errada, ano correto |
| Ano incorreto | Completo | Ano errado, região correta |
| Homônimos | Nome completo repetido no mesmo ato | Sem ano/região |
| Erro de digitação | Completo com um caractere alterado | Ano e região corretos |

O erro de digitação é um controle conhecido de não recuperabilidade: o alvo não
satisfaz a comparação atual. Os relatórios incluem todos os casos e uma visão
explicitamente restrita aos 720 casos cujo alvo satisfaz a comparação. Uma média
desses cenários não estima a distribuição de dificuldades de usuários reais.

Cada caso é executado com orçamentos de 25%, 50%, 75% e 100%, nas estratégias:

- Fixa: ID crescente.
- Regras: implementação existente, que conhece apenas consulta e metadados dos nós.
- Aleatória: dez permutações por caso, com sementes reproduzíveis. Cada permutação
  é reutilizada nos quatro orçamentos, para manter prefixos comparáveis.

Total: 40.320 execuções do núcleo. Os nós simulados são saudáveis nesta comparação,
sem latência artificial. Todos usam os mesmos limites; falhas de rede e recuperação
de histórico já são cobertas pelo benchmark HTTP anterior.

## Métricas e unidade de análise

O alvo de referência é o ID usado para formular cada consulta, conhecido apenas
pelo avaliador. A resposta do nó é calculada a partir do conteúdo do snapshot e das
pistas da consulta, sem acesso a esse ID. O priorizador nunca recebe os registros.

- Recuperação do alvo: o ID conhecido apareceu nos candidatos?
- Top1 e top5: o alvo ficou no primeiro ou entre os cinco primeiros lugares?
- MRR: média do inverso da posição do alvo, zero quando ausente.
- Recall de candidatos: fração dos registros que satisfazem a regra local e foram
  recuperados. Não equivale a precisão de identificação civil.
- Nós, contatos evitados e bytes lógicos de requisição/resposta.
- Cobertura das etapas obrigatórias do checklist, sem confundir candidatos com confirmação.

As dez ordens aleatórias são promediadas **por alvo**. Portanto, não produzem dez
vezes mais casos independentes. Diferenças entre regras e cada referência são
estimadas em pares, com IC de 95% por bootstrap estratificado por ato e cenário,
com mil reamostragens dos alvos. Intervalos são exploratórios e não possuem ajuste
para múltiplas comparações. No nível de um cenário, cada ato contribui com 40 casos.

## Limites relevantes

Busca por pessoa consome todo o orçamento mesmo ao recuperar candidatos. Assim,
ao mesmo orçamento, as estratégias consultam a mesma quantidade de nós. Eventual
ganho está na cobertura alcançada por esses contatos; não comprova parada adaptativa.

Todos os nós deste dataset cobrem 2000–2026; a pista de período não discrimina nós.
Ano ainda participa do ranking de candidatos. Região do registro gerado tende a
coincidir com a do nó: isso favorece a utilidade de pistas regionais corretas e é
uma hipótese explícita do gerador. O cenário de região incorreta testa essa fragilidade.

As buscas por pessoa continuam inconclusivas e sem identidade confirmada, mesmo
com o alvo em primeiro lugar. Falhas de invariantes, cobertura incompleta com 100%
ou confirmações indevidas são registradas como violações e fazem o comando falhar.

## Artefatos

Resultados em `output/comparacao_ampliada`:

- `relatorio.md`: tabelas comparativas e interpretação do protocolo.
- `comparacao.json`: manifesto, hashes, amostra, resultados individuais e intervalos.
- `execucoes.csv`: uma linha por execução do núcleo.
- `resumo.csv`: métricas por estratégia, cenário e orçamento.
- `diferencas_pareadas.csv`: diferenças e ICs pareados.

O arquivo de amostra contém IDs e hash do nome consultado; nomes e tokens não são
copiados para os relatórios. Snapshot e versões permitem reproduzir a seleção.
