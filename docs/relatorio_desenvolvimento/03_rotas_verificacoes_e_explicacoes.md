# Rotas por ato, verificações e explicações

## Por que separar as rotas

A REF-05 propõe que nascimento, casamento e óbito não sejam tratados como buscas indistintas. O projeto representa essa separação em um catálogo JSON, com ato, finalidade, versão, campos de requisição, etapas e limites de execução.

As rotas antigas foram preservadas para regressão. A aplicação passou a usar versões v2, armazenadas em `ref05/routes/apresentacao`. A versão faz parte do histórico de cada consulta, evitando que uma execução antiga seja interpretada apenas pela configuração atual do código.

Os arquivos são declarativos, mas a execução não é um motor BPMN genérico. As etapas admitidas e os tipos de verificação são conhecidos pelo código. O carregador valida o contrato e rejeita regras desconhecidas. A busca é executada pelo orquestrador; as verificações v2 são avaliadas depois da recuperação, sem abrir novos contatos.

## Etapas comuns e diferenças entre atos

As rotas possuem uma etapa obrigatória de localização, uma etapa opcional para resumir candidatos e uma etapa condicional de expansão. As verificações acrescentadas à versão v2 diferenciam os atos:

| Ato | Verificações obrigatórias adicionais | Verificações condicionais |
|---|---|---|
| Nascimento | Tipo do registro e identificação sintética | Ano e região, quando informados |
| Casamento | Tipo, identificação sintética e unicidade do candidato no escopo consultado | Ano, quando informado |
| Óbito | Tipo, identificação sintética e conferência do ano | Região, quando informada |

Essas são regras acadêmicas para exercitar a arquitetura, escolhidas em função dos dados disponíveis. Não representam todas as exigências de um procedimento real. Não há dados para verificar filiação, cônjuges, regime de bens, habilitação ou declaração de óbito.

A verificação de unicidade do casamento examina os candidatos recuperados. Um único candidato nessa resposta não comprova que inexista outro na federação, principalmente quando parte dos nós não foi consultada.

## Localização e conclusão da rota

O resultado de localização é independente da conclusão das verificações. Um token pode corresponder a um registro do ato escolhido e produzir o estado encontrado, enquanto uma etapa obrigatória permanece pendente.

Um exemplo é o óbito por token. A resposta pública desse modo não traz comparação de ano. Mesmo que o usuário tenha fornecido um ano para orientar os nós, essa pista não é tratada como prova do ano do registro. A verificação temporal permanece pendente, impedindo que a rota seja declarada completa sem evidência.

No modo pessoa, a regra de identificação não é concluída pela simples existência de candidatos. Mesmo um candidato em primeiro lugar continua exigindo confirmação independente. A política evita apresentar como identificação aquilo que foi apenas comparação textual.

## Estados das verificações

O checklist distingue conclusão, pendência, divergência, ausência de resultado e não execução. Uma comparação de período pode estar concluída quando há evidência de concordância, divergente quando existe diferença de ano e pendente quando a resposta não fornece os dados necessários.

Quando uma comparação é condicional à presença de uma pista, ela não é executada se a pista estiver ausente. Isso é diferente de executar e obter um resultado negativo. O usuário consegue enxergar se faltou informação, se houve contradição ou se o procedimento foi realizado.

O indicador de rota completa exige a conclusão de todas as etapas obrigatórias. Ele não é uma declaração de validade jurídica: significa apenas que o conjunto de verificações definido naquela versão sintética foi satisfeito.

## Explicações visíveis

A interface passou a mostrar o checklist e as pendências diretamente, sem exigir leitura da auditoria em JSON. As decisões de expansão descrevem a rodada, as evidências insuficientes, os próximos nós e o orçamento restante.

Também são apresentados os motivos de compatibilidade dos nós, como ato coberto, região compatível e período compatível. Essas descrições explicam as regras locais. Quando o adaptador opcional Jev é utilizado, elas não devem ser confundidas com uma explicação integral do julgamento do provedor ou com probabilidades calibradas.

As fontes dos registros ficam associadas aos candidatos, permitindo saber qual nó sustentou cada resultado. A exposição de fontes e pendências é parte importante da entrega: o sistema pode mostrar um resultado útil e, ao mesmo tempo, deixar claro o que ainda não foi verificado.

## Evidências de funcionamento

A demonstração reproduzível reúne seis cenários. Na localização imediata de nascimento e casamento, três nós são contatados. No cenário de falha e expansão, seis contatos e uma expansão são suficientes para recuperar o registro. No cenário de orçamento insuficiente, a execução termina inconclusiva após três contatos, sem inventar uma conclusão de ausência.

Outro cenário encontra o óbito, mas mantém pendência temporal, e o cenário de pessoa com pistas divergentes preserva os candidatos sem confirmar identidade. Os testes verificam esses estados, a preservação das rotas antigas e a rejeição de contratos inválidos.

## Limites de acesso e de auditoria

A finalidade e os limites são validados por consulta, mas o protótipo não implementa autenticação ou autorização por usuário. Nós habilitados constituem uma configuração administrativa local, não um controle de acesso individual. Também não há limitação acumulada de consultas entre sessões que impeça, de forma geral, uma varredura por requisições repetidas.

A rota versionada e os testes reduzem mudanças silenciosas, mas não substituem uma governança real de publicação de políticas. Esses pontos limitam a afirmação de atendimento completo aos controles de segurança previstos na REF-05.

## Evidências relacionadas

- [Catálogo e execução das rotas](../../ref05/routes.py).
- [Demonstração com seis cenários](../../output/apresentacao_ref05.json).
- [Testes das verificações v2](../../tests/test_presentation.py).
