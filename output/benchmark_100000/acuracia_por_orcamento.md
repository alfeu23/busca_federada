# Recuperação do registro correto por orçamento

Métricas calculadas sobre os resultados persistidos do benchmark, sem repetir consultas. Foram usados 20 casos positivos com alvo conhecido do lote e nove casos de token. Cada caso teve três repetições; elas não aumentam a diversidade da amostra.

| Orçamento | Token correto (9 casos) | Alvo entre candidatos (20 casos) | Alvo em primeiro (20 casos) | Recall médio de candidatos (24 casos positivos) |
|---|---:|---:|---:|---:|
| 25% | 33.3% | 70.0% | 70.0% | 40.8% |
| 50% | 66.7% | 85.0% | 80.0% | 70.9% |
| 75% | 66.7% | 95.0% | 85.0% | 91.5% |
| 100% | 100.0% | 100.0% | 85.0% | 100.0% |

O alvo conhecido é o registro usado para construir cada exemplo do lote. Primeiro lugar não significa identidade confirmada. Recall de candidatos é a fração dos registros que satisfazem a regra local de comparação recuperada pela consulta, calculada por caso e depois promediada. Não é acurácia de identificação civil.

Com 100%, todos os alvos apareceram nos candidatos, mas apenas 85% ficaram em primeiro. Orçamento resolve cobertura; não elimina ambiguidade de nomes. Os tokens foram construídos em três grupos de localização (inicial, intermediária e tardia), o que explica o patamar de 66,7% tanto com 50% quanto com 75%.

Esses percentuais descrevem a amostra sintética avaliada, não uma avaliação individual dos 100.000 registros nem garantia para pessoas reais. Não houve falsos candidatos segundo a mesma regra de comparação usada como referência, o que não demonstra ausência de homônimos ou falsos positivos de identidade.
