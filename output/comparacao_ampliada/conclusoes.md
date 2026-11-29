# Conclusões para apresentação

A avaliação ampliada sustenta que a priorização por regras melhora a recuperação
com orçamento restrito nesta base sintética. Ela também identifica condições em
que a mesma estratégia prejudica a busca.

Foram selecionados 840 alvos distintos e excluídos 866 IDs que já haviam aparecido
nos resultados da avaliação HTTP anterior. A reserva foi retrospectiva, com regras
congeladas e sem ajuste depois dos resultados. O snapshot continha 101.809 registros
e 60 nós. Foram executadas 40.320 buscas do núcleo em aproximadamente 229 segundos,
com dez ordens aleatórias por caso e quatro orçamentos. Não houve violações das
invariantes verificadas nem prazo global esgotado. As 60 verificações da suíte
completa também passaram em banco de regressão isolado.

## Ganho observado

Nos 720 casos em que o alvo satisfaz a comparação atual de nomes, consultar 25% dos
nós recuperou 67,6% dos alvos com regras, 44,0% com ordem fixa e 25,1% com ordem
aleatória. A diferença pareada entre regras e ordem fixa foi de **23,6 pontos
percentuais**, IC exploratório de 95% **[20,8; 26,4]**.

Com orçamento de 50%, regras recuperaram 86,4%, contra 76,1% na fixa. Com 75%, foram
96,7% contra 94,4%. Com 100%, todas as estratégias recuperaram os 720 alvos.
O ganho da ordem diminui à medida que a consulta se aproxima de cobrir toda a rede.

Incluindo os 120 erros de digitação, o total com orçamento completo é **85,7%**
para todas as estratégias. Os dois denominadores estão explícitos no relatório.
Não se deve apresentar 100% como recuperação de todos os 840 casos.

## Fragilidades encontradas

1. **Região incorreta prejudica a priorização.** Com 25% de orçamento, regras
   recuperaram 20,0% dos 120 alvos desse grupo, contra 43,3% na ordem fixa. Diferença:
   −23,3 pontos, IC exploratório de 95% [−31,7; −15,8]. Não houve evidência clara de
   vantagem ou desvantagem contra aleatória nesse subgrupo: IC da diferença inclui zero.
2. **Erros de digitação não são tolerados.** Nenhum dos 120 alvos com um caractere
   alterado foi recuperado, mesmo com orçamento completo. É limite do comparador,
   não do roteamento ou da disponibilidade dos nós.
3. **Recuperação não resolve ambiguidade.** Entre os 720 casos com nome recuperável,
   o alvo ficou em primeiro em apenas 65,1% com orçamento completo. Homônimos e nomes
   parciais sem pistas requerem confirmação adicional. No grupo de homônimos sem
   pistas, top1 foi 44,2%; no de nome parcial com pistas, 56,7%.
4. **Sem pistas, regras e fixa coincidem.** Não há informação regional/temporal para
   ordenar de maneira diferente. Os nós desta base cobrem todos os anos aceitos;
   a tolerância ao ano incorreto observada não valida discriminação temporal.

## O que se pode defender

> Com os mesmos limites de consulta, a ordenação por compatibilidade aumentou a
> recuperação de alvos em uma avaliação sintética estratificada, principalmente
> com informação regional correta. A avaliação também demonstrou vulnerabilidade
> a pistas regionais incorretas, ausência de tolerância a erros de digitação e
> limitações na desambiguação dos candidatos.

O ensaio usa o núcleo real sobre respostas simuladas a partir de snapshot do banco;
não substitui o benchmark HTTP ou um teste de carga concorrente. O gerador associa
região de registro e nó, o que beneficia o roteamento regional correto. As quotas
iguais de dificuldade não estimam a frequência dos cenários no mundo real. As regras
não foram alteradas para melhorar estes números.

## Prioridades técnicas reveladas

- Dar confiança explícita às pistas e prever exploração fora da região sugerida,
  avaliando recuperação sob pistas erradas antes de adotar outra política.
- Introduzir comparação aproximada de nomes, medindo recuperação e candidatos
  indevidos em conjunto para não resolver tolerância aumentando falsos positivos.
- Melhorar desambiguação com evidências adicionais e manter a confirmação independente.

Mudanças futuras precisam de outra reserva de alvos: a amostra desta avaliação já
foi observada e não deve ser tratada como teste intocado depois de ajustar o sistema.
