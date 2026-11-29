# Resultados preliminares

Simulação funcional: 16 famílias de cenários, 144 configurações (3 atos × 3 sementes × 16), 1.152 execuções progressivas e 576 referências. Repetições de orçamento não são novos casos.

| Estratégia/orçamento | Localização relativa | Confirmações incorretas | Nós médios | Latência p95 (ms) | Taxa de expansão | Campos enviados |
|---|---:|---:|---:|---:|---:|---:|
| fixa-0.25 | 22.2% | 9 | 2.81 | 21.25 | 0.0% | 1593 |
| fixa-0.5 | 44.4% | 9 | 4.88 | 22.68 | 68.8% | 2754 |
| fixa-0.75 | 66.7% | 9 | 6.75 | 24.08 | 68.8% | 3807 |
| fixa-1.0 | 88.9% | 9 | 8.25 | 25.26 | 68.8% | 4644 |
| regras-0.25 | 33.3% | 6 | 2.81 | 11.27 | 0.0% | 1593 |
| regras-0.5 | 48.1% | 9 | 4.75 | 22.47 | 64.6% | 2682 |
| regras-0.75 | 66.7% | 9 | 6.44 | 24.17 | 64.6% | 3627 |
| regras-1.0 | 88.9% | 9 | 7.94 | 25.56 | 64.6% | 4464 |
| Exaustiva, sem teto/prazo global | 100% por definição | Não confirma | 11.25 | 63.40 | Não se aplica | 6372 |

Divergências das expectativas declaradas: 0.

A referência consulta todos os elegíveis com a mesma concorrência e timeout por nó, sem orçamento parcial nem prazo global. Não é uma comparação sob limites idênticos. Casos sem alvo alcançável são excluídos do denominador de localização.

Cada linha da tabela agrega 144 execuções. A linha exaustiva usa uma execução por configuração, retiradas da rodada de orçamento 100% para evitar quadruplicar os totais. A referência mede alcançabilidade com a verdade externa; não aplica uma regra de confirmação e, portanto, não recebe uma taxa artificial de confirmações incorretas igual a zero.

A resposta falsa com token coincidente demonstra uma confirmação incorreta: igualdade do token não prova autenticidade. A verdade externa detecta esse erro, mas não é fornecida à busca. Indisponibilidade e timeout tornam alvos inalcançáveis mesmo na referência. Orçamentos menores e metadados incorretos podem impedir localização.

As regras não foram treinadas para estas fixtures e não garantem melhoria: os metadados são gerados independentemente dos alvos. As sementes variam metadados e posições em parte dos casos; os resultados não constituem amostra independente de uma população real. Tempos incluem agendamento Python e atrasos artificiais, sem rede ou banco. Sem intervalos de confiança ou conclusão de superioridade.

Por execução, o CSV contém estado e motivo esperados/obtidos, nós, tempo, expansões, campos, bytes lógicos e referência. O JSON inclui os cadastros por caso e agregados por cenário.
