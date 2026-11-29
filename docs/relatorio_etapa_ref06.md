# Implementação e integração da prova de conceito de busca federada — etapa REF-06

Este documento consolida as funcionalidades implementadas nesta etapa, seu funcionamento, as evidências de verificação e as limitações que devem acompanhar a apresentação dos resultados. O conteúdo foi conferido com o código e os artefatos existentes no projeto. O contrato da API foi atualizado para exigir token e aceitar ano opcional entre 2000 e 2026. Os números de testes e experimentos correspondem às execuções já registradas; a elaboração deste texto não representa uma nova rodada de avaliação.

## 1. Visão geral da entrega

Nesta etapa, a prova de conceito de busca federada evoluiu de um núcleo de execução em Python para uma aplicação integrada, com interface web, API HTTP, persistência em PostgreSQL e um procedimento de inicialização por Docker. O sistema permite consultar registros inteiramente sintéticos de nascimento, casamento e óbito, controlar o orçamento de nós consultados e recuperar resultados de execuções anteriores por seu identificador.

O núcleo de busca progressiva foi preservado. A integração acrescentou um serviço de aplicação responsável por preparar a consulta, obter os nós habilitados, aplicar a priorização por regras, executar a busca e persistir seus resultados. A interface apresenta registros confirmados e candidatos, fontes, nós contatados, tempo de execução, expansões e motivo do encerramento. Os estados “encontrado”, “inconclusivo” e “não encontrado no escopo” possuem significados distintos e são apresentados separadamente.

A base de demonstração foi inicialmente organizada com 30 nós e 900 registros e, posteriormente, ampliada para 60 nós e 1.809 registros. Também foram acrescentados nove exemplos com tokens e posições conhecidos para demonstrar localização imediata, localização após expansão e localização tardia.

A entrega constitui uma PoC local. Os nós são simulados no processo da aplicação e consultam um banco compartilhado. Não há comunicação HTTP entre serventias independentes, autenticação de usuários ou modelo de IA em operação. A priorização implementada utiliza regras determinísticas sobre os metadados dos nós.

## 2. Evolução em relação à implementação anterior

A implementação anterior já possuía o orquestrador de busca, políticas por tipo de ato, auditoria em memória, demonstrações em Python e casos controlados de avaliação. As principais mudanças desta etapa estão resumidas a seguir.

| Aspecto | Situação anterior | Implementação desta etapa |
|---|---|---|
| Interação com a busca | Execução de funções e comandos Python. | Formulário web, seletor de demonstrações e recuperação de execução por UUID. |
| Interface de acesso | Contratos internos do núcleo. | Endpoints FastAPI para executar consultas, recuperar resultados e listar nós. |
| Armazenamento | Demonstrações em memória e relatórios exportados. | Cadastro, registros, execuções e auditoria persistidos em PostgreSQL. |
| Ordenação dos nós | Ordem fixa fornecida ao orquestrador. | Priorização por regras; ordem fixa mantida como comparação experimental. |
| Orçamento | Catálogos REF-05 com teto padrão de 50%. | Nova política REF-06 com teto de 100% e orçamento padrão de execução de 50%. |
| Base demonstrativa | Exemplos pequenos de respostas simuladas. | Carga reproduzível de 60 nós e 1.809 registros persistidos. |
| Reprodução | Comandos isolados do núcleo. | Migrações, carga idempotente, dependências fixadas e script Docker. |
| Verificação | 21 testes do núcleo, rotas e avaliação. | 34 testes após os ajustes de entrada, incluindo API, PostgreSQL, atualização da carga, demonstrações e validação de token e ano. |

A nova política recebeu versão própria, `ref06-{ato}-v1`. Os arquivos originais de rota não foram alterados para ampliar silenciosamente o orçamento. Essa decisão permite identificar qual política foi utilizada em cada execução e mantém a comparação com a implementação anterior.

## 3. Arquitetura implementada

```mermaid
flowchart TD
    U[Usuário] --> F[Interface HTML, CSS e JavaScript]
    F --> A[API FastAPI]
    A --> S[Serviço de aplicação]
    S --> P[Priorizador por regras]
    P --> O[Orquestrador de busca progressiva]
    O --> N[Adaptador dos nós simulados]
    N --> B[(PostgreSQL)]
    S --> B
    G[Gerador sintético e carga versionada] --> B
    E[Avaliador com casos controlados] --> O
    V[Verdade de referência dos casos] --> E
    E --> R[Resultados JSON, CSV e tabelas]
```

A interface e a API são servidas pela mesma aplicação. Não é necessário iniciar um servidor de frontend separado. O backend utiliza FastAPI para as rotas HTTP, Pydantic para validação, SQLAlchemy para persistência, Alembic para migrações e psycopg para acesso ao PostgreSQL.

Cada nó é representado por um cadastro com identificador, tipos de ato, região, intervalo de cobertura, habilitação, comportamento de falha e atraso configurável. Os registros possuem associação com um nó. Embora os nós compartilhem a infraestrutura de armazenamento, o adaptador consulta os registros do identificador de nó recebido, preservando a divisão lógica usada pelo experimento.

O avaliador tem uma função distinta da aplicação interativa: ele conhece a verdade dos casos controlados e verifica posteriormente se os resultados foram corretos. Essa verdade não é fornecida ao priorizador. A separação existente é lógica, entre módulos; não há isolamento da verdade por papéis e permissões independentes de banco.

## 4. Fluxo completo de uma consulta

O processamento ocorre nas seguintes etapas:

1. O usuário informa o tipo de ato, a finalidade, o token sintético obrigatório, as pistas opcionais de região e ano e a fração de orçamento.
2. A interface envia uma requisição `POST /consultas`. A API valida os dados e cria um UUID para identificar a execução.
3. O serviço obtém o cadastro e considera elegíveis os nós habilitados. A habilitação é uma configuração local, não uma autorização associada a um usuário autenticado.
4. O priorizador ordena esses nós com base nos metadados e nas pistas da consulta.
5. Antes da busca, o serviço persiste a execução como `em_andamento`, junto do contexto utilizado: versões, política efetiva, orçamento, nós elegíveis, ordenação e parâmetros sem token.
6. O orquestrador consulta os nós em rodadas, respeitando orçamento, concorrência e limites de tempo.
7. As respostas são avaliadas para separar registros confirmados de candidatos e determinar a necessidade de expansão.
8. Ao terminar, o resultado público sem tokens, as métricas e os eventos são gravados em uma transação. O estado de processamento passa para `concluida`.
9. A API retorna o resultado à interface. Posteriormente, `GET /consultas/{id}` recupera o conteúdo persistido, sem executar a busca novamente.

O estado de processamento e o resultado da busca são conceitos diferentes. Uma execução com `status=concluida` pode ter resultado `inconclusivo`: o processamento terminou, mas as evidências não permitiram concluir a localização ou a ausência do registro.

## 5. Interface funcional

A interface foi implementada em HTML, CSS e JavaScript e permite selecionar nascimento, casamento ou óbito. A finalidade é preenchida de acordo com o ato selecionado. Região e ano são opcionais; o ano informado deve estar entre 2000 e 2026. Essas pistas influenciam a ordem dos nós, sem excluir nós por incompatibilidade com essas pistas.

O formulário oferece orçamentos de 25%, 50%, 75% e 100%. O resultado apresenta o UUID da execução, estado, explicação, motivo de encerramento, quantidade de nós contatados em relação aos elegíveis, tempo do orquestrador, expansões e campos transmitidos. Registros confirmados e candidatos são listados com seus identificadores e nós de origem. Uma área expansível permite consultar os contatos, limites e eventos de auditoria.

Foi incluído um formulário de recuperação por UUID. Esse mecanismo demonstra que o resultado permanece acessível depois de reiniciar a aplicação e não depende exclusivamente da memória do navegador ou do processo Python.

Após a identificação de dúvidas sobre resultados inconclusivos com orçamento de 100%, o formulário passou a explicar que orçamento e disponibilidade não são equivalentes. Inicialmente, o formulário explicava que uma consulta sem token podia reunir candidatos sem confirmar um registro. Em seguida, o token tornou-se obrigatório no formulário e na API, impedindo novas consultas sem chave por essa interface. O comportamento sem token permanece nos experimentos internos e no histórico. Os códigos de encerramento foram associados a explicações e orientações em linguagem natural.

O seletor “Exemplo para demonstração” oferece nove consultas conhecidas. Ao selecionar uma delas, a interface preenche o ato, o token e o orçamento, limpa as pistas de região e ano e informa a rodada e o nó esperados. A consulta só é enviada quando o usuário aciona “Executar busca”. A localização conhecida serve como roteiro demonstrativo; ela não é um parâmetro de entrada do priorizador ou do orquestrador.

A entrega dos arquivos da interface por HTTP e a sintaxe JavaScript foram verificadas. A revisão visual e os testes de interação em navegador, incluindo dispositivos móveis, ainda precisam ser concluídos.

## 6. Contratos da API e validação das entradas

| Método e rota | Função | Resposta principal |
|---|---|---|
| `POST /consultas` | Validar a entrada, executar a busca e persistir a execução. | `201`, resultado e cabeçalho `Location` com a rota de recuperação. |
| `GET /consultas/{id}` | Recuperar uma execução pelo UUID. | `200` com contexto e resultado; `404` para identificador inexistente. |
| `GET /nos` | Consultar cadastro e configuração dos nós. | `200`, sem conteúdo dos registros ou tokens. |
| `GET /openapi.json` | Disponibilizar o contrato da API. | Especificação OpenAPI gerada pela aplicação. |

Exemplo de corpo de requisição para uma demonstração:

```json
{
  "act": "nascimento",
  "purpose": "localizar_nascimento_sintetico",
  "token": "DEMO-NASC-002",
  "region": null,
  "year": null,
  "budget_fraction": 0.5
}
```

Esse exemplo corresponde a uma consulta de nascimento com orçamento de 50% e sem pistas de região e ano. Na base padrão de 60 nós, o registro está em `N-18` e deve ser localizado na sétima rodada, quando não houver falhas ou esgotamento do prazo.

As entradas são validadas de forma estrita. Os atos aceitos são `nascimento`, `casamento` e `obito`; as regiões são `R1` a `R6`; o ano, quando informado, deve ser inteiro entre 2000 e 2026. A fração de orçamento deve ser finita, maior que zero e menor ou igual a um. O token é obrigatório e deve ter de 1 a 128 caracteres, sem estar vazio ou conter espaços externos. Campos adicionais são rejeitados.

A finalidade deve corresponder ao ato: `localizar_nascimento_sintetico`, `localizar_casamento_sintetico` ou `localizar_obito_sintetico`. Essa verificação assegura a consistência com a rota, mas não representa uma autorização de acesso de usuário final.

Entradas inválidas retornam `422`, falhas de acesso ou persistência no banco, no serviço de aplicação, retornam `503` e erros inesperados da API recebem resposta `500` sanitizada. Uma execução de busca inconclusiva pode retornar `201`, pois o recurso de consulta foi criado e persistido. Assim, resultado inconclusivo e erro HTTP não são tratados como equivalentes.

## 7. Priorização, orçamento e critérios de parada

### 7.1 Priorização por regras

O priorizador `regras-v1` realiza uma ordenação lexicográfica. Primeiro considera a compatibilidade do tipo de ato; em seguida, a correspondência de região; depois, a inclusão do ano no intervalo declarado pelo nó; por fim, utiliza o identificador do nó como desempate. A ausência de uma pista é neutra.

A ordenação não lê registros nem utiliza a verdade de referência. Os metadados são pistas, não provas de localização. Um nó habilitado com metadados incompatíveis pode permanecer no final da ordem e ser alcançado pela expansão. Na carga padrão, todos os nós declaram os três atos; portanto, esse primeiro critério não os diferencia. Sem região e ano, a ordem é determinada pelos identificadores.

Não há modelo probabilístico treinado, inferência de IA, pesos aprendidos ou medição de calibração nesta versão. A implementação por regras constitui a linha de base para uma comparação futura.

### 7.2 Limites de execução

O orçamento máximo de tentativas é calculado por:

`B = teto(f × N)`

Nessa expressão, `f` é a fração de orçamento e `N` é a quantidade de nós elegíveis. Com 60 nós habilitados, os orçamentos de 25%, 50%, 75% e 100% permitem, respectivamente, até 15, 30, 45 e 60 contatos.

| Parâmetro da aplicação | Valor configurado |
|---|---:|
| Orçamento padrão | 50% dos elegíveis |
| Teto da política REF-06 | 100% dos elegíveis |
| Tamanho de rodada | Até 3 nós |
| Limite de concorrência por busca | 4 contatos |
| Prazo global do orquestrador | 5.000 ms |
| Timeout por nó | 800 ms |

Como o lote padrão contém três nós, a busca progressiva normalmente tem no máximo três contatos simultâneos, embora o limitador permita quatro. As tentativas que terminam em erro ou timeout também consomem orçamento.

O orquestrador aguarda o término da rodada em andamento para processar as evidências. Uma confirmação impede novas rodadas, mas não desfaz os contatos já iniciados no mesmo lote. Sem confirmação, a expansão só ocorre enquanto houver nós dentro do orçamento e tempo restante.

O prazo de 5.000 ms cobre o orquestrador, incluindo os contatos aos nós. Ele não representa um prazo total de ponta a ponta do `POST`, pois preparação e gravação final ocorrem fora desse intervalo. Conexões e comandos SQL possuem limites próprios, e a limpeza de recursos após cancelamento pode acrescentar latência ao prazo nominal.

### 7.3 Significado dos resultados

| Resultado | Condição e interpretação |
|---|---|
| **Encontrado** | Pelo menos um registro retornado apresenta token igual ao da consulta e tipo de ato compatível. A confirmação segue a regra da PoC, sem prova criptográfica de autenticidade. |
| **Inconclusivo** | A busca termina sem confirmação suficiente, por exemplo por limite de orçamento, prazo, falha, ausência de token ou candidatos não confirmados. |
| **Não encontrado no escopo** | Todos os nós elegíveis foram contatados sem falhas, existe token de consulta e não restam correspondências ou candidatos pendentes. A conclusão se limita ao universo consultado. |

Um orçamento de 100% apenas permite consultar todos os nós elegíveis. Ele não garante que os nós respondam, que o prazo seja suficiente ou que exista uma chave para confirmação. Por isso, uma consulta com falhas pode continuar inconclusiva mesmo com orçamento máximo. O caso sem token também permanece inconclusivo no núcleo experimental, mas novas requisições à API sem token são rejeitadas antes da execução.

Entre os motivos registrados estão `correspondencia_suficiente`, `orcamento_esgotado`, `prazo_global_esgotado`, `nos_esgotados_com_falhas`, `sem_chave_inequivoca`, `candidatos_nao_confirmados`, `sem_nos_elegiveis` e `nos_esgotados_sem_correspondencia`. A recuperação após uma interrupção utiliza `execucao_interrompida`.

## 8. Persistência, auditoria e recuperação

O esquema utiliza tabelas relacionais para identidade e associações, com campos JSON para informações variáveis de cadastro, contexto e resultado.

| Tabela | Conteúdo persistido |
|---|---|
| `nodes` | Identificador e metadados de cobertura, habilitação, comportamento e atraso. |
| `synthetic_records` | Identificador do registro, nó associado, tipo de ato e token sintético. |
| `datasets` | Identificador da versão e manifesto da carga, incluindo semente e quantidades. |
| `executions` | UUID, datas de criação e término, estado de processamento, contexto e resultado. |
| `audit_events` | UUID da execução, sequência do evento e conteúdo de auditoria. |

O contexto persistido inclui os parâmetros não secretos, a indicação de presença de token, versões do conjunto de dados, rota, política e priorizador, limites efetivos, lista de elegíveis, ordem de consulta e cadastro utilizado. Guardar esse contexto permite interpretar um resultado antigo mesmo depois da expansão da base ou de mudanças nos nós.

O token de entrada não é copiado para o histórico. Os registros confirmados e candidatos são serializados para a resposta pública apenas com identificador e ato, mantendo as associações com suas fontes. Os tokens sintéticos continuam armazenados na tabela de registros, pois são necessários para a simulação de correspondência.

A auditoria registra início, contatos, expansões e encerramento. Um evento de contato contém nó, estado da resposta, duração, rodada, motivo, nomes dos campos transmitidos e volumes lógicos. Os valores dos tokens e o conteúdo dos registros não integram esses eventos. A sequência persistida define a ordem de leitura da trilha.

Ao concluir normalmente, resultado e eventos são salvos em uma transação. Os eventos intermediários são mantidos em memória até esse momento. Portanto, uma falha abrupta antes da gravação final pode perder essa trilha intermediária. Na inicialização seguinte, execuções que permaneceram em andamento são encerradas como inconclusivas por interrupção, com métricas explicitamente incompletas. Não há retomada automática nem reconstrução de contatos não persistidos.

A recuperação pressupõe uma única instância da aplicação. Executar vários workers ou réplicas exigiria um mecanismo para distinguir uma execução abandonada de outra ainda ativa. Esse suporte distribuído não foi implementado.

## 9. Dados sintéticos e demonstrações

A carga atual utiliza a versão `synthetic-v3-seed-42` na configuração padrão. O conjunto contém 60 nós, identificados de `N-00` a `N-59`, seis regiões fictícias e 1.809 registros, sendo 603 de cada tipo de ato.

Existem 1.800 registros com tokens sequenciais de `SYN-0000` a `SYN-1799`. O resto da divisão do número por três determina o ato: zero para nascimento, um para casamento e dois para óbito. A distribuição entre os nós utiliza sorteio com semente fixa e pesos desiguais. Os 900 registros originais permanecem nos primeiros 30 nós; os 900 novos registros sequenciais são distribuídos entre os nós acrescentados. Outros nove registros possuem tokens de demonstração e posições fixas.

A carga é idempotente: repetir a mesma versão não duplica dados. A atualização da versão anterior acrescenta nós e registros, preservando os identificadores e localizações já existentes, o histórico de consultas e as configurações de falha dos nós. Conflitos detectados durante a atualização interrompem a transação em vez de sobrescrever registros. Uma semente incompatível com a carga existente é rejeitada.

| Tipo de ato | Token demonstrativo | Nó do registro | Orçamento do exemplo | Rodada esperada |
|---|---|---|---:|---:|
| Nascimento | `DEMO-NASC-001` | N-00 | 25% | 1 |
| Casamento | `DEMO-CASA-001` | N-01 | 25% | 1 |
| Óbito | `DEMO-OBIT-001` | N-02 | 25% | 1 |
| Nascimento | `DEMO-NASC-002` | N-18 | 50% | 7 |
| Casamento | `DEMO-CASA-002` | N-19 | 50% | 7 |
| Óbito | `DEMO-OBIT-002` | N-20 | 50% | 7 |
| Nascimento | `DEMO-NASC-003` | N-54 | 100% | 19 |
| Casamento | `DEMO-CASA-003` | N-55 | 100% | 19 |
| Óbito | `DEMO-OBIT-003` | N-56 | 100% | 19 |

Essas expectativas pressupõem os 60 nós habilitados, sem pistas de região e ano, comportamento normal e tempo suficiente. Falhas configuradas anteriormente são preservadas e podem alterar o resultado. Os IDs dos registros demonstrativos são independentes dos tokens; os tokens apresentados na tabela são exemplos sintéticos públicos, não credenciais.

Para demonstrar o efeito do orçamento, a consulta de nascimento com `DEMO-NASC-003` deve ser inconclusiva em 50%, pois `N-54` está além dos primeiros 30 contatos, e encontrada em 100%. Para demonstrar ausência, utiliza-se `ABSENT` com o ato nascimento e orçamento de 100%, desde que todos os nós respondam sem falhas. Na API atual, token ausente, nulo ou vazio gera erro de validação `422`; essa entrada não executa a busca. O caso sem chave permanece nos experimentos internos.

## 10. Experimentos e métricas preliminares

### 10.1 Organização dos casos

A avaliação experimental utiliza casos controlados, também chamados fixtures, separados da base PostgreSQL da aplicação. Cada caso declara respostas, condições dos nós e registros relevantes conhecidos pelo avaliador. Em geral, esses casos utilizam 12 nós; há também um caso sem elegíveis.

Foram mantidas as dez famílias anteriores e acrescentadas seis, totalizando 16: primeira rodada; falha com expansão; alvo além do orçamento; ausência de token; ausência de registro; alvo indisponível; candidatos ambíguos; resposta falsa; resposta parcial; ausência de nós elegíveis; alvo duplicado; metadados incorretos; ausência de pistas; timeout por nó; prazo global; e distribuição concentrada.

O arranjo executado combina três atos, três sementes de geração — 42, 73 e 101 —, quatro orçamentos e duas estratégias progressivas: ordem fixa e regras. Isso corresponde a 144 configurações de caso, 1.152 execuções progressivas e 576 execuções de referência exaustiva. As repetições de orçamento, ato ou semente não constituem novas famílias independentes de cenário.

O resultado esperado de cada execução é declarado a partir da configuração do caso e comparado com estado e motivo observados. Foram registradas zero divergências nessas comparações. Esse resultado significa aderência ao comportamento esperado, inclusive quando o caso foi construído para expor uma falha de confirmação.

### 10.2 Referência exaustiva e diferenças de limites

A referência consulta todos os elegíveis, com a mesma disponibilidade simulada, concorrência e timeout por nó da estratégia progressiva correspondente. Ela não possui orçamento parcial nem prazo global e não interrompe o processamento ao localizar uma correspondência. Seu objetivo é estabelecer quais registros relevantes eram alcançáveis nas condições do caso.

Os experimentos empregam limites próprios, diferentes dos valores da interface: timeout de 20 ms por nó; prazo global de 2.000 ms nos casos comuns e de 10 ms no cenário de prazo; atraso nominal de 1 ms nos nós comuns e de 40 ms nos nós definidos como lentos. As alterações de política são versionadas explicitamente.

Essas diferenças impedem interpretar a comparação como uma disputa sob limites globais idênticos. A referência informa alcançabilidade e custo de percorrer o universo, enquanto as estratégias progressivas operam com parada antecipada e restrições adicionais.

### 10.3 Métricas utilizadas

A localização relativa é calculada por consulta. Entre os casos em que a referência alcançou pelo menos um registro relevante, verifica-se em quantos a estratégia retornou algum desses registros, seja como confirmado ou candidato. Portanto, essa medida não equivale à recuperação de todos os registros relevantes nem à taxa de confirmação.

`Localização relativa = consultas com algum relevante recuperado / consultas com algum relevante alcançável pela referência`

Casos sem registro relevante alcançável são analisados separadamente e excluídos desse denominador. Em cada grupo da tabela abaixo existem 144 consultas, das quais 81 possuem algum registro relevante alcançável.

| Métrica | Definição operacional |
|---|---|
| Confirmações incorretas | Número de execuções com pelo menos um registro confirmado que não pertence à verdade de referência do caso. |
| Nós contatados | Tentativas efetivamente iniciadas, incluindo falhas e timeouts. |
| Latência | Tempo do orquestrador; são exportados valores por execução e percentil 95 agregado. |
| Expansões | Quantidade de eventos de abertura de novas rodadas; também se calcula a proporção de execuções com alguma expansão. |
| Campos transmitidos | Soma da quantidade de campos presentes nos pedidos de cada contato; três sem token e quatro com token. |
| Bytes lógicos | Tamanho da representação JSON de pedidos e respostas internas, sem overhead de transporte. |
| Negativos prematuros | Execuções que declaram ausência apesar de existir relevante alcançável pela referência. |

A contagem de campos é um indicador de exposição de atributos, não uma medida de risco de privacidade. Da mesma forma, os bytes lógicos não equivalem ao tráfego real de rede.

### 10.4 Resultados registrados

A tabela reproduz os valores do artefato `output/resultados_preliminares.md`. Os tempos pertencem à execução registrada e variam conforme ambiente e agendamento. Não são tempos de uma rede distribuída nem medições de acesso à base de 1.809 registros.

| Estratégia | Orçamento | Localização relativa | Execuções com confirmação incorreta | Nós médios | Latência p95 (ms) | Execuções com expansão | Total de campos enviados |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ordem fixa | 25% | 22,2% | 9 | 2,81 | 21,25 | 0,0% | 1.593 |
| Ordem fixa | 50% | 44,4% | 9 | 4,88 | 22,68 | 68,8% | 2.754 |
| Ordem fixa | 75% | 66,7% | 9 | 6,75 | 24,08 | 68,8% | 3.807 |
| Ordem fixa | 100% | 88,9% | 9 | 8,25 | 25,26 | 68,8% | 4.644 |
| Regras | 25% | 33,3% | 6 | 2,81 | 11,27 | 0,0% | 1.593 |
| Regras | 50% | 48,1% | 9 | 4,75 | 22,47 | 64,6% | 2.682 |
| Regras | 75% | 66,7% | 9 | 6,44 | 24,17 | 64,6% | 3.627 |
| Regras | 100% | 88,9% | 9 | 7,94 | 25,56 | 64,6% | 4.464 |
| Exaustiva | Sem teto parcial ou prazo global | 100% por definição | Não aplica confirmação | 11,25 | 63,40 | Não se aplica | 6.372 |

Cada linha agrega 144 execuções. Para a referência, foi selecionada uma execução por configuração, correspondente à rodada experimental de orçamento 100%, evitando quadruplicar os totais na tabela. A média de 11,25 nós da referência inclui os casos sem elegíveis, além dos casos com 12 nós.

Com orçamento de 25%, a ordenação por regras localizou registros relevantes em 33,3% dos casos alcançáveis, contra 22,2% da ordem fixa. Com 50%, os valores foram 48,1% e 44,4%. Esses resultados descrevem as fixtures utilizadas; não sustentam uma afirmação de superioridade geral ou estatisticamente demonstrada.

Em 100%, ambas as estratégias atingiram 88,9%, abaixo da referência. A inspeção das linhas experimentais mostra que as nove perdas de localização nesse orçamento pertencem ao cenário de resposta falsa. A regra aceita um token coincidente de um registro forjado e encerra a busca antes de localizar o alvo correto. Esse comportamento demonstra que ampliar o orçamento não resolve uma regra de confirmação vulnerável.

Os metadados dos casos foram gerados independentemente dos alvos e não houve treinamento de modelo. As sementes variam metadados e parte das posições, mas não tornam todas as configurações amostras independentes de uma população real. Não foram calculados intervalos de confiança. A ampliação posterior da base de demonstração não recalculou estes experimentos, que continuam sendo evidência funcional em fixtures.

## 11. Testes e evidências de verificação

A última execução registrada da suíte terminou com 34 testes aprovados. A distribuição é: nove testes do núcleo de busca, sete das rotas, cinco da avaliação, dez no módulo de integração/priorização e três do contrato de entrada da API. O módulo de integração reúne nove testes com PostgreSQL e um teste de ordenação por metadados. Os três testes de entrada verificam a rejeição de tokens ausentes, nulos ou vazios, a aceitação de ano omitido ou nulo e dos limites 2000 e 2026, e a rejeição de anos fora da faixa ou com tipo inválido antes de iniciar a busca.

Os testes verificam orçamento, concorrência, parada após confirmação, expansão, ausência de token, atos incompatíveis, respostas inválidas, timeouts, finalidade e versões de rota. Na integração, foram verificados os três atos, os estados da busca, validação de entrada, sanitização de erros, recuperação após reinicialização, persistência da auditoria e ausência de tokens em respostas e logs capturados.

A carga ampliada foi verificada com consultas dos nove tokens pela API. Os resultados apresentaram as fontes e as quantidades de expansão esperadas. Também foi verificada a diferença entre o orçamento insuficiente e o suficiente para a localização tardia.

O teste de atualização cria um schema temporário com a carga anterior, incluindo registros, uma execução histórica e uma configuração de indisponibilidade. Após a ampliação, verifica a preservação dos 900 registros originais e suas posições, do resultado histórico e da configuração do nó, além das novas quantidades e da idempotência.

Há duas evidências de persistência que devem ser distinguidas no relatório:

- O teste HTTP com parada e reinício reais da API e do PostgreSQL confirmou três resultados idênticos antes e depois do reinício. O artefato salvo em `output/smoke_http.json` pertence à carga v2, com 30 nós.
- A suíte mais recente, com a carga v3 de 60 nós, verifica reinicialização da aplicação, recuperação, atualização da carga e as demonstrações. Essa evidência não substitui um novo teste de parada real do banco com a carga ampliada.

A integração foi realizada em PostgreSQL 14.23 local e Python 3.14.5. A configuração Docker utiliza a imagem PostgreSQL 17 e Python 3.14. As verificações registradas incluem a validação sintática do Compose, do JavaScript e dos módulos Python, mas não estabelecem uma execução completa validada dos contêineres nem uma revisão visual do frontend.

## 12. Segurança e privacidade

A aplicação utiliza somente dados sintéticos. Não há nomes, documentos pessoais ou certidões reais na estrutura de registros implementada. O token é uma chave artificial de correspondência e não uma credencial de autenticação.

O pedido aos nós é minimizado para identificador da consulta, ato, finalidade e token quando disponível. Região, ano, orçamento e estado do planejador permanecem no planejamento local. A finalidade acompanha o pedido, mas o adaptador simulado confia na validação efetuada pela aplicação; não existe uma autorização independente em cada nó.

As consultas SQL são parametrizadas. A API rejeita campos extras e não reproduz os valores recebidos nas mensagens de validação. Respostas públicas de consultas e eventos de auditoria omitem tokens. A interface utiliza `textContent` para inserir dados retornados, e a aplicação envia cabeçalhos `no-store`, `nosniff` e uma política de conteúdo restritiva. A execução documentada desativa o access log e não introduz logs de corpos de requisição.

As credenciais do banco são fornecidas por variáveis de ambiente. O arquivo `.env` é ignorado pelo versionamento e excluído do contexto da imagem Docker. O script cria uma senha aleatória quando o arquivo não existe e preserva um arquivo já existente. A aplicação do contêiner é executada por um usuário sem privilégios de root e as portas publicadas no host ficam restritas a `127.0.0.1`.

Os tokens de demonstração são publicados intencionalmente no catálogo de exemplos. Isso não deve ser confundido com exposição de credenciais: são valores artificiais destinados à apresentação da PoC. Os tokens dos registros permanecem acessíveis a quem possui acesso direto ao banco.

Continuam pendentes autenticação, autorização por usuário e finalidade, autenticidade das respostas dos nós, TLS para uso compartilhado, segregação por papéis de banco, política de retenção, gestão de segredos de produção e proteção da auditoria contra alteração. A execução local não deve ser apresentada como atendimento completo de requisitos de segurança de produção.

## 13. Problemas encontrados e soluções

| Problema observado ou identificado | Solução aplicada | Evidência e limite |
|---|---|---|
| A data de término era serializada em UTC na criação e com outro fuso após a leitura do banco. | Normalização das datas públicas para UTC. | Comparação exata dos resultados recuperados passou. |
| Uma operação SQL em thread não era cancelada junto com a espera do timeout do nó. | Uso de conexão psycopg assíncrona por contato para leitura dos registros. | Integração e cenários de timeout passaram após a alteração. |
| O formulário não explicava suficientemente por que 100% poderia resultar em inconclusivo. | Ajuda contextual para ausência de token, distinção entre orçamento e disponibilidade e explicações dos motivos de encerramento. | Sintaxe JavaScript verificada; revisão visual ainda pendente. |
| A escolha manual de tokens dificultava uma demonstração previsível. | Nove registros de posição conhecida e seletor que preenche consultas. | Todos os nove exemplos foram verificados pela API. |
| A comparação de eventos em um teste dependia da ordem implícita do banco. | Ordenação explícita pela coluna `sequence` no teste. | A suíte passou com a base ampliada. |
| A ampliação da carga poderia comprometer dados existentes. | Atualização transacional aditiva, verificação de conflitos e preservação de histórico e configurações. | Teste de migração da carga v2 para v3 e teste de idempotência. |
| O serviço Docker não estava disponível durante as verificações iniciais. | Uso de PostgreSQL local isolado para testes; configuração de contêineres mantida para reprodução. | Banco real verificado localmente; validação integral do ambiente Docker permanece a repetir. |

O problema de resultado inconclusivo com orçamento máximo não foi “corrigido” convertendo esse estado em sucesso. A condição permanece válida quando há falhas ou quando o prazo acaba. A interface apresenta explicações e exemplos com resultados esperados verificáveis; adicionalmente, novas consultas na API exigem token para impedir que a falta dessa chave seja confundida com falha de orçamento. O núcleo experimental continua permitindo investigar o cenário sem token.

## 14. Reprodução da aplicação e das verificações

### 14.1 Inicialização com Docker

Com Docker Desktop ou Docker Engine e Compose ativos, executar na raiz do projeto:

```sh
./scripts/docker.sh up
```

O procedimento constrói a imagem da aplicação, inicia o PostgreSQL, espera sua verificação de saúde, aplica as migrações Alembic, carrega ou atualiza os dados sintéticos e inicia um worker Uvicorn. A aplicação fica disponível em `http://127.0.0.1:8000`.

Os comandos auxiliares são:

```sh
./scripts/docker.sh status
./scripts/docker.sh logs
./scripts/docker.sh restart
./scripts/docker.sh down
```

O encerramento pelo script preserva o volume do banco. A opção `docker compose down -v` remove esse volume e não deve ser utilizada quando se deseja manter dados e histórico. Para aplicar alterações de código, deve-se executar novamente `up`, que reconstrói a imagem. A reinicialização por si só não incorpora arquivos alterados na imagem.

### 14.2 Execução manual

Em um ambiente Python com acesso a um PostgreSQL, instalar as dependências e fornecer `DATABASE_URL` para o banco desejado:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock
# Definir DATABASE_URL com usuário, senha, host, porta e banco do ambiente.
alembic upgrade head
python -m ref05.seed --seed 42
uvicorn ref05.api:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

A configuração da URL e a alternativa de usar somente o banco do Compose estão detalhadas no README. O valor da senha não deve ser incluído no relatório.

### 14.3 Testes automatizados

Para executar a suíte completa, deve-se preparar um banco de teste isolado e definir `TEST_DATABASE_URL` apontando para ele. O exemplo abaixo pressupõe que essa variável já contém a URL correta e está exportada no ambiente:

```sh
source .venv/bin/activate
DATABASE_URL="$TEST_DATABASE_URL" alembic upgrade head
python -m unittest discover -s tests -v
```

Sem `TEST_DATABASE_URL`, os testes que precisam do PostgreSQL são ignorados. Portanto, uma execução com testes ignorados não deve ser relatada como validação completa da integração. Os testes gravam histórico, criam um schema temporário e alteram configurações de nós durante a execução; por esse motivo, o banco deve ser exclusivo para verificação.

### 14.4 Experimentos e persistência por HTTP

A avaliação funcional pode ser executada sem banco ativo:

```sh
python -m ref05.experiments --output output
```

Os arquivos produzidos são `experimentos.json`, `experimentos.csv` e `resultados_preliminares.md`. O JSON conserva manifesto, configurações e agregados; o CSV contém métricas por execução; o Markdown contém a tabela e a análise resumida.

Com a aplicação ativa, a verificação HTTP cria e salva três consultas:

```sh
python scripts/smoke_http.py
```

Depois de reiniciar aplicação e banco preservando os dados, executar:

```sh
python scripts/smoke_http.py --verify
```

A segunda etapa compara os resultados recuperados com os salvos na primeira. Para verificar os mesmos UUIDs, não se deve executar novamente a primeira etapa entre a gravação e a comparação. O script atual espera a carga ampliada de 60 nós; a evidência histórica já salva foi produzida antes dessa ampliação.

## 15. Estado atual e próximas atividades

| Funcionalidade | Estado ao final desta etapa |
|---|---|
| Interface de consulta e recuperação | Implementada; validação visual e de interação em navegador pendente. |
| API e fluxo integrado | Implementados e testados com PostgreSQL local. |
| Persistência, migrações e carga | Implementadas; atualização da base e preservação de histórico verificadas. |
| Busca progressiva e limites | Implementados e cobertos por testes. |
| Priorização por regras | Implementada e versionada. |
| Dados e exemplos demonstrativos | 60 nós, 1.809 registros e nove tokens positivos verificados. |
| Auditoria | Persistência final implementada; gravação incremental e proteção contra alteração pendentes. |
| Experimentos | Resultados preliminares em fixtures disponíveis; avaliação sobre a base persistida pendente. |
| Docker | Arquivos e script implementados, configuração validada; execução integral a validar no ambiente de demonstração. |
| Prioridade por IA | Pendente; nenhum modelo em produção ou treinamento concluído. |
| Federação HTTP real | Pendente; nós continuam simulados. |
| Segurança para múltiplos usuários | Pendente; sem autenticação e autorização por usuário. |

As próximas atividades recomendadas são: validar a interface e o ambiente Docker usados na apresentação; repetir o teste de reinício real com a carga de 60 nós; executar experimentos sobre o fluxo integrado com banco; melhorar a confirmação diante de respostas falsas; ampliar a análise estatística; implementar um modelo probabilístico comparável à linha de base; e, antes de uso compartilhado, acrescentar controles de acesso, proteção de transporte e auditoria incremental.

## 16. Fontes internas e rastreabilidade

Este texto descreve a implementação e os resultados locais, sem adicionar conclusões externas ou resultados não medidos. Os principais pontos de conferência são:

| Artefato | Conteúdo que fundamenta o relatório |
|---|---|
| [README](../README.md) | Inicialização, comandos, contrato HTTP e roteiro básico. |
| [API](../ref05/api.py) e [serviço de aplicação](../ref05/service.py) | Validação, endpoints, integração e persistência de execuções. |
| [Orquestrador](../ref05/search.py), [rotas](../ref05/routes.py) e [priorizador](../ref05/prioritizer.py) | Regras de busca, limites, confirmação, auditoria e ordenação. |
| [Modelos do banco](../ref05/db.py) e [migração inicial](../migrations/versions/0001_initial.py) | Tabelas, campos e associações persistidas. |
| [Carga sintética](../ref05/seed.py) e [catálogo de demonstrações](../ref05/static/demonstracoes.json) | Quantidades, geração, atualização e exemplos positivos. |
| [Testes de integração](../tests/test_integration.py) e [registro de verificação](verificacao.md) | Testes com PostgreSQL, demonstrações, preservação de histórico e limitações das evidências. |
| [Avaliador experimental](../ref05/experiments.py) e [métricas](../ref05/evaluation.py) | Cenários, referência exaustiva, medidas e agregação. |
| [Resultados por execução](../output/experimentos.csv), [manifesto e agregados](../output/experimentos.json) e [tabela preliminar](../output/resultados_preliminares.md) | Valores experimentais reproduzidos neste texto. |
| [Evidência HTTP histórica](../output/smoke_http.json) | Resultados persistidos na configuração anterior de 30 nós. |
| [Docker Compose](../compose.yaml), [Dockerfile](../Dockerfile) e [script de inicialização](../scripts/docker.sh) | Configuração de execução e gerenciamento dos serviços. |

Para incorporar o conteúdo ao relatório principal, a descrição de arquitetura e funcionamento pode compor a seção de implementação; as métricas e a tabela, a seção de resultados preliminares; e as pendências e limites de verificação, a seção de discussão e trabalhos futuros.
