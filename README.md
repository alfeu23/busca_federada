# Busca Federada Inteligente por Tipo de Ato — REF-05

Trabalho acadêmico de busca federada de registros sintéticos de nascimento, casamento e óbito. A versão apresentada na entrega final utiliza **108 mil registros**. A aplicação reúne interface de consulta, API em FastAPI, persistência em PostgreSQL, priorização de fontes, busca progressiva e histórico das execuções.

O objetivo é localizar candidatos consultando fontes em rodadas, com orçamento limitado e explicação das decisões. A federação é simulada localmente; os dados são exclusivamente sintéticos.

## Funcionalidades da entrega

- Consulta por nome completo ou parcial, tipo de ato e pistas opcionais de ano e localidade.
- Rotas declarativas específicas para nascimento, casamento e óbito.
- Priorização dos nós por regras, com integração opcional ao Jev.
- Expansão progressiva da busca, com limites de orçamento, concorrência e tempo.
- Exibição de candidatos, fontes consultadas, verificações, pendências e motivos de prioridade.
- Contas locais, sessões autenticadas e permissões por estado, região e cidade.
- Recuperação de resultados persistidos pelo identificador da execução.

A interface atual utiliza somente dados da pessoa. O campo de busca por identificador sintético (`token`) foi retirado da interface e é rejeitado pela API. Referências a esse modo nos relatórios e nas ferramentas de experimentação correspondem a etapas anteriores do projeto.

## Base de dados da apresentação

A referência para esta entrega é a versão demonstrada com **108 mil registros sintéticos**. A carga inicial do projeto cria 1.809 registros, distribuídos entre 60 nós e seis cidades; os lotes adicionais ampliam essa base. Portanto, iniciar um banco vazio não reproduz automaticamente o volume utilizado na apresentação.

Os relatórios experimentais preservam as contagens das respectivas execuções. Há avaliações anteriores com 101.809 registros e uma avaliação posterior com 1.101.809 registros. Esses volumes não devem ser confundidos com os 108 mil registros da versão apresentada, nem seus resultados atribuídos diretamente a ela.

## Execução com Docker

Com o Docker ativo e o Compose disponível, execute na raiz do projeto. Na primeira execução, copie o arquivo de configuração:

```sh
cp .env.example .env
```

Edite `.env` e defina uma senha em `POSTGRES_PASSWORD`. Se o arquivo já existir, mantenha-o e preserve a senha usada pelo banco. Em seguida, inicie os serviços:

```sh
docker compose up --build -d --wait --wait-timeout 180
```

O Compose constrói a aplicação e inicia o PostgreSQL. Na inicialização, a aplicação aplica as migrações e carrega a base sintética inicial. A conexão interna com o banco utiliza `POSTGRES_PASSWORD`; `DATABASE_URL` do `.env` é necessária apenas para execução com Python local.

Para criar a conta administrativa, execute o comando abaixo, substituindo a senha de exemplo. As credenciais são informadas apenas para essa execução:

```sh
docker compose exec -e ADMIN_USERNAME=administrador -e ADMIN_PASSWORD='substitua-por-uma-senha-local' app python -c '
import os
import runpy
from sqlalchemy import URL
os.environ["DATABASE_URL"] = URL.create(
    "postgresql+psycopg",
    username=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"],
    host="db",
    database=os.environ["POSTGRES_DB"],
).render_as_string(hide_password=False)
runpy.run_module("ref05.accounts", run_name="__main__")
'
```

Abra <http://127.0.0.1:8000/login.html> e entre com a conta criada. O comando de criação é idempotente: uma conta existente não tem a senha alterada.

```sh
docker compose logs -f --tail=100  # Acompanhar os registros de execução
docker compose ps                  # Verificar os serviços
docker compose restart app         # Reiniciar a aplicação preservando os dados
docker compose down                # Parar preservando o volume do banco
docker compose up --build -d --wait --wait-timeout 180  # Reconstruir após alterações
```

A interface e o banco são publicados em `127.0.0.1`, nas portas 8000 e 5432. Mantenha a senha do `.env` ao reutilizar o volume `pgdata`. O comando `docker compose down -v` remove esse volume e seus dados.

## Execução com Python local

Requisitos: Python 3.11 ou superior e PostgreSQL disponível. Para iniciar apenas o banco pelo Compose, mantenha também o Docker ativo.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edite `.env` e configure `POSTGRES_PASSWORD` e `DATABASE_URL` com a mesma senha. Caracteres especiais na senha precisam ser codificados na URL. Para reproduzir as versões das dependências registradas no projeto, substitua a instalação por `pip install -r requirements.lock`.

```sh
set -a
source .env
set +a
docker compose up -d --wait db
alembic upgrade head
python -m ref05.seed --seed 42
export ADMIN_USERNAME=administrador
export ADMIN_PASSWORD='substitua-por-uma-senha-local'
python -m ref05.accounts
uvicorn ref05.api:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Abra <http://127.0.0.1:8000/login.html>. A aplicação deve operar com uma única instância e um único processo de atendimento. Reinícios preservam resultados, métricas e histórico; consultas abandonadas em andamento são marcadas como inconclusivas, sem retomada automática.

A carga com a mesma semente não duplica registros. Bancos existentes são atualizados preservando o histórico e as configurações dos nós. Uma semente diferente exige banco vazio.

## Contas e permissões

A conta administrativa acessa `/admin.html`, onde pode criar, editar e excluir contas comuns. Cada conta possui um estado de origem e permissões de região ou cidade; a permissão de uma região inclui suas cidades. Usuários comuns ficam restritos ao estado e às localidades autorizadas. Administradores podem consultar todos os estados.

A exclusão de uma conta comum exige confirmação na interface, revoga suas sessões e preserva o histórico das consultas. Contas administrativas são protegidas contra exclusão. Em uma instalação com HTTPS, configure `COOKIE_SECURE=1` no ambiente da aplicação.

## Consulta pela interface

1. Entre com uma conta autorizada e abra a interface de consulta.
2. Escolha nascimento, casamento ou óbito.
3. Informe o nome completo ou parcial. Se disponíveis, acrescente ano e localidade.
4. Defina o orçamento e execute a busca.
5. Examine candidatos, fontes, verificações e pendências. Guarde o identificador para recuperar a execução posteriormente.

O nome deve conter entre 2 e 128 caracteres. O ano é opcional e aceita inteiros entre 2000 e 2026. A comparação de nomes ignora diferenças entre maiúsculas, minúsculas e acentos; todos os fragmentos informados devem aparecer no nome do registro. Não há correção automática de erros de digitação.

Ano e localidade auxiliam a priorização e a comparação das evidências. O escopo autorizado limita as fontes que podem ser consultadas. Um candidato recuperado não confirma identidade: buscas por pessoa permanecem **inconclusivas**, mesmo quando encontram candidatos. Ausência de candidatos também não comprova ausência da pessoa.

As rotas verificam tipo de ato e identificação sintética. Nascimento compara ano e região quando informados; casamento verifica ambiguidade; óbito exige evidência temporal e registra pendência quando ela não está disponível. São regras de demonstração acadêmica, sem equivalência com exigências legais de registro civil.

## Contrato da API

As operações autenticadas utilizam a sessão obtida em `POST /auth/login`, com os campos `username` e `password`. Operações que alteram estado exigem o cabeçalho `X-Requested-With: BuscaFederada`.

| Operação | Descrição |
|---|---|
| `POST /consultas` | Executa e persiste uma consulta; retorna `201`, identificador e cabeçalho `Location`. |
| `GET /consultas/{uuid}` | Recupera uma execução acessível ao usuário; retorna `404` se indisponível. |
| `GET /nos` | Lista os nós permitidos, sem expor registros ou identificadores sintéticos. |
| `GET /places` | Fornece os identificadores das localidades disponíveis. |
| `GET /auth/me` | Retorna os dados da conta autenticada. |
| `POST /auth/logout` | Encerra a sessão. |
| `GET /health` | Verifica publicamente a disponibilidade da aplicação. |
| `GET /openapi.json` | Disponibiliza a especificação da API. |

Exemplo de corpo de consulta:

```json
{
  "act": "nascimento",
  "person": {
    "name": "Ana Sintético",
    "year": 2000
  },
  "budget_fraction": 0.5
}
```

`person.name` é obrigatório; `person.year` e `person.region` são opcionais. Use os identificadores de `GET /places` para localidades. O campo opcional `scope_place_id` restringe a consulta a uma localidade autorizada; sua ausência utiliza todas as cidades permitidas. A finalidade é determinada automaticamente pelo ato. O campo legado `purpose` continua aceito quando corresponde ao ato.

O orçamento aceita valores maiores que zero e até 1, com padrão 0,5. As rotas atuais usam lote de três nós, concorrência quatro, prazo de 5.000 ms e limite de 800 ms por nó. Tentativas com erros ou tempo esgotado também consomem orçamento. A rodada corrente termina antes da parada, sem abertura de novas rodadas após sua confirmação.

Entradas inválidas retornam `422`; falhas de acesso ou persistência no banco retornam `503`. Falhas de fontes são registradas como evidência da busca e podem produzir resultado inconclusivo com resposta `201`.

## Priorização e integração opcional com Jev

A ordenação por regras é o padrão e ocorre antes das rodadas. Para habilitar Jev, configure no ambiente da aplicação:

```sh
SEARCH_PRIORITIZER=jev
TYPESAFE_API_KEY=sua-chave
JEV_MODEL=jev-latest
```

A chave permanece no servidor. O adaptador envia ao provedor somente ato, pistas de ano e região e cobertura dos nós; não envia nomes, identificadores sintéticos, registros ou identificadores de consulta. Jev ordena fontes, sem confirmar identidade ou excluir nós do escopo.

Credenciais ausentes, falta de pistas, respostas inválidas ou falhas acionam a ordenação por regras, com motivo registrado. O limite da chamada é 800 ms, sem repetição. Para reproduzir experimentos, utilize um modelo versionado e registre a versão efetivamente retornada.

Não há atualização probabilística por rodada nem calibração de probabilidades. Ganhos de recuperação ou velocidade dependem do cenário e não são garantidos.

## Geração de dados sintéticos

O gerador utiliza Faker com configuração brasileira para criar nomes localmente, sem chamadas externas. Os registros incluem identificador sintético, nó, ato, nome, ano e região; não incluem CPF, telefone ou endereço.

```sh
python -m ref05.fake_data --records 50000 --nodes 60 --seed 1234 --output output/fake_people_50k.json
```

Para acrescentar o lote ao banco configurado em `DATABASE_URL`, adicione `--load-db`:

```sh
python -m ref05.fake_data --records 50000 --nodes 60 --seed 1234 --output output/fake_people_50k.json --load-db
```

`--records` indica o tamanho do lote adicional, não o total final do banco. A carga é transacional, preserva dados anteriores e não duplica o mesmo lote. A mesma configuração e versão do Faker reproduzem o lote. Configurações diferentes exigem outro caminho de saída quando o arquivo existente tiver conteúdo diferente.

Os atos são distribuídos em proporções aproximadamente iguais e os nós recebem quantidades desiguais. O gerador inclui homônimos, campos ausentes e exemplos de consulta. Essa distribuição serve aos testes e não representa estatisticamente a população brasileira.

## Verificação e experimentos

Execute os testes na raiz do projeto, com as dependências instaladas:

```sh
python -m unittest discover -s tests -v
```

Os testes de integração são ignorados quando `TEST_DATABASE_URL` não está definida. Para executá-los, utilize um banco de teste isolado, vazio e com as migrações aplicadas:

```sh
DATABASE_URL="$TEST_DATABASE_URL" alembic upgrade head
python -m unittest discover -s tests -v
```

Os testes integrados alteram temporariamente nós e criam histórico. As verificações com contagens fixas devem usar a carga inicial, sem os lotes da apresentação.

Demonstração determinística do núcleo, sem PostgreSQL ou provedor externo:

```sh
python -m ref05.presentation
```

O comando gera `output/apresentacao_ref05.json` com seis cenários de recuperação, falha, expansão, orçamento e divergência de pistas. Alguns cenários preservam o modo antigo por identificador sintético para verificar o núcleo; eles não representam o contrato atual da interface.

Outros experimentos disponíveis:

```sh
python -m ref05.experiments --output output
python -m ref05.person_experiments
```

O primeiro avalia cenários simulados; o segundo compara estratégias de busca por pessoa e ignora Jev quando não há solicitação explícita de chamadas ao provedor. A opção `--live-jev` realiza chamadas potencialmente pagas.

## Relatórios e evidências

| Documento | Conteúdo |
|---|---|
| [Resultados preliminares](output/resultados_preliminares.md) | Avaliação histórica dos cenários simulados. |
| [Avaliação com 101.809 registros](output/benchmark_100000/benchmark_100000.md) | Medições HTTP da base anterior. |
| [Comparação ampliada](output/comparacao_ampliada/relatorio.md) | Comparação de estratégias sobre uma cópia de leitura da base anterior. |
| [Avaliação posterior com 1.101.809 registros](output/avaliacao_1000000/README.md) | Experimento separado da versão apresentada. |

Os relatórios documentam as versões em que foram produzidos; instruções antigas de interface e autenticação podem diferir da entrega atual. As medições do núcleo em memória não representam o desempenho de uma federação distribuída ou do PostgreSQL. Os volumes em bytes medem conteúdo lógico em JSON, sem os cabeçalhos de transporte.

## Limitações e continuidade

O sistema é um protótipo acadêmico local e não emite certidões nem valida identidade civil. A autenticação e as permissões locais estão implementadas; fontes remotas distribuídas, calibração probabilística e validação com cenários operacionais reais permanecem como possibilidades de continuidade.

O histórico persiste resultados e decisões, sem armazenar o nome ou o identificador sintético informado na consulta. Pistas parciais não são automaticamente anônimas. O projeto demonstra minimização de consultas e dados, sem certificar conformidade com a LGPD. Uma utilização real exige avaliação própria de finalidade, base legal, retenção, autorizações e relação com eventuais provedores externos.


## Priorização híbrida

O padrão é `SEARCH_PRIORITIZER=hybrid`. Regras ordenam por ato, região e ano;
o Jev desempata somente o grupo que atravessa o orçamento de nós. O identificador
resolve pontuações iguais. Não há chamada com orçamento integral, sem empate
na fronteira ou sem pistas. Há no máximo uma chamada, com limite de 800 ms;
falhas preservam a ordem por regras. `rules` e `jev` continuam disponíveis.
A auditoria distingue estratégia solicitada, provedor efetivo, pontuações,
chamadas dispensadas e fallback. Pontuações não são probabilidades de localização.

`python -m ref05.person_experiments --live-jev --output output/hybrid_experiments.json`
compara as quatro estratégias com chamadas reais potencialmente pagas. Sem
essa opção, as estratégias externas são ignoradas. A busca é simulada em memória;
resultados anteriores não representam o híbrido, e ganhos não são garantidos.
