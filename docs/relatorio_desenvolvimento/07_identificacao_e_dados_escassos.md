# Recuperação, ranking e identificação com dados escassos

## O que o sistema faz ao comparar uma pessoa

O modo pessoa recebe um nome e, opcionalmente, ano do ato e região. O comparador normaliza caixa e acentos, divide o nome consultado em fragmentos e exige que todos apareçam no nome do registro. A comparação é por presença de fragmentos, sem correção aproximada de grafia.

Isso permite recuperar nomes com diferenças de acentuação ou apenas parte do nome informado. Também amplia os candidatos: um fragmento pode ocorrer dentro de um nome maior. Ano e região não eliminam registros da resposta; são usados para ordenar os candidatos e verificar compatibilidade.

A ordenação considera nome exato, proximidade do ano, concordância regional e ID técnico como desempate. Não é um modelo de resolução de identidade treinado nem uma probabilidade calibrada de duas referências serem a mesma pessoa.

## Recuperar o registro certo não basta

O avaliador conhece um ID-alvo para cada consulta. Se esse ID aparece entre centenas de candidatos, houve recuperação do alvo, mas o usuário ainda precisa saber qual dos candidatos é o correto. Se o alvo aparece em primeiro, houve acerto de ranking no teste, mas isso também não equivale a prova de identidade civil.

A aplicação preserva essa distinção: resultados por nome permanecem inconclusivos e não são transformados automaticamente em correspondências confirmadas. Na avaliação ampliada, não houve confirmação indevida pelo mecanismo no modo pessoa. Isso comprova a manutenção dessa regra de abstenção; não comprova que todos os candidatos são a pessoa procurada.

## Resultados com cobertura completa

A tabela usa orçamento de 100%, a estratégia por regras e 120 casos em cada cenário. Nesse limite, as três estratégias recuperam o mesmo conjunto e aplicam o mesmo ranking, pois consultam todos os nós.

| Cenário | Alvo recuperado | Alvo em primeiro | Alvo no top5 | Candidatos: média | Candidatos: mediana |
|---|---:|---:|---:|---:|---:|
| Dados completos | 100,0% | 100,0% | 100,0% | 1,2 | 1,0 |
| Nome parcial com pistas | 100,0% | 56,7% | 87,5% | 598,5 | 125,5 |
| Primeiro nome sem pistas | 100,0% | 0,0% | 3,3% | 567,1 | 124,0 |
| Região incorreta | 100,0% | 100,0% | 100,0% | 1,3 | 1,0 |
| Ano incorreto | 100,0% | 90,0% | 100,0% | 1,3 | 1,0 |
| Homônimos sem pistas | 100,0% | 44,2% | 100,0% | 2,5 | 2,0 |
| Erro de digitação | 0,0% | 0,0% | 0,0% | 0,0 | 0,0 |

Entre os 720 casos cujo nome permite correspondência, todos os alvos foram recuperados, mas somente 469 ficaram em primeiro: **65,1% de top1**. Considerando também os 120 erros de digitação, o top1 é 469 de 840, ou **55,8%**. Esses denominadores diferentes precisam permanecer explícitos.

## Informação extremamente escassa

O cenário de primeiro nome sem ano ou região é o teste mais próximo de informação extremamente incompleta. Foram utilizados registros com pelo menos um desses campos também ausente na fonte. Com cobertura completa, os 120 alvos estavam na lista, mas nenhum ficou em primeiro. Apenas quatro ficaram entre os cinco primeiros, aproximadamente 3,3%.

A resposta tinha em média 567,1 candidatos, com mediana de 124. A média maior que a mediana indica que alguns nomes produziram listas muito extensas. O maior conjunto tinha 2.774 candidatos. Nessas condições, devolver uma lista contendo o alvo não resolve a identificação para o usuário.

Sem pistas adicionais, muitos candidatos recebem a mesma evidência de comparação e são desempatados pelo ID. Esse ID é uma convenção técnica, não um indício sobre quem é a pessoa procurada. O resultado evidencia uma insuficiência de informação e de critérios discriminantes.

O top1 zero descreve os 120 alvos selecionados. Não é uma prova matemática de que nenhuma consulta futura por primeiro nome poderia acertar. É evidência clara de que o método atual não sustenta uma alegação de identificação confiável nesse cenário.

## Nome parcial com ano e região

Quando existem ano e região corretos, o primeiro nome já permite recuperar todos os 120 alvos no grupo avaliado, mesmo com orçamento de 25%. A região é suficiente para direcionar os contatos às fontes corretas no modelo de dados.

Entretanto, com cobertura completa, só 68 dos 120 alvos ficaram em primeiro, ou 56,7%. A média foi de 598,5 candidatos e a mediana de 125,5. A diferença em relação ao cenário sem pistas mostra que o ranking usa as informações disponíveis, mas ainda há ambiguidade suficiente para impedir seleção automática confiável.

## Homônimos

No cenário de homônimos, cada consulta usa um nome completo repetido no mesmo ato e omite ano e região. A lista média foi bem menor: 2,5 candidatos, com mediana de dois. Mesmo assim, o alvo ficou em primeiro em apenas 53 dos 120 casos, ou 44,2%.

Todos os alvos desse grupo ficaram entre os cinco primeiros. Isso pode tornar a resposta útil para revisão com outra evidência, mas não significa que o primeiro candidato deva ser aceito. Uma lista curta de homônimos ainda exige um critério que diferencie os registros.

## Pistas erradas e erros de digitação

Com nome completo e ano correto, a região errada dificultou chegar ao nó sob orçamento pequeno, mas não prejudicou o top1 desse grupo depois de consultar toda a rede. A lista média era pequena e a evidência nominal/temporal suficiente para o ranking sintético avaliado.

Com ano incorreto e região correta, os alvos também foram recuperados em cobertura completa, porém 12 deixaram de ficar em primeiro: o top1 foi de 90%. Nesse caso, a pista temporal afeta a ordenação mesmo sem prejudicar a recuperação nos nós.

Os 120 controles de digitação alteraram um caractere do nome completo de forma que o alvo não satisfizesse o comparador atual. Nenhum foi recuperado e as consultas desse grupo não retornaram candidatos. Esse controle não estima a taxa de todos os erros humanos possíveis; demonstra que a cobertura completa não corrige uma falha de correspondência nominal.

## Por que o top1 caiu em relação à avaliação inicial

A primeira avaliação por nome tinha somente 20 casos positivos com alvo conhecido. Nela, o top1 com orçamento completo foi de 85%. A avaliação ampliada incluiu centenas de casos e quotas explícitas de ausência extrema de pistas e homônimos, produzindo 65,1% no conjunto recuperável.

Não houve alteração das regras para piorar ou melhorar o experimento. A mudança de percentual decorre de outra amostra e outro equilíbrio de dificuldades. O resultado mais abrangente mostra por que o número inicial não deveria ser generalizado.

## Afirmação sustentada pelo projeto

A implementação recupera candidatos e pode incluir o registro certo mesmo com poucos dados. Ela não demonstra identificação segura de pessoas em condições de informação extremamente escassa. Não existe cruzamento de filiação, cônjuge ou vínculos entre atos que permita resolver essa ambiguidade.

Quando a informação disponível não diferencia os candidatos, a resposta tecnicamente coerente é preservar a pendência. O sistema atual faz isso no modo pessoa; ainda não implementa uma estratégia para selecionar e solicitar a próxima evidência mais útil.

## Evidências relacionadas

- [Comparador implementado](../../ref05/matching.py).
- [Execuções individuais da avaliação ampliada](../../output/comparacao_ampliada/execucoes.csv).
- [Conclusões do experimento](../../output/comparacao_ampliada/conclusoes.md).
