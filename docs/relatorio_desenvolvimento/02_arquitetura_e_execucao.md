# Arquitetura e execução da busca

## Organização da aplicação

A aplicação foi organizada em uma interface HTML, CSS e JavaScript, uma API FastAPI, um serviço de aplicação, um mecanismo de priorização e um orquestrador progressivo. O PostgreSQL armazena os dados sintéticos e o histórico das execuções. Essa divisão permite analisar separadamente entrada, planejamento, contato com fontes, comparação e persistência.

Na interface, o usuário escolhe o tipo de ato, a finalidade correspondente, o modo de busca e o orçamento de nós. Pode informar token sintético ou nome, com ano e região opcionais. O formulário apresenta exemplos conhecidos e permite recuperar uma execução pelo identificador.

A API valida a entrada antes de iniciar o trabalho. São rejeitados atos não suportados, finalidades incompatíveis, campos adicionais e valores fora dos limites. Nome e token não são aceitos simultaneamente na mesma nova consulta. Essas regras tornam o contrato da consulta explícito e reduzem interpretações ambíguas da entrada.

## Preparação e planejamento

O serviço lê o cadastro de nós habilitados, obtém a ordenação e carrega a rota do ato. A rota fornece os limites máximos. O orçamento solicitado pelo cliente pode reduzir o teto da execução, sem ampliá-lo além da política vigente.

Antes de consultar os registros, a aplicação persiste uma execução em andamento, com identificação, versão do conjunto de dados, políticas e fotografia dos nós. O histórico guarda a presença de nome ou token, mas não copia esses valores para o resultado persistido. Ano e região podem permanecer no contexto da execução; a minimização implementada não significa anonimização integral.

O priorizador padrão recebe consulta e metadados dos nós. Ele não consulta os registros nem conhece o ID-alvo utilizado pelo avaliador. Sua ordenação considera compatibilidade de ato, concordância regional e cobertura do período, nessa sequência, com desempate por ID. Pistas ausentes são neutras.

A ordenação é definida antes das rodadas. As respostas alteram a decisão de continuar ou encerrar, mas ainda não recalculam probabilidades ou prioridades dos nós restantes.

## Rodadas e orçamento

Na configuração atual, cada rodada contém até três nós. Há limite de concorrência quatro, embora o lote de três limite os contatos simultâneos usuais a três. O prazo global do orquestrador é de 5.000 ms e o timeout individual é de 800 ms.

O orçamento é calculado por arredondamento para cima da fração aplicada aos nós elegíveis. Com os 60 nós utilizados na avaliação, os limites são:

| Orçamento | Máximo de contatos | Nós que podem permanecer sem contato |
|---|---:|---:|
| 25% | 15 | 45 |
| 50% | 30 | 30 |
| 75% | 45 | 15 |
| 100% | 60 | 0 |

Erros e timeouts consomem tentativas. Portanto, um orçamento de 30 contatos não significa 30 respostas úteis. O prazo pode encerrar a execução antes de todos os contatos autorizados serem realizados.

## Consulta aos nós simulados

Os nós são adaptadores locais, com registros associados a seus IDs no mesmo PostgreSQL. Não existem 60 servidores HTTP independentes nesta PoC. Cada contato pode reproduzir resposta normal, indisponibilidade, erro, resposta parcial ou atraso.

No modo token, a leitura restringe registros por nó, ato e token. No modo pessoa, a aplicação lê registros do ato naquele nó e executa a comparação de nomes e pistas localmente. As operações utilizam conexões assíncronas canceláveis, para que o timeout consiga interromper a operação associada ao contato.

Esse arranjo permite verificar a lógica de uma federação, mas não mede efeitos de distância geográfica, políticas de sistemas independentes ou latência real entre serventias. Os tempos apresentados são os de uma execução local com fontes simuladas.

## Expansão e encerramento

Ao terminar uma rodada sem correspondência suficiente, o mecanismo verifica se ainda há orçamento e prazo para iniciar outra. Cada expansão registra a próxima rodada, os nós selecionados, os limites restantes e os motivos observados, como resposta vazia, falha ou candidatos não confirmados.

No modo token, uma correspondência de token e ato pode encerrar novas rodadas. A rodada corrente termina antes do encerramento, de modo que contatos já iniciados não são contados como evitados.

No modo pessoa, candidatos não encerram a busca. A execução continua até atingir o orçamento, esgotar o escopo ou alcançar o prazo. Isso explica por que as estratégias da comparação ampliada consultaram a mesma quantidade de nós no mesmo orçamento: o ganho medido foi recuperar mais alvos com aqueles contatos, e não uma parada automática já implementada.

## Persistência e recuperação

Ao final, o resultado e os eventos são gravados em transação. A recuperação pelo UUID lê esse envelope persistido e não refaz o trabalho. Consultas abandonadas durante uma interrupção são marcadas como inconclusivas na inicialização seguinte.

A auditoria tem um limite relevante: os eventos intermediários são persistidos junto ao resultado final. Uma falha abrupta antes dessa gravação pode perder os detalhes das rodadas. O sistema informa interrupção e métricas incompletas, em vez de reconstruir evidências que não foram salvas. A aplicação foi projetada para uma instância e um worker.

## Evidências relacionadas

- Código: [serviço](../../ref05/service.py), [orquestrador](../../ref05/search.py) e [API](../../ref05/api.py).
- [Desempenho e testes](08_desempenho_e_confiabilidade.md).
