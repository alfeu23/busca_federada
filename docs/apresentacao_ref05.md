# Apresentação REF-05 v2

## Recorte e contribuição

Rotas declarativas por tipo de ato, recuperação progressiva com orçamento e
explicação das decisões. A federação e os registros são sintéticos. O trabalho
não implementa emissão de certidões ou validação jurídica de atos.

A contribuição demonstrável é separar localização de registro, qualidade da
evidência e conclusão das verificações. Falha de fonte, resposta vazia e etapa
não executada continuam sendo estados distintos.

## Regras das rotas

| Ato | Obrigatórias | Condicionais |
|---|---|---|
| Nascimento | Localização, tipo compatível, identificação sintética | Comparar ano e região quando informados |
| Casamento | Localização, tipo, identificação sintética, candidato único no escopo consultado | Comparar ano quando informado |
| Óbito | Localização, tipo, identificação sintética, comparação do ano | Comparar região quando informada |

Estas são regras acadêmicas escolhidas para exercitar o catálogo. Casamento não
verifica cônjuges, regime ou habilitação. Óbito não verifica declaração de óbito.
Nascimento não verifica filiação. Essas evidências não existem no dataset.

O modo token não retorna ano/região do registro; pistas de roteamento não são
tratadas como prova. Assim, óbito por token pode estar encontrado e com período
pendente. O modo pessoa compara pistas dentro do nó e retorna apenas indicadores
públicos. Ano igual conclui a comparação temporal; ano diferente gera divergência;
dado ausente gera pendência. Isso não confirma identidade.

As verificações v2 são avaliadas depois da recuperação e não abrem novas consultas.
Concluir uma comparação não elimina a pendência de identificação. Um único candidato
no escopo consultado não garante unicidade na federação. As rotas não implementam
um motor BPMN genérico.

## Demonstração sem infraestrutura

No ambiente com dependências instaladas:

```sh
python -m ref05.presentation
python -m unittest discover -s tests -v
```

O primeiro comando não usa banco, rede ou Jev. Exporta evidências sem nomes e tokens
em `output/apresentacao_ref05.json`. Cenários determinísticos:

| Cenário | Resultado | Nós | Expansões | Rota completa |
|---|---|---:|---:|---|
| nascimento_imediato | Encontrado | 3/12 | 0 | Sim |
| casamento_imediato | Encontrado | 3/12 | 0 | Sim |
| obito_com_pendencia | Encontrado, ano pendente | 3/12 | 0 | Não |
| falha_e_expansao | Encontrado após indisponibilidade | 6/12 | 1 | Sim |
| limite_de_orcamento | Inconclusivo por orçamento | 3/12 | 0 | Não |
| pessoa_com_divergencia | Candidato, ano/região divergentes | 6/12 | 1 | Não |

Nós não contatados medem redução de contatos, não anonimização ou garantia de
conformidade. Bytes representam JSON lógico, sem transporte HTTP/TCP.

## Demonstração na interface: aproximadamente 8 minutos

Inicie `./scripts/docker.sh up` e abra http://127.0.0.1:8000. Os casos abaixo exigem
a carga padrão, sem lotes adicionais, com os 60 nós habilitados e sem falhas prévias.

1. Selecione o exemplo de nascimento `DEMO-NASC-001`: encontrado na primeira rodada.
   Mostre versão, checklist, fontes, contatos evitados e explicações de prioridade.
2. Selecione casamento `DEMO-CASA-001`: destaque a verificação específica de ambiguidade.
3. Selecione óbito `DEMO-OBIT-001`: mostre encontrado com pendência de evidência temporal.
4. Configure uma falha local (com a mesma conexão da API):

   ```sh
   python -m ref05.nodes N-00 --behavior indisponivel
   ```

   Execute nascimento `DEMO-NASC-002` com 50%, sem ano/região. A primeira rodada
   tem falha e respostas vazias; a busca expande até N-18. Abra as decisões visíveis
   de expansão. Restaure explicitamente:

   ```sh
   python -m ref05.nodes N-00 --behavior normal --delay-ms 2
   ```

   Com aplicação Docker, use `docker compose exec app python -m ref05.nodes ...`
   para executar os mesmos argumentos dentro do contêiner.
5. Execute `DEMO-NASC-003` com 50%: inconclusivo por orçamento. Repita com 100%:
   encontrado em N-54, se todas as fontes estiverem disponíveis e o prazo permitir.
6. Execute um exemplo de pessoa. Mostre candidatos, pendências e eventual divergência
   de pistas, sem alegar confirmação de identidade. Recupere um UUID salvo para mostrar
   que o histórico mantém os resultados da execução original.

## Evidências e limites para os slides

Apresente problema, arquitetura, rotas, execução com falha, comparação experimental
e limitações, nessa ordem. Use `output/resultados_preliminares.md` somente como
avaliação histórica do núcleo v1. Não atribua esses números às verificações v2.
A demonstração v2 comprova comportamento, não superioridade estatística.

Regras e Jev ordenam nós antes da execução. Jev é opcional e pode usar fallback.
Não há atualização bayesiana por rodada nem probabilidade calibrada. Federação HTTP,
autenticação, trilha incremental protegida e validação civil são extensões futuras.

## Resultados ampliados para atualizar os slides

A evidência mais recente está em [conclusões da comparação](../output/comparacao_ampliada/conclusoes.md).
Use os resultados dos 840 alvos para discutir recuperação, em vez de generalizar os
20 casos iniciais. Separe sempre os 720 alvos com nome recuperável dos 120 controles
com erro de digitação. A nova avaliação é do núcleo sobre snapshot; os tempos HTTP
continuam vindo do benchmark integrado anterior.
