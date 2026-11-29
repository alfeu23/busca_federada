# Metodologia e interpretação das métricas

## Por que foram realizadas avaliações diferentes

O desenvolvimento exigiu responder a perguntas diferentes. A API responde corretamente e preserva o resultado? O tempo cresce ao ampliar o orçamento? As regras recuperam mais alvos que outras ordens? O registro correto aparece apenas na lista ou também em primeiro lugar?

Um único percentual não responde a todas essas perguntas. Por isso, os resultados foram separados em teste funcional, benchmark HTTP e comparação ampliada de recuperação. A suíte automatizada complementa essas avaliações, verificando comportamentos e regressões do código.

## Benchmark HTTP integrado

O benchmark foi executado contra a API local e o banco carregado com 101.809 registros. Utilizou 35 exemplos: nove consultas por token, cinco consultas por pessoa da interface e 21 consultas do lote adicional. Cada exemplo foi executado em quatro orçamentos e com três repetições, totalizando 420 medições dos exemplos.

Foram acrescentados cenários de ausência, fonte indisponível, erro, resposta parcial, timeout, prazo global, entrada inválida e recuperação de histórico. O conjunto completo chegou a 504 medições. O tempo foi medido no cliente HTTP, incluindo a resposta e a persistência final. Uma consulta inicial de aquecimento foi excluída das estatísticas.

As três repetições fornecem observações de tempo para a mesma entrada; não equivalem a três casos independentes de identidade. O benchmark também não executou vários usuários ao mesmo tempo. Seus números descrevem o ambiente local e as consultas medidas.

## Comparação ampliada

A avaliação ampliada leu um snapshot consistente do PostgreSQL em uma transação somente leitura. A busca posterior foi executada em memória, usando o núcleo real, a comparação de produção e as verificações v2. As respostas dos nós foram previamente construídas a partir dos registros do snapshot, sem acesso ao ID-alvo para decidir o que responder.

Isso permite comparar a política com controle sobre as mesmas fontes e dados. Entretanto, os tempos do núcleo em memória não substituem os tempos HTTP. Essa avaliação não é um segundo teste de desempenho da rede ou do PostgreSQL.

Foram selecionados 840 alvos distintos, com 40 casos para cada combinação de três atos e sete cenários. A seleção não reutilizou os 866 IDs já vistos nos resultados anteriores. Não houve treinamento ou ajuste das regras após observar os resultados. Sementes, hashes dos componentes e identificação da amostra foram registrados.

| Cenário | Casos | Informação disponível |
|---|---:|---|
| Dados completos | 120 | Nome completo, ano e região corretos |
| Nome parcial | 120 | Primeiro nome, ano e região corretos |
| Sem pistas | 120 | Primeiro nome sem ano/região; fonte com pelo menos um desses campos ausente |
| Região incorreta | 120 | Nome completo e ano correto, região errada |
| Ano incorreto | 120 | Nome completo e região correta, ano errado |
| Homônimos | 120 | Nome completo repetido no mesmo ato, sem ano/região |
| Erro de digitação | 120 | Nome completo com um caractere alterado, ano e região corretos |

## Estratégias e igualdade de condições

A ordem fixa consulta os nós em ID crescente. A estratégia por regras utiliza o priorizador já implementado. A referência aleatória utiliza dez permutações por caso, com sementes reproduzíveis. A mesma permutação é reutilizada nos quatro orçamentos daquele caso.

As estratégias têm o mesmo teto de contatos, tamanho de lote, concorrência e prazo. Não foram introduzidas falhas ou atrasos artificiais nesse ensaio. A verdade de referência é conhecida apenas pelo avaliador; o priorizador não recebe o ID-alvo ou o conteúdo dos registros.

Cada caso produz quatro execuções fixas, quatro por regras e quarenta aleatórias. Assim, 840 × 48 resulta em 40.320 execuções. As dez ordens aleatórias são agregadas por alvo antes das comparações, evitando tratá-las como dez vezes mais pessoas ou casos independentes.

## O significado das métricas

**Recuperação do alvo** verifica se o ID conhecido do registro apareceu na resposta. É a medida mais direta para saber se a busca conseguiu incluir o registro pretendido entre os candidatos.

**Top1** verifica se esse alvo ficou na primeira posição. **Top5** verifica se ficou entre os cinco primeiros. **MRR** é a média do inverso da posição do alvo, atribuindo zero quando ele não aparece. Essas métricas distinguem inclusão na lista e qualidade da ordenação.

**Recall de candidatos** mede a fração dos registros que satisfazem a regra de comparação recuperada pela busca. Essa referência é útil para cobertura operacional, mas utiliza o mesmo critério textual do sistema. Não deve ser interpretada como validação independente de identidade civil ou como precisão semântica dos candidatos.

**Nós consultados** e **bytes lógicos** medem contatos e volume de mensagens. Bytes não incluem cabeçalhos HTTP/TCP. O percentual de contatos evitados não é uma medida completa de privacidade: um único contato pode transmitir pistas identificáveis.

**Cobertura das verificações obrigatórias** indica quantas etapas do checklist foram concluídas. Recuperar um alvo em modo pessoa não conclui automaticamente a etapa de identificação.

## Dois denominadores que precisam permanecer explícitos

Em 720 consultas, o alvo satisfaz o comparador atual de nomes. Nos 120 controles de erro de digitação, o caractere alterado impede essa correspondência. Foram publicados resultados tanto para todos os 840 casos quanto para os 720 recuperáveis pelo comparador.

Excluir o controle para estudar roteamento é legítimo quando a exclusão é declarada; apresentar o resultado como recuperação de todos os 840 não seria. Por isso, com orçamento completo, 100% se refere aos 720 casos recuperáveis, enquanto 85,7% se refere a todos os 840.

## Incerteza e limites estatísticos

As diferenças entre regras e referências foram calculadas em pares para os mesmos alvos. Os intervalos de 95% utilizaram bootstrap estratificado por cenário e ato, com mil reamostragens. Esses intervalos são exploratórios e não possuem correção para múltiplas comparações.

A amostra tem quotas iguais de dificuldade e vem da mesma família sintética. Ela não representa a frequência de erros, pistas ausentes ou homônimos no mundo real. Os intervalos não transformam o experimento em uma estimativa de desempenho para uma população externa. A amostra também já foi observada: ajustes futuros precisam de nova reserva para avaliação final.

## Evidências relacionadas

- [Protocolo executável](../avaliacao_ampliada.md).
- [Código do avaliador](../../ref05/route_comparison.py).
- [Resultados e intervalos](../../output/comparacao_ampliada/relatorio.md).
