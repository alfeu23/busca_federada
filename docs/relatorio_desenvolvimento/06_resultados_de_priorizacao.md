# Resultados da priorização e do orçamento

## Pergunta respondida pelo experimento

A comparação ampliada investigou se a ordem dos nós altera a probabilidade de recuperar o registro pretendido quando não é possível consultar toda a federação. A pergunta é diferente de saber se o sistema identifica uma pessoa: nesta análise, sucesso significa que o ID-alvo conhecido apareceu entre os candidatos.

A avaliação foi feita sobre 101.809 registros e 60 nós, com as regras congeladas. Os mesmos casos foram submetidos às ordens fixa, por regras e aleatória, sempre sob o mesmo orçamento. A referência aleatória corresponde à média de dez permutações por alvo, não a uma única ordem particularmente favorável ou desfavorável.

## Resultado considerando os 840 casos

A tabela abaixo inclui os sete cenários, inclusive os 120 erros de digitação que o comparador atual não consegue resolver.

| Orçamento | Ordem fixa | Regras | Aleatória |
|---|---:|---:|---:|
| 25% | 37,7% | 58,0% | 21,5% |
| 50% | 65,2% | 74,0% | 43,0% |
| 75% | 81,0% | 82,9% | 64,5% |
| 100% | 85,7% | 85,7% | 85,7% |

Com orçamento completo, todas as estratégias chegam a 85,7% porque recuperam os 720 alvos cujo nome satisfaz o comparador, mas não os 120 controles de digitação. Ampliar contatos elimina a diferença de cobertura entre ordens; não corrige a regra de comparação do nome.

A taxa de 58,0% das regras com 25% é a recuperação global nesta amostra de dificuldades igualmente distribuídas. Não deve ser anunciada como estimativa de desempenho para usuários reais, cujas proporções de nomes completos, erros e pistas incorretas não foram medidas.

## Resultado dos 720 casos com nome recuperável

Para isolar o efeito da ordem, também foi analisado o grupo em que o registro-alvo satisfaz a comparação atual. Esse grupo ainda contém nome parcial, ausência de pistas, região errada, ano errado e homônimos.

| Orçamento | Ordem fixa | Regras | Aleatória |
|---|---:|---:|---:|
| 25% | 44,0% | 67,6% | 25,1% |
| 50% | 76,1% | 86,4% | 50,1% |
| 75% | 94,4% | 96,7% | 75,3% |
| 100% | 100,0% | 100,0% | 100,0% |

Com 25% de orçamento, as regras recuperaram 487 dos 720 alvos, enquanto a ordem fixa recuperou 317. Foram, portanto, 170 alvos adicionais incluídos na resposta com o mesmo limite de 15 contatos por consulta. Isso é uma evidência concreta de utilidade do roteamento nessa base.

O ganho diminuiu com a expansão do orçamento. Com 50%, a diferença foi de 10,3 pontos percentuais; com 75%, de 2,2 pontos. Em 100%, a ordenação deixou de determinar a cobertura, pois todos os nós saudáveis foram consultados.

| Orçamento | Ganho sobre fixa | IC exploratório de 95% |
|---|---:|---|
| 25% | 23,6 pontos percentuais | [20,8; 26,4] pontos |
| 50% | 10,3 pontos percentuais | [8,1; 12,6] pontos |
| 75% | 2,2 pontos percentuais | [1,1; 3,5] pontos |
| 100% | 0,0 pontos percentuais | [0,0; 0,0] pontos |

O intervalo para 25% ficou inteiramente acima de zero. Isso sustenta que o ganho observado sobre a ordem fixa não depende apenas de apresentar o percentual mais favorável entre poucos casos. O intervalo é, porém, condicionado ao desenho sintético, às quotas da amostra e às regras de seleção. Não demonstra superioridade para qualquer federação ou distribuição de consultas.

## Onde o ganho aparece e onde desaparece

| Cenário | Casos | Fixa: alvo com 25% | Regras: alvo com 25% | Aleatória: alvo com 25% |
|---|---:|---:|---:|---:|
| Dados completos | 120 | 44,2% | 100,0% | 27,5% |
| Nome parcial com pistas | 120 | 40,8% | 100,0% | 23,8% |
| Primeiro nome sem pistas | 120 | 39,2% | 39,2% | 25,5% |
| Região incorreta | 120 | 43,3% | 20,0% | 24,2% |
| Ano incorreto | 120 | 50,0% | 100,0% | 24,3% |
| Homônimos sem pistas | 120 | 46,7% | 46,7% | 25,4% |
| Erro de digitação | 120 | 0,0% | 0,0% | 0,0% |

Quando a região está correta, ela fornece uma pista muito forte: existem dez nós por região, e o orçamento mínimo de 15 contatos cobre todos os nós da região priorizada. Além disso, o gerador associa a região conhecida do registro à região do nó. Por isso, os grupos de dados completos, nome parcial com pistas e ano incorreto com região correta alcançam 100% de recuperação do alvo já com 25% de orçamento.

Esse resultado mostra que o mecanismo utiliza corretamente a pista construída no dataset. Não prova que regiões de registros reais sejam sempre conhecidas ou coincidam com o nó que contém o ato.

## Efeito de uma região incorreta

No grupo de região errada, as regras recuperaram 20% dos alvos com 25% de orçamento, contra 43,3% na fixa. A priorização coloca os dez nós da região errada à frente dos demais e consome uma parte importante do limite antes de chegar às fontes relevantes.

A diferença sobre a fixa foi de −23,3 pontos percentuais, com IC exploratório de 95% entre −31,7 e −15,8 pontos. Contra a aleatória, a diferença foi de aproximadamente −4,2 pontos, mas o intervalo incluiu zero. Assim, há evidência de prejuízo em relação à fixa nesse grupo; não é adequado afirmar uma desvantagem estatisticamente clara contra a aleatória a partir deste ensaio.

O alvo não é excluído pela região. Quando o orçamento chega a 100%, ele volta a ser recuperado. A fragilidade está na ordem sob limite de contatos, não em um filtro definitivo que elimina registros divergentes.

## Ausência de pistas e ano incorreto

Sem ano ou região, as regras deixam de ter informação para alterar a ordem por ID nesta base. Por isso, as taxas dos grupos sem pistas e homônimos são iguais às da ordem fixa. A estratégia aleatória tende a acompanhar a fração de nós consultados, enquanto a fixa se beneficia da concentração de registros nos IDs iniciais.

Todos os nós desta base também declaram os três tipos de ato; portanto, a compatibilidade de ato não discrimina fontes nesse catálogo. A diferenciação entre rotas aparece nas verificações, enquanto a ordenação efetiva dos nós depende principalmente da região.

O ano incorreto não prejudicou o roteamento nesse dataset porque todos os nós cobrem o intervalo aceito pela aplicação. A região correta continuou determinando a prioridade. O ano errado afetou o ranking dos candidatos, discutido no capítulo de identificação. Não se pode concluir, a partir desse resultado, que o sistema é robusto a metadados temporais incorretos em uma federação heterogênea.

## O significado de consultar menos nós

Com o mesmo orçamento, todas as estratégias consultaram o mesmo número de nós: 15, 30, 45 ou 60. A busca por pessoa não encerra ao encontrar um candidato. Logo, o resultado comprovado é maior recuperação com um limite fixo de contatos, e não redução automática do número de contatos ao reconhecer o alvo.

Em 25%, 45 dos 60 nós permaneceram sem contato em cada execução, mas parte dos alvos não foi recuperada. A relação entre minimização e cobertura deve ser apresentada em conjunto. Também não há como converter diretamente contatos evitados em garantia de privacidade ou anonimato.

## Evidências relacionadas

- [Comparação completa e protocolo](../../output/comparacao_ampliada/relatorio.md).
- [Resumos por estratégia, cenário e orçamento](../../output/comparacao_ampliada/resumo.csv).
- [Diferenças pareadas e intervalos](../../output/comparacao_ampliada/diferencas_pareadas.csv).
