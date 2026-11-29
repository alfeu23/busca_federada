# Conclusões, contribuição e atendimento à REF-05

## O que foi realizado

O trabalho produziu uma prova de conceito executável de busca federada progressiva por tipo de ato. A aplicação recebe uma consulta, carrega uma rota versionada, ordena nós, executa rodadas sob limites explícitos e apresenta resultado, checklist, fontes e justificativas de expansão.

A entrega demonstrável da REF-05 está presente: há três rotas executáveis e um caso em que a busca começa em poucos nós, encontra falha ou evidência insuficiente e expande com explicação. A implementação também inclui persistência, recuperação de histórico, dados sintéticos em maior escala e avaliação reproduzível.

O atendimento não é integral a todo o fluxo sugerido e a todos os controles do enunciado. A ordenação não utiliza probabilidades calibradas nem é atualizada depois de cada rodada. As verificações por ato são acadêmicas e não implementam um procedimento civil completo. A federação permanece simulada.

## Correspondência entre proposta e implementação

| Elemento da REF-05 | Situação | Evidência e limite |
|---|---|---|
| Identificar ato, finalidade e dados disponíveis | Implementado | Contrato da API e dois modos de consulta; não verifica legitimidade real de uma finalidade declarada |
| Rotas versionadas com etapas e condições | Implementado para a PoC | Catálogo v2, checklist e verificações por ato; não é motor de workflow genérico |
| Priorizar fontes compatíveis | Implementado por regras | Comparação entre estratégias mostrou ganho na base sintética; pistas erradas podem prejudicar |
| Estimar probabilidades por nó | Não demonstrado | Ordenação por compatibilidade não equivale a probabilidade calibrada |
| Consultas progressivas com limites | Implementado | Rodadas, orçamento de contatos, concorrência e prazos |
| Atualizar probabilidades após respostas | Não implementado | Respostas orientam continuação/encerramento, mas não reordenam os nós restantes |
| Checklist, pendências, fontes e expansão explicada | Implementado | Resultado persistido e interface apresentam essas informações |
| Evitar ampliação silenciosa por nova rota | Parcial | Contratos validados, limites por versão e testes; sem governança completa de publicação de políticas |
| Impedir varredura da federação | Não atendido de forma geral | Há limite por consulta, mas 100% é permitido e não há controle acumulado por usuário |
| Diferenciar ausência, falha e não execução | Implementado | Estados distintos e encerramento inconclusivo quando faltam evidências |
| Regressão de rotas e do núcleo | Implementado | Suíte com 60 testes na última execução registrada |
| Federação real e autorização por usuário | Não implementado | Nós locais e ausência de autenticação/autorização individual |

O recorte mais diretamente atendido é o de rotas declarativas por ato e busca minimizada com orçamento e explicação. A possibilidade de usar outras ferramentas mencionadas no enunciado não implica que todas sejam necessárias para essa PoC. Entretanto, funcionalidades ausentes não devem ser apresentadas como concluídas apenas porque existe uma integração ou uma estrutura preparada.

## Evidência favorável principal

A avaliação ampliada mostrou que a ordem dos contatos faz diferença quando o orçamento é restrito. Nos 720 casos em que o nome permite correspondência, regras recuperaram 67,6% dos alvos com 25% dos nós, contra 44,0% na ordem fixa. A diferença pareada de 23,6 pontos percentuais teve IC exploratório de 95% entre 20,8 e 26,4 pontos.

O ganho diminui quando o orçamento cresce: em 75%, regras alcançaram 96,7% contra 94,4% na fixa; em 100%, todas chegaram aos mesmos alvos. Esse comportamento é coerente com a proposta de melhorar a ordem de consulta, sem alegar que ela cria informação adicional.

O resultado precisa ser apresentado junto às hipóteses do gerador. Região correta é uma pista especialmente forte nesta base. A associação entre região do registro e região do nó é construída na geração, e os períodos declarados não discriminam os anos de consulta.

## Resultado negativo principal

Com região incorreta e orçamento de 25%, regras recuperaram 20% dos alvos, contra 43,3% na fixa. Isso mostra que priorizar uma pista sem representar sua incerteza pode consumir o orçamento em fontes pouco úteis.

A avaliação também demonstrou que informação extrema ausente compromete o ranking. No grupo de primeiro nome sem ano ou região, todos os 120 alvos apareceram com cobertura completa, mas nenhum ficou em primeiro. As listas eram grandes, e devolver o alvo entre centenas de registros não resolveu a identificação.

Nenhum dos 120 controles de digitação foi recuperado. Esse limite permanece mesmo consultando toda a federação, porque pertence ao comparador de nomes. Ao incluir todos os cenários, a recuperação com orçamento completo é 85,7%, não 100%.

## Identificação de pessoas e escopo do trabalho

O texto da REF-05 enfatiza planejamento de fontes, rotas, limites e expansão. Não exige explicitamente identificação inequívoca sob ausência extrema de dados. Por esse texto, a PoC realiza uma parte concreta e demonstrável do trabalho proposto.

Se a identificação com informação extremamente escassa foi estabelecida separadamente como objetivo central, esse objetivo não foi atendido pela implementação atual. O sistema não possui evidências suficientes para distinguir vários candidatos nem um modelo de resolução de identidade validado para essa tarefa.

Essa distinção deve orientar a conclusão: houve desenvolvimento e avaliação de busca federada com orçamento; não houve comprovação de identificação automática confiável. O fato de o modo pessoa se abster de confirmar evita uma afirmação indevida, mas não resolve a lacuna funcional.

## Conclusão sustentada pelos resultados

A PoC demonstrou que uma ordem orientada por metadados pode aumentar a recuperação de registros-alvo sob orçamento restrito em uma base sintética. Também demonstrou falhas relevantes diante de pistas incorretas, nomes imprecisos e informação insuficiente para desambiguação.

Os tempos HTTP foram baixos no ambiente local medido, e a suíte de testes verificou os comportamentos previstos. Esses resultados sustentam uma apresentação acadêmica sobre planejamento, minimização de contatos e explicabilidade, com limites de identidade reconhecidos.

A avaliação não sustenta alegações de identificação civil, conformidade completa, robustez a qualquer entrada ou operação pronta para produção. A separação entre resultados demonstrados e capacidades ainda ausentes é essencial para apresentar o trabalho com precisão.

## Direções reveladas pela avaliação

Os resultados apontam três frentes diferentes: representar confiança nas pistas para reduzir o prejuízo de uma região errada; ampliar a comparação nominal para lidar com grafia imprecisa; e incorporar evidências discriminantes para resolver identidade. Essas frentes não são equivalentes e precisam de métricas próprias.

Uma melhoria no comparador deve medir candidatos indevidos, além de recuperação. Uma nova política de nós deve ser comparada sob os mesmos limites. Uma tentativa de identificação precisa avaliar erro de seleção, abstenção e disponibilidade de evidências. Depois de qualquer ajuste orientado pelos resultados atuais, a avaliação final deve usar outra amostra reservada.

## Evidências relacionadas

- [Resultados de recuperação](06_resultados_de_priorizacao.md).
- [Limitações de identificação](07_identificacao_e_dados_escassos.md).
- [Resultados originais e intervalos](../../output/comparacao_ampliada/relatorio.md).
