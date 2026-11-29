# Busca Federada Inteligente por Tipo de Ato — REF-05

A base local atual contém **1.101.809 registros**, após a carga adicional de um milhão. Veja a [reavaliação com a base ampliada](output/avaliacao_1000000/README.md). Os relatórios de 101.809 registros foram preservados como referência histórica.

O [relatório explicado de desenvolvimento e resultados](docs/relatorio_desenvolvimento/README.md)
reúne nove capítulos sobre a implementação, os experimentos, a recuperação de registros,
as limitações de identificação e o atendimento à REF-05.

PoC local de consulta de nascimento, casamento e óbito, com interface, FastAPI, PostgreSQL, busca progressiva, priorização por regras e auditoria. Utiliza exclusivamente dados sintéticos. Não conectar a cadastros reais.


## Entrega atual para apresentação

O recorte é **rotas declarativas por ato e busca minimizada com orçamento e explicação**.
A API usa rotas v2 em `ref05/routes/apresentacao`; as rotas v1 são preservadas para
regressão. Nascimento compara ano e região quando informados; casamento exige
verificação de ambiguidade; óbito exige evidência temporal, registrando pendência
quando indisponível. Todas verificam tipo e identificação sintética. As regras são
de demonstração acadêmica e não representam exigências legais de registro civil.

A interface apresenta checklist, pendências, fontes, expansões e motivos de prioridade.
**Encontrado** significa correspondência de token/ato. **Rota completa** significa
que as verificações obrigatórias também foram concluídas. Nome parcial nunca
confirma identidade. Uma rota pode localizar um registro e manter pendências.

Demonstração reproduzível sem PostgreSQL ou provedor:

```sh
python -m ref05.presentation
```

Com Node.js disponível, execute também `node scripts/check_presentation_ui.cjs` para verificar a renderização estrutural.

Gera `output/apresentacao_ref05.json` com seis cenários, incluindo falha inicial,
expansão explicada, orçamento insuficiente e pistas divergentes. Consulte o
[roteiro atualizado](docs/apresentacao_ref05.md).

As denominações REF-06 e REF-07 abaixo identificam etapas históricas de evolução.
O catálogo v2 é o padrão atual da aplicação. Jev é opcional; o padrão é regras.
A prioridade é calculada antes das rodadas; atualização probabilística e calibração
permanecem extensões de pesquisa. Não se alega probabilidade aprendida ou ganho garantido.

## Iniciar tudo com Docker

Inicie o Docker Desktop e execute na raiz do projeto:

```sh
./scripts/docker.sh
```

Abra <http://127.0.0.1:8000>. O script cria `.env` com senha aleatória caso o arquivo não exista, constrói a imagem da aplicação e inicia PostgreSQL e FastAPI. A aplicação aplica migrações e carrega os dados sintéticos automaticamente antes de servir a interface. Não é necessário instalar Python no host. Um `.env` existente é preservado e precisa conter `POSTGRES_PASSWORD`.

```sh
./scripts/docker.sh logs     # Acompanhar logs; Ctrl+C sai da visualização
./scripts/docker.sh status   # Verificar serviços
./scripts/docker.sh restart  # Reiniciar preservando os dados
./scripts/docker.sh down     # Parar serviços, preservando o volume do banco
```

A interface e o banco são publicados apenas em `127.0.0.1`, nas portas 8000 e 5432. Essas portas precisam estar livres. Mantenha a senha do `.env` ao reutilizar o volume existente. A configuração `DATABASE_URL` do host não é usada pelo contêiner: ele monta a conexão interna com o serviço `db` e codifica a senha corretamente. Execute novamente `./scripts/docker.sh up` após alterar o código para reconstruir a imagem.

## Iniciar com Python no host

Requisitos: Python 3.11 ou superior, Docker com Compose e serviço Docker ativo. A implementação foi verificada com Python 3.14 e PostgreSQL local. Execute os comandos na raiz do projeto.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

`requirements.lock` registra também as versões transitivas usadas na verificação. Para reproduzir esse ambiente, use `pip install -r requirements.lock` no lugar da instalação acima.

Edite `.env`, escolhendo uma senha local e usando o mesmo valor em `POSTGRES_PASSWORD` e `DATABASE_URL`. Se a senha contiver caracteres especiais, codifique-os na URL. O arquivo não é versionado. Carregue as variáveis na sessão do terminal:

```sh
set -a
source .env
set +a
docker compose up -d --wait db
alembic upgrade head
python -m ref05.seed --seed 42
uvicorn ref05.api:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Abra <http://127.0.0.1:8000>. A API funciona com **uma instância e um worker**; não usar `--workers` nem réplicas. Na inicialização, consultas abandonadas em andamento são marcadas como inconclusivas. Não há retomada automática. Reinícios normais preservam resultados, métricas e auditoria no banco.

Nesta alternativa, o comando Compose inicia somente o banco; a API roda no ambiente Python do host. Se o `.env` foi criado pelo script Docker, acrescente `DATABASE_URL` conforme `.env.example`, usando a senha já existente. O volume `pgdata` preserva os dados. `docker compose down` preserva esse volume; a opção `-v` o remove e deve ser evitada se quiser manter o histórico. Alternativamente, aponte `DATABASE_URL` para um PostgreSQL existente e execute migração e carga.

A carga cria 60 nós, seis regiões e 1.809 registros (603 por ato), com distribuição desigual. Bancos da versão anterior são atualizados sem apagar registros ou histórico; configurações existentes dos nós são preservadas. Repetir a mesma semente não altera dados nem duplica registros. Uma semente diferente exige banco vazio; a carga não apaga histórico.

## Demonstração pela interface

Quando uma busca recupera candidatos sem confirmar identidade, a interface destaca
**Candidatos encontrados** e informa a quantidade. A situação da execução continua
visível separadamente como **Inconclusivo**, com orçamento, prazo ou pendências.
Isso distingue recuperação de candidatos de confirmação de identidade; o contrato
HTTP e os estados persistidos permanecem os mesmos.


Escolha um item em **Exemplo para demonstração** para preencher um dos nove tokens conhecidos. Veja o [roteiro completo, com nós e resultados esperados](docs/demonstracao.md). Execute `./scripts/docker.sh up` para reconstruir a aplicação e carregar a expansão automaticamente.

Selecione nascimento e mantenha a finalidade preenchida automaticamente:

| Token | Orçamento | Resultado esperado |
|---|---|---|
| `SYN-0000` | 50% | Encontrado; registro `REC-0000` em `N-00`. |
| `ABSENT` | 25% | Inconclusivo por orçamento esgotado. |
| `ABSENT` | 100% | Não encontrado no escopo, se todos os nós estiverem normais. |
| Vazio | Qualquer | Entrada rejeitada: o token é obrigatório. |

Copie o UUID exibido, reinicie a aplicação e use “Recuperar execução”. O resultado é lido do banco; a consulta não é refeita. Região e ano são pistas opcionais para ordenação, e não filtros que excluem nós. O ano aceita valores inteiros entre 2000 e 2026; deixe-o vazio quando não souber. O token é obrigatório no formulário e na API (ausente, nulo ou vazio retorna `422`).

Para simular falhas persistidas:

```sh
python -m ref05.nodes N-00 --behavior indisponivel
# ABSENT com 100% passa a ser inconclusivo por falhas.
python -m ref05.nodes N-00 --delay-ms 1000
# O atraso ultrapassa o timeout por nó (800 ms).
python -m ref05.nodes N-00 --behavior normal --delay-ms 2
```

A CLI é uma ferramenta local de operador com acesso ao banco; não representa autorização de usuário final.

## Contrato HTTP

- `POST /consultas`: retorna `201`, cabeçalho `Location`, UUID, parâmetros não secretos, política efetiva, nós elegíveis/ordenados e resultado. Recebe `act`, `purpose`, `token` obrigatório, `region` opcional (`R1` a `R6`), `year` opcional (2000–2026) e `budget_fraction` (0 < valor ≤ 1, padrão 0,5).
- `GET /consultas/{uuid}`: recupera o envelope persistido; `404` se inexistente. Durante execução, `status=em_andamento` e `result=null`.
- `GET /nos`: cadastro e configuração dos nós simulados, sem registros ou tokens.
- `GET /openapi.json`: contrato gerado pela aplicação. A interface Swagger externa foi desabilitada para manter a página sem dependências externas.

Exemplo de corpo de consulta:

```json
{"act":"nascimento","purpose":"localizar_nascimento_sintetico","token":"SYN-0000","region":null,"year":null,"budget_fraction":0.5}
```

Finalidades: `localizar_nascimento_sintetico`, `localizar_casamento_sintetico` e `localizar_obito_sintetico`. Entradas inválidas retornam `422` sem ecoar os valores enviados. Falhas de acesso/persistência retornam `503`. Falhas em nós são evidência de busca e podem produzir resultado inconclusivo com `201`; não são confundidas com falha HTTP. Erros inesperados da API retornam `500` sanitizado.

`metrics.elapsed_ms` mede o orquestrador, incluindo acesso aos registros pelos nós, mas não todo o POST nem a gravação final. Os bytes são volume lógico JSON, sem cabeçalhos HTTP/TCP. O orçamento conta tentativas, inclusive erros e timeouts. A rodada corrente termina antes de confirmar a parada; não se abrem novas rodadas após confirmação.

As rotas REF-05 originais continuam com teto de 50%. A aplicação usa a versão explícita `ref05-{ato}-v2`, com teto de 100% e padrão de execução de 50%, lote 3, concorrência 4, prazo 5000 ms e timeout de nó 800 ms. O cliente só pode reduzir o teto. A interface não recebe limites arbitrários ou nomes de modelos.

## Testes e experimentos

Testes existentes, priorização e integração:

```sh
python -m unittest discover -s tests -v
```

Sem `TEST_DATABASE_URL`, os testes de integração são explicitamente ignorados. Para executá-los, crie um banco de teste vazio, aplique as migrações nele e configure a URL. Não use um banco com dados de trabalho: os testes criam histórico e alteram temporariamente a configuração de um nó.

```sh
DATABASE_URL="$TEST_DATABASE_URL" alembic upgrade head
python -m unittest discover -s tests -v
python -m ref05.experiments --output output
```

O cenário experimental sem token continua disponível no núcleo para avaliar evidência insuficiente; a API pública exige token para novas consultas. O avaliador não exige banco: usa respostas simuladas com 16 famílias de cenários, três atos, três sementes e quatro orçamentos, comparando ordem fixa e regras com referência exaustiva. Gera JSON, CSV e [tabela de resultados](output/resultados_preliminares.md). Essa medição funcional é separada do teste integrado com 1.809 registros persistidos; não representa benchmark de rede ou banco.

Verificação HTTP real, com a aplicação em execução:

```sh
python scripts/smoke_http.py
# Pare a API (Ctrl+C), reinicie o banco preservando o volume:
docker compose restart db
# Inicie novamente a API com o comando da seção inicial; em outro terminal:
python scripts/smoke_http.py --verify
```

O script salva resultados sanitizados e compara os três envelopes completos após o reinício. Não repita a primeira etapa se quiser verificar os mesmos UUIDs.

## Arquitetura, estado e próximos passos

Veja [arquitetura e controles](docs/arquitetura.md), [problemas e evidências](docs/verificacao.md) e [resultados preliminares](output/resultados_preliminares.md).

O priorizador por regras está implementado e versionado. Modelo probabilístico calibrado, nós HTTP distribuídos, autenticação e autorização por usuário permanecem pendentes; a priorização opcional por Jev está descrita abaixo. A igualdade do token não prova autenticidade: o cenário adversarial demonstra confirmações incorretas. O sistema é uma simulação local, não um serviço de certidões.

## Busca por pessoa e priorização Jev (REF-07)

A interface agora inicia no modo **Dados parciais da pessoa**. Os exemplos de pessoa
incluem nomes parciais, acentos, homônimos, pistas conflitantes e ausência de candidatos.
O modo de token e seus exemplos continuam disponíveis. As descrições anteriores de
"token obrigatório" se aplicam somente ao modo legado.

```json
{"act":"nascimento","purpose":"localizar_nascimento_sintetico","person":{"name":"Ana 00","year":2000,"region":"R1"},"budget_fraction":1}
```

Informe exatamente um de `token` ou `person`. Em `person`, `name` é obrigatório
(2–128 caracteres); `year` (ano aproximado do ato, 2000–2026) e `region` (R1–R6)
são opcionais. Não envie pistas também no nível superior nesse modo. Campos extras
são rejeitados. Nome é comparado localmente, sem distinguir caixa ou acentos;
todos os fragmentos informados precisam aparecer no nome do registro. Não há
correção de erros de digitação. Ordenação: nome exato, proximidade do ano, região,
ID. Ano e região não excluem registros. Resultados são sempre candidatos não
confirmados e o estado permanece `inconclusivo`, mesmo após consultar todos os nós.
Ausência de candidatos não comprova ausência da pessoa. Candidatos não interrompem
as rodadas; orçamento, falhas e prazo continuam explícitos.

A migração `0002` acrescenta campos sintéticos sem alterar histórico. Execute
`alembic upgrade head` e `python -m ref05.seed --seed 42`, ou reconstrua com
`./scripts/docker.sh up`. A carga v4 preenche deterministicamente campos novos
em bancos v2/v3, preservando tokens, IDs e configurações dos nós. Nenhum cadastro
real deve ser conectado.

O padrão continua sendo regras. Para habilitar Jev, configure no ambiente (ou no
`.env` utilizado pelo Compose):

```sh
SEARCH_PRIORITIZER=jev
TYPESAFE_API_KEY=sua-chave
JEV_MODEL=jev-latest
```

A chave fica somente no servidor. O adaptador chama diretamente
`https://api.typesafe.ai/v1/systemone`: envia ato, pistas de ano/região e cobertura
dos nós, com uma pergunta Score por nó. **Nunca envia nomes, tokens, registros ou
UUIDs de consulta.** Jev apenas ordena nós; não exclui nós nem confirma identidade.
O limite é 800 ms, sem repetição. Credenciais ausentes, falta de pistas de roteamento,
respostas inválidas e falhas usam a ordem por regras, com motivo sanitizado em
`snapshot.routing`. A versão efetiva do modelo, duração e bytes do pedido também
ficam nesse bloco. Para experimentos reproduzíveis, configure um modelo versionado
em vez do alias e registre o modelo retornado.

O histórico guarda presença de nome, mas não o nome nem o token. Comparações
públicas incluem nome exato, distância do ano e concordância da região, sem retornar
os dados pessoais. `metrics.inference_ms` mede a priorização (também no fallback);
`metrics.execution_ms` inclui leitura de metadados, priorização, preparação e busca,
mas exclui a gravação final e transporte HTTP. O benchmark mede duração total da
execução em memória, sem representar desempenho de PostgreSQL ou rede federada.

```sh
python -m ref05.person_experiments
# Opt-in: faz chamadas pagas ao provedor usando somente as pistas sintéticas:
python -m ref05.person_experiments --live-jev --output output/person_live.json
```

O relatório compara ordem fixa, regras e Jev nas mesmas consultas, duas sementes
reservadas e quatro orçamentos. Sem `--live-jev`, Jev aparece explicitamente como
ignorado. Mede recall de candidatos, alvo recuperado, contatos, bytes, fallback e
latência. Ganhos de velocidade ou recall não são presumidos. `output/person_experiments.json`
registra a execução local sem provedor.

Este protótipo implementa minimização, não certificação de conformidade LGPD.
Uso real exige avaliação de finalidade, base legal, retenção, autorização, contrato
com provedor e eventual transferência internacional. Pistas parciais não são
automaticamente dados anônimos.

## Gerar mais dados fictícios para testes

O módulo `ref05.fake_data` usa [Faker com locale pt_BR](https://faker.readthedocs.io/en/stable/locales/pt_BR.html)
para gerar nomes brasileiros **localmente**, sem API, chave ou envio de informações.
Instale as dependências atualizadas (`pip install -r requirements.txt`).

```sh
python -m ref05.fake_data --records 50000 --nodes 60 --seed 1234 --output output/fake_people_50k.json
```

O arquivo contém `manifest`, `nodes`, `records` e `examples`. Os registros têm o
mesmo formato do projeto: ID e token sintéticos, nó, ato, nome, ano do evento e
região. Não são gerados CPFs, telefones ou endereços. Os três atos são distribuídos
em proporções iguais, com diferença máxima de um registro; a distribuição entre
nós é desigual para exercitar orçamento e priorização.

Opções: `--records` (padrão 10.000), `--nodes` (60, máximo 10.000), `--seed` (1234),
`--missing-rate` (0,10 por campo: nome, ano e região) e `--homonym-rate` (0,15 de
probabilidade de reutilizar um nome anterior). Homônimos podem ocorrer também
naturalmente; não representam necessariamente a mesma pessoa. Os campos ausentes
são independentes. Ano e região conhecidos ficam nos limites aceitos pela API.
A mesma configuração e versão fixada do Faker reproduzem exatamente o lote.
Configurações diferentes geram novos IDs de lote e registros.

Há até 20 exemplos de nomes completos/parciais, acentos/caixa, pistas ausentes e
pistas conflitantes, além de um exemplo sem correspondência. Cada exemplo contém
um `request` pronto para `POST /consultas` e `expected_candidate_ids` em ordem.
Essas expectativas abrangem **somente o lote exportado**, com todos os nós normais,
100% de orçamento e prazo suficiente. Nomes ausentes não são recuperáveis pela
busca por pessoa. Em banco com outros lotes podem aparecer candidatos adicionais.
O arquivo de referência não é enviado a Jev.

Para acrescentar os registros ao banco sintético já migrado e inicializado, configure
`DATABASE_URL` e acrescente `--load-db`:

```sh
python -m ref05.fake_data --records 50000 --seed 1234 --output output/fake_people_50k.json --load-db
```

A carga é transacional, preserva histórico, dados anteriores e configuração dos nós;
repetir o mesmo lote não duplica registros. Conflitos abortam a transação sem
sobrescrever registros. Novos nós são criados quando necessário. O manifesto registra
os lotes adicionais, e novas execuções guardam seus identificadores no snapshot.
O arquivo de saída é reutilizado se for idêntico; conteúdo diferente exige outro
caminho. Exportar sem `--load-db` não modifica o banco.

Com Docker, reconstrua para instalar Faker e execute:

```sh
./scripts/docker.sh up
docker compose exec app python -m ref05.fake_data --records 50000 --output /tmp/fake_people_50k.json --load-db
docker compose cp app:/tmp/fake_people_50k.json output/fake_people_50k.json
```

O script reconhece as variáveis `POSTGRES_*` do contêiner. A expansão altera o total
de nós/registros: execute testes integrados e demonstrações com contagens fixas em
um banco isolado com a carga padrão. Não use a geração como representação estatística
da população brasileira. Nomes aleatórios podem coincidir com nomes reais; todos
os registros deste gerador são sintéticos.

`output/fake_people.json` contém um lote inicial de 10.000 registros, semente 1234,
e 21 exemplos, pronto para inspeção e testes offline.

## Avaliação com 100.000 novos registros

O lote `output/pessoas_teste_100000.json` foi carregado no PostgreSQL local
persistente `.local-pg` (porta 55432), totalizando 101.809 registros e 60 nós.
Não foi carregado no volume Docker, pois o daemon estava indisponível.
Foram realizadas 504 medições HTTP com regras e 54 testes de regressão em banco
isolado. Veja [resultados e reprodução](output/benchmark_100000/benchmark_100000.md)
e [tempos por cenário](output/benchmark_100000/benchmark_casos.md).

## Comparação ampliada da priorização

Foram avaliados 840 alvos reservados retrospectivamente, sete cenários e três atos,
comparando ordem fixa, regras e dez ordens aleatórias por caso em quatro orçamentos.
As 40.320 execuções usaram o núcleo real sobre um snapshot somente leitura do banco,
sem alterar os dados ou ajustar as regras.

Veja [resultados comparativos](output/comparacao_ampliada/relatorio.md),
[conclusões para apresentação](output/comparacao_ampliada/conclusoes.md) e
[protocolo reproduzível](docs/avaliacao_ampliada.md). Os intervalos de confiança são
pareados e estratificados por cenário/ato; a amostra não representa uma população real.

```sh
python -m ref05.route_comparison
```

Configure `DATABASE_URL` para o banco sintético com o lote e o histórico do benchmark
anterior. O comparador exige esse histórico para excluir alvos já vistos. Os tempos
integrados de HTTP continuam sendo os do benchmark anterior; esta avaliação mede
qualidade da recuperação e ranking.


### Local accounts and place permissions

Run migrations before starting: `python -m alembic upgrade head`.
Set `DATABASE_URL`, `ADMIN_USERNAME` and `ADMIN_PASSWORD` (nonempty),
then run `python -m ref05.accounts` to create the administrator idempotently.
Open the application, sign in, and use Administrar usuários to create accounts
with a home state and city/region grants. Region grants include their cities.
Set `COOKIE_SECURE=1` when serving over HTTPS.

API mutations require `X-Requested-With: BuscaFederada`. Sign in with
`POST /auth/login` using username/password JSON and retain the session cookie.
Searches accept `scope_place_id`; omission searches all permitted cities.
`GET /places` supplies catalog IDs replacing R1–R6. `GET /health` is public.
An RS user cannot receive SC grants or search SC nodes. Admins can search all states.

Login is available at `/login.html`; administrators land on `/admin.html`.
The admin page lists accounts with Editar and Excluir actions. Excluir asks for
confirmation, permanently deletes a regular account, and revokes its sessions.
Administrator accounts are protected. Existing search execution history is retained.

A finalidade não aparece mais no formulário: a API a determina automaticamente pelo tipo de ato. Requisições antigas podem continuar enviando `purpose`, desde que corresponda ao ato.


A interface de consulta utiliza exclusivamente dados da pessoa. O contrato atual
é `{"act":"nascimento","person":{"name":"Ana Sintético","year":2000},"budget_fraction":1}`.
O seletor de modo e a entrada por token foram retirados; a API rejeita o campo
`token`. Históricos e ferramentas de experimentação anteriores são preservados.
