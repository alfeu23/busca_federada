# Problemas encontrados e verificação

## Evidências desta entrega

- 29 testes Python passaram, incluindo os 21 testes originais e oito novos testes de integração/priorização. A integração foi executada contra PostgreSQL 14.23 real, com migração Alembic, usando Python 3.14.5.
- Carga repetida preservou 30 nós e 900 registros. Troca de semente em banco já carregado é rejeitada.
- API consultou nascimento, casamento e óbito; consulta ausente com orçamento parcial foi inconclusiva e com escopo completo sem falhas foi negativa.
- Timeouts, nó indisponível, entradas inválidas, finalidade incompatível e erros internos sanitizados foram verificados. Logs capturados e respostas não continham o token de teste.
- Reinicializar a aplicação preservou o envelope completo da execução; uma consulta abandonada foi recuperada como inconclusiva, com métricas incompletas, sem duplicar eventos em nova inicialização.
- HTTP real em Uvicorn: GET da página, JavaScript e cadastro, além dos três estados via POST. Evidência sanitizada em `output/smoke_http.json`.
- API e PostgreSQL foram parados/reiniciados preservando o diretório de dados. `python scripts/smoke_http.py --verify` confirmou os três envelopes completos idênticos aos anteriores ao reinício.
- 1.152 execuções progressivas e 576 referências, com zero divergências entre estado/motivo esperado e observado. Há 16 famílias de cenários, não 1.152 casos independentes.
- `docker compose --env-file .env.example config --quiet`, compilação Python e `node --check ref05/static/app.js` passaram.

## Problemas efetivamente encontrados

| Problema | Solução aplicada | Verificação |
|---|---|---|
| Dependências Python ausentes | Ambiente virtual e dependências fixadas; arquivo de lock com o ambiente executado. | Importação, migração, API e testes. |
| Docker instalado, mas daemon indisponível | Teste com cluster PostgreSQL local isolado; Compose mantido como reprodução padrão. | Migração e integração em PostgreSQL real; configuração Compose validada, contêiner não executado nesta sessão. |
| Sandbox bloqueou rede de instalação e conexão/memória compartilhada do PostgreSQL | Solicitações explícitas de permissão para instalação e testes locais. | Instalação concluída, cluster e API iniciados. |
| Horário serializado com UTC na criação e fuso local após leitura do PostgreSQL | Normalização de datas públicas para UTC. | Comparação exata dos envelopes após reiniciar passou. |
| Acesso SQL em thread não permitia cancelar a consulta junto do timeout do nó | Consulta de registros com conexão psycopg assíncrona própria por contato. | Testes de integração e timeout passaram após a alteração. |
| Controle do navegador indisponível nas ferramentas desta sessão | Verificação HTTP dos arquivos servidos e sintaxe JavaScript; limitação explicitamente registrada. | Revisão visual e interação real no navegador continuam pendentes. |
| Starlette emite aviso de depreciação do adaptador de testes httpx | Versões executadas fixadas; aviso registrado, sem ocultação. | Todos os testes passaram; migrar o adaptador em atualização futura. |

## Limites das evidências

O experimento em fixtures é independente do banco e mede o comportamento da política. Não mede desempenho da carga de 900 registros nem de uma federação HTTP. Não houve validação visual em navegador. O Compose foi validado sintaticamente, mas a imagem PostgreSQL 17 não foi iniciada nesta sessão; a integração usou PostgreSQL 14.23.

O teste adversarial confirma que um nó pode apresentar um token coincidente com registro falso. Confirmações incorretas nessa família são um resultado experimental esperado, não uma garantia de segurança atendida. Autenticação, autorização por usuário e autenticidade dos nós continuam pendentes.

Os eventos são gravados ao terminar a execução. Se a aplicação cair antes do commit final, a recuperação informa interrupção sem inventar nós ou métricas; não há trilha incremental recuperável. Reinício com resultados já concluídos não altera esses resultados. A aplicação deve permanecer com uma única instância.

## Ampliação para demonstração

A carga v3 acrescenta 30 nós e 909 registros, totalizando 60 nós e 1.809 registros. Nove tokens demonstram localização imediata, expansão e localização tardia. O teste de atualização usa um schema temporário com dados v2, comprova a preservação dos 900 registros originais, do histórico e das configurações de falha, e verifica idempotência.

A ampliação revelou que um teste comparava eventos sem ordenar a consulta SQL; bancos não garantem ordem implícita. O teste agora ordena por `sequence`, refletindo a ordem persistida da auditoria. IDs dos registros de demonstração são independentes dos tokens, e as respostas e eventos são verificados para não reproduzir os tokens.

Resultado desta verificação: **31 testes passaram** contra PostgreSQL real. Os nove tokens foram consultados pela API e confirmados nas rodadas esperadas; a localização tardia também foi verificada com orçamento insuficiente. Sintaxe JavaScript e configuração Compose passaram. A interação visual com o seletor ainda depende de revisão em navegador.

## Ajuste de token e ano — 27/10/2026

O contrato público passou a exigir token não vazio e a aceitar ano opcional entre 2000 e 2026. O formulário aplica os mesmos limites e apresenta ajuda contextual. Novas consultas sem token são rejeitadas com `422`, antes de iniciar a busca; o caso sem token continua no núcleo experimental e permanece legível no histórico. Não há alteração dos registros nem migração do banco para essa mudança.

Foram acrescentados três testes HTTP de entrada sem dependência de banco: token obrigatório, ano opcional e anos inválidos. A suíte completa passou com **34 testes**, incluindo PostgreSQL real e os nove tokens de demonstração. A sintaxe JavaScript e a configuração Compose também foram verificadas. A revisão visual em navegador permanece pendente.

## Adequação à apresentação REF-05 v2 — 17/11/2026

- Catálogo v2 separado, com validação estrita das regras de verificação; v1 preservado.
- Checklist específico por ato, com estados pendente, divergente e não executada;
  localização por token não força conclusão das verificações obrigatórias.
- Snapshot persiste verificações declaradas e motivos de compatibilidade dos nós.
- Interface exibe checklist, pendências, fontes, motivos de expansão, contatos
  evitados e volume lógico. Históricos sem os novos campos continuam renderizáveis.
- `python -m ref05.presentation` gerou seis cenários determinísticos em
  `output/apresentacao_ref05.json`, sem banco ou provedor pago.
- **52 testes passaram, sem skips**, em Python 3.13 com dependências de
  `requirements.txt`, contra PostgreSQL 14 temporário, UTF-8, migrado e isolado.
  Após acrescentar asserções de persistência v2, os 11 testes do módulo de integração
  foram repetidos e passaram. Dados e credenciais do projeto não foram alterados.
- `node --check ref05/static/app.js` passou. `node scripts/check_presentation_ui.cjs`
  verificou seis cenários e recuperação de históricos sem checklist usando DOM mínimo.
  Isso é verificação estrutural, não inspeção visual ou teste completo de navegador.
- Docker instalado, mas daemon parado; imagem/Compose não foram executados nesta etapa.
- O ambiente `.venv` existente aponta para Python 3.14 ausente no host; a validação
  usou um ambiente temporário Python 3.13. A execução padrão por Docker não depende dele.
- Aviso de depreciação do adaptador Starlette/httpx permanece sem afetar os testes.

A ordem dos nós permanece fixa entre rodadas. As verificações por ato são regras
acadêmicas sobre as evidências existentes; não implementam validações jurídicas.
O relatório de experimentos anterior mede o núcleo v1 e foi preservado como tal.

## Comparação ampliada de rotas — 17/11/2026

- Snapshot consistente com transação PostgreSQL `REPEATABLE READ` e `READ ONLY`.
- 840 alvos distintos, com 866 IDs já vistos excluídos; 40 por ato/cenário, sete cenários.
- 40.320 execuções do núcleo real: fixa, regras e dez ordens aleatórias, quatro orçamentos.
- Nenhuma violação de orçamento, confirmação indevida no modo pessoa ou cobertura
  completa esperada. Nenhum timeout global no ensaio em memória.
- ICs exploratórios por bootstrap pareado estratificado; sementes não são tratadas
  como novos alvos independentes.
- **60 testes passaram, sem skips**, incluindo seis testes novos do avaliador,
  em PostgreSQL de regressão separado. Log em `output/comparacao_ampliada/regressao.log`.
- Código executado arquivado com hash; nome e tokens não são exportados nos resultados.
- Conclusões negativas preservadas: região errada prejudica regras; typo não recupera
  alvos; top1 é inferior à recuperação. Regras de produção não foram modificadas.

## Clareza do resultado com candidatos — 17/11/2026

A interface passou a destacar “Candidatos encontrados” quando a execução inconclusiva
possui candidatos. O estado original continua em uma linha separada e na auditoria;
o motivo de parada e as pendências permanecem visíveis. O contrato e a confirmação
no backend não foram alterados. Sem candidatos, o título continua inconclusivo.

A sintaxe JavaScript passou e o teste estrutural verificou seis cenários, históricos
sem checklist e candidatos sob orçamento, prazo e falhas. Esses casos mantêm a
identidade não confirmada e não apresentam execução limitada como concluída.
