# Dados sintéticos, expansão e carga no banco

## Finalidade do conjunto de dados

Os dados foram criados para permitir avaliação controlada, com conhecimento do registro-alvo e da fonte em que ele está armazenado. A base não representa pessoas reais cadastradas, estatísticas populacionais ou distribuição real de serventias. Nomes gerados podem coincidir com nomes existentes, mas os registros, vínculos de nó e identificadores foram produzidos sinteticamente.

O conjunto contém registros de atos. Portanto, 100.000 registros não significam necessariamente 100.000 pessoas distintas. Um nome repetido também não demonstra que dois registros se referem à mesma pessoa. Não existe uma identidade consolidada que conecte automaticamente nascimento, casamento e óbito de um indivíduo.

Cada registro possui ID, token sintético, nó de origem, tipo de ato e campos de nome, ano do evento e região. O cadastro de nós contém região, atos cobertos, intervalo temporal, habilitação, comportamento e atraso.

## Formação da base atual

A carga padrão foi ampliada para 60 nós e 1.809 registros, com exemplos de localização imediata, intermediária e tardia. Depois foi acrescentado um lote de 100.000 registros gerados com Faker em português brasileiro, usando semente 20261118.

O banco passou a conter 101.809 registros. A carga foi feita no PostgreSQL local persistente do projeto, em `.local-pg`, porta 55432. O volume Docker não recebeu esse lote nesta execução, porque o daemon não ficou disponível. Essa distinção é importante ao reproduzir testes em outro ambiente.

| Tipo de ato | Registros do novo lote |
|---|---:|
| Nascimento | 33.334 |
| Casamento | 33.333 |
| Óbito | 33.333 |
| Total adicional | 100.000 |

A distribuição de registros entre nós é desigual. O gerador escolhe posições de uma forma que concentra mais registros nos IDs iniciais. Isso oferece um cenário em que a ordem fixa já é uma referência relativamente forte; sua recuperação não deve ser confundida com a expectativa de uma ordem uniforme aleatória.

## Ausência de campos e nomes repetidos

O gerador foi configurado com probabilidade de ausência de 10% por campo, de forma independente. A quantidade final de registros com cada campo ausente foi:

| Campo | Ausências no lote de 100.000 |
|---|---:|
| Nome | 10.063 |
| Ano do evento | 10.057 |
| Região | 10.041 |

Esses totais não podem ser somados para contar registros incompletos, porque um mesmo registro pode ter mais de um campo ausente. Registros sem nome não são recuperáveis pelo modo de comparação nominal atual.

A probabilidade configurada de reutilizar um nome anterior foi de 20%. Isso não significa que exatamente 20% dos registros finais são homônimos: há ausência posterior de nomes, repetições naturais do gerador e nomes que podem aparecer várias vezes. Entre os nomes conhecidos, foram observadas 72.243 grafias distintas e 12.004 grafias com mais de uma ocorrência. Grafias distintas não equivalem a identidades distintas.

## Hipóteses do gerador que afetam os resultados

Quando a região do registro está presente, ela é derivada da região do nó escolhido. A concordância regional tende, portanto, a ser uma pista forte nesse conjunto. Esse desenho ajuda a explicar o bom resultado da priorização quando a região está correta. Também torna necessário avaliar o que acontece quando a pista regional está errada.

Outra característica é a cobertura temporal dos nós. Todos os nós atuais abrangem os anos de 2000 a 2026 aceitos pela consulta. Assim, o ano não diferencia as fontes nesta base, embora participe da ordenação dos candidatos. A avaliação não demonstra qualidade de roteamento temporal entre nós com períodos efetivamente distintos.

## Propriedades da carga

O lote recebe um identificador derivado da configuração e da versão do gerador. IDs e tokens incorporam esse identificador, permitindo distinguir registros de lotes diferentes. Repetir a mesma configuração com a versão fixada reproduz o lote.

A carga é aditiva e transacional. Registros anteriores, histórico e configuração dos nós são preservados. Repetir um lote idêntico não o duplica. Caso um ID já exista com conteúdo divergente, a transação é abortada em vez de substituir silenciosamente o registro.

Na carga realizada, foram acrescentados os 100.000 registros e depois conferidos o total do banco e a quantidade de IDs com o prefixo do lote. O resultado foi 101.809 registros, dos quais 100.000 pertenciam ao lote `94b1fa4d2f079787`.

## Exemplos e reserva para avaliação

O arquivo exportado inclui 21 exemplos de consulta, com nomes completos e parciais, acentos, pistas ausentes, pistas conflitantes e um caso sem correspondência. As expectativas desses exemplos foram recalculadas e verificadas sobre o lote.

Na avaliação ampliada, foram excluídos dos alvos 866 IDs que já tinham aparecido nos resultados anteriores. Os 840 novos alvos foram selecionados sem reposição entre cenários. Essa reserva evita repetir os mesmos registros-alvo conhecidos, mas continua sendo retrospectiva e pertencente à mesma família de geração sintética.

## Evidências relacionadas

- [Manifesto do lote](../../output/resumo_pessoas_100000.json).
- [Gerador e carga transacional](../../ref05/fake_data.py).
- [Consultas do lote](../../output/consultas_teste_100000.json).
- [Método da avaliação ampliada](05_metodologia_de_avaliacao.md).
