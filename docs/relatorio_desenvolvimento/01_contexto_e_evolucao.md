# Contexto, objetivo e evolução do desenvolvimento

## Problema que orientou o projeto

A REF-05 apresenta um problema de planejamento de busca em uma federação: cada tipo de ato pode exigir fontes e verificações diferentes, e consultar indiscriminadamente todos os nós aumenta o número de contatos, o custo operacional e a circulação de informações. A proposta é decidir onde começar, quais limites respeitar e quando ampliar o escopo consultado.

O projeto foi desenvolvido como uma prova de conceito local para nascimento, casamento e óbito. A federação é representada por nós simulados e os registros são exclusivamente sintéticos. Isso permitiu construir situações controladas, saber em qual nó um registro deveria estar e observar se a estratégia de busca conseguia recuperá-lo.

Uma distinção se tornou central durante o desenvolvimento: localizar o registro-alvo entre os candidatos não equivale a determinar com segurança qual pessoa corresponde à consulta. O sistema avançou na primeira tarefa, mas os resultados mostram limites claros na segunda, sobretudo quando faltam ano, região e partes do nome.

## Construção do núcleo de busca

A primeira parte do desenvolvimento concentrou-se no mecanismo progressivo: receber uma consulta, carregar uma rota, estabelecer o conjunto de nós elegíveis e executar contatos em rodadas. O orçamento limita as tentativas; o prazo global e o timeout individual impedem que uma fonte lenta mantenha a busca indefinidamente em execução.

O núcleo também precisou distinguir resultados que, em uma apresentação simplificada, poderiam parecer iguais. Uma resposta vazia de uma fonte é diferente de uma fonte indisponível. Uma consulta interrompida antes de cobrir o escopo não permite concluir que o registro inexiste. Uma etapa não executada não pode aparecer como verificação concluída. Esses estados foram incorporados ao resultado e à auditoria.

A demonstração inicial com três rotas estabeleceu o comportamento mínimo exigido pela REF-05: em nascimento, uma falha e uma evidência insuficiente na primeira rodada provocam expansão; o registro é localizado na rodada seguinte. A implementação não apenas retorna um registro, mas preserva os motivos que levaram à expansão.

## Evolução para aplicação persistente

O núcleo foi integrado a uma API FastAPI e a uma interface web. O PostgreSQL passou a armazenar cadastro dos nós, registros, execuções e eventos de auditoria. Cada execução tem um identificador que permite recuperar seu resultado posteriormente, sem repetir a busca.

A aplicação passou a registrar uma fotografia dos metadados e das políticas utilizados na execução. Isso é importante porque uma consulta antiga precisa continuar explicável mesmo que a configuração dos nós seja modificada posteriormente. A versão da rota e a ordem adotada fazem parte desse contexto persistido.

O modo inicial utilizava tokens sintéticos para verificar correspondência. Depois foi acrescentada a busca por dados parciais da pessoa, com comparação local de nome, ano e região. Os dois modos têm significados diferentes: o token pode produzir uma correspondência sintética considerada suficiente pela regra do protótipo; o nome parcial produz candidatos e mantém o resultado inconclusivo.

## Adequação das rotas e da explicação

As rotas v2 introduziram verificações específicas por ato e uma apresentação mais clara de checklist, pendências, fontes e decisões de expansão. O resultado passou a separar explicitamente localização e conclusão das verificações obrigatórias.

Essa mudança permitiu representar um caso importante: o sistema encontra um registro de óbito pelo token, mas não tem evidência temporal suficiente para concluir a rota. O resultado de localização permanece válido dentro da regra sintética, enquanto a pendência continua visível. A aplicação evita transformar a existência de um candidato em prova de todas as verificações.

## Evolução da avaliação

A escala dos dados aumentou até a carga de 100.000 registros adicionais, totalizando 101.809 registros em 60 nós. Sobre essa base foram realizadas 504 medições HTTP, incluindo exemplos, ausência, falhas, validação e recuperação de histórico.

A avaliação de qualidade também foi ampliada. Os primeiros resultados de identificação vinham de uma amostra pequena de 20 consultas por nome com alvo conhecido. Posteriormente foram selecionados 840 alvos distintos, com sete cenários e comparação entre três estratégias. Essa segunda avaliação produziu 40.320 execuções do núcleo e evidenciou limitações que a amostra inicial não representava adequadamente.

Por isso, os números das duas etapas não devem ser tratados como se fossem o mesmo experimento. O desempenho integrado da API é sustentado pelo benchmark HTTP; as conclusões mais abrangentes sobre recuperação e ranking são sustentadas pela comparação ampliada.

## Resultado do desenvolvimento

A contribuição concretizada foi uma aplicação executável de busca federada simulada, com rotas por ato, limites explícitos, expansão rastreável e avaliação reproduzível. O projeto também produziu evidência de que o roteamento melhora a recuperação sob orçamento restrito, mas não resolve a identificação de pessoas com informação extremamente escassa.

Essa delimitação é parte do resultado do trabalho. A implementação não esconde situações inconclusivas e a avaliação identifica tanto ganhos quanto falhas, permitindo explicar o que foi alcançado e o que ainda não foi demonstrado.

## Evidências relacionadas

- [Arquitetura e execução](02_arquitetura_e_execucao.md).
- [Método de avaliação](05_metodologia_de_avaliacao.md).
- [Conclusões e atendimento à REF-05](09_conclusoes_e_atendimento_ref05.md).
