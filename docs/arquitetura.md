> Estado atual REF-05 v2: a API carrega `routes/apresentacao`, com verificações por ato executadas após a recuperação, usando somente as evidências retornadas. Checklist e explicações estão visíveis na interface. As rotas v1 permanecem nos experimentos antigos; métricas antigas não medem as verificações v2. A ordem dos nós não é recalculada entre rodadas. Ver [roteiro atual](apresentacao_ref05.md).

# Arquitetura e estado da implementação

```mermaid
flowchart TD
    UI[Interface HTML / CSS / JavaScript] --> API[FastAPI: consultas e nós]
    API --> S[Serviço de aplicação]
    S --> P[Priorizador por regras v1]
    P --> O[Orquestrador progressivo]
    O --> N[Adaptador dos nós simulados]
    N --> R[(PostgreSQL: registros sintéticos)]
    S --> H[(PostgreSQL: cadastro, execuções e auditoria)]
    G[Gerador com semente] --> R
    G --> H
    E[Avaliador externo + verdade das fixtures] --> O
    E --> T[JSON, CSV e tabela de resultados]
```

Os dois blocos PostgreSQL são tabelas no mesmo banco local. A separação da verdade de referência é lógica: o módulo de avaliação conhece IDs relevantes e calcula métricas depois da execução. O priorizador recebe apenas a consulta e metadados dos nós, sem resultados ou acesso ao banco. Não há isolamento por papéis de banco implementado.

## Mudanças em relação à REF-05

Antes havia funções Python, catálogo JSON, demonstração em memória e dez cenários por ato. Agora há interface e três endpoints HTTP, cadastro e registros persistidos, histórico recuperável, migração inicial, carga idempotente e configuração local de falhas. As rotas antigas permanecem; a política REF-06 permite cobertura completa com versão explícita. A ordenação fixa continua como comparação experimental, e a aplicação usa regras.

A ordem compara compatibilidade de ato, região e período, nessa sequência; desempata pelo ID. Pistas ausentes são neutras. Nenhum nó habilitado é excluído por incompatibilidade de metadados. `enabled` é uma configuração administrativa local; não equivale à autorização de um usuário autenticado.

Cada execução guarda parâmetros sem token, presença de chave, versão dos dados, política efetiva, ordem dos nós, cadastro utilizado, resultado sem tokens, fontes, métricas e eventos. O token existe nos dados sintéticos e na memória da requisição, sem cópia no histórico. Eventos são gravados junto do resultado em transação; uma falha abrupta antes disso perde os eventos intermediários. A recuperação marca métricas como incompletas em vez de inventar valores.

A API aguarda a execução limitada do orquestrador. As consultas aos nós usam I/O assíncrono cancelável; preparação e persistência usam SQLAlchemy fora do event loop. O prazo do orquestrador não cobre preparação e commit. Conexões e comandos SQL têm limites próprios. A limpeza de cancelamento pode acrescentar pequena latência além do prazo nominal.

## Estado

| Funcionalidade | Estado | Evidência / limite |
|---|---|---|
| Núcleo progressivo e políticas | Concluída | Testes de orçamento, prazo, concorrência e parada. |
| API e PostgreSQL | Concluída para PoC | Migrações, integração, carga e recuperação. |
| Interface | Implementada; validação visual pendente | HTML e assets servidos, JavaScript validado; navegador indisponível na sessão. |
| Priorizador por regras | Concluído | Comparação determinística de metadados, teste unitário e experimentos. |
| Priorização por IA | Opcional | Adaptador Jev com fallback; sem modelo probabilístico calibrado. |
| Experimentos | Preliminares | Fixtures controladas; resultados não generalizam para população real. |
| Auditoria | Parcial | Persistência final transacional; sem trilha imutável ou eventos incrementais. |
| Federação | Simulada | Nós no mesmo processo; rede real pendente. |
| Segurança de produção | Pendente | Sem autenticação/autorização por usuário, TLS ou isolamento por papéis. |

## Controles implementados

Validação estrita de ato, finalidade, tipos e limites; campos adicionais rejeitados; SQL parametrizado; tokens ausentes de resultados públicos, auditoria e mensagens de erro; sem logs de corpos; acesso HTTP recomendado somente em loopback e sem access log. Respostas usam `no-store`, `nosniff` e CSP restritiva. Interface usa `textContent` para dados retornados, sem interpolação HTML. Credenciais ficam em ambiente, com `.env` ignorado. PostgreSQL não registra parâmetros da aplicação em logs configurados por este projeto.

Minimização do pedido aos nós: ID, ato, finalidade e token quando presente. Região, ano, orçamento e estado do planejador não são transmitidos. Nas novas consultas da API, o token é obrigatório e o ano é opcional, limitado a 2000–2026. O adaptador consulta o ato e o token informados. O núcleo mantém suporte ao caso sem token para experimentos e resultados históricos; nesse cenário interno, todos os candidatos sintéticos do ato no nó podem retornar. Bytes medidos incluem a resposta interna, enquanto a resposta pública omite tokens.

A correspondência de token e ato não oferece integridade/autenticidade. Respostas falsas podem confirmar um registro incorreto; esse risco é medido, não escondido. Os registros são sempre sintéticos. O banco local e o operador têm acesso aos tokens sintéticos; criptografia em repouso, rotação, retenção e controle de acesso ainda não foram implementados.

## Próximas atividades, em ordem

1. Validar visualmente a interface em desktop e celular; ampliar testes de interrupção durante commit e falhas concorrentes.
2. Melhorar evidência de confirmação e tratamento de candidatos, orientado pelos erros adversariais observados.
3. Ampliar o experimento sobre dados persistidos, com distribuição representativa, splits por alvo e intervalos de confiança.
4. Implementar e comparar o modelo probabilístico sem vazamento de verdade de referência.
5. Adicionar transporte HTTP dos nós e medir latência e falhas de rede.
6. Antes de uso compartilhado, implementar autenticação, autorização por usuário, TLS, gestão de segredos e auditoria incremental protegida.

Referências de implementação: [tratamento de erros FastAPI](https://fastapi.tiangolo.com/tutorial/handling-errors/) e [concorrência de sessões SQLAlchemy](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html). Cada operação abre sua própria sessão; as tarefas concorrentes dos nós usam conexões assíncronas separadas.

## Extensão REF-07

A busca por pessoa acrescenta comparação determinística local e priorização opcional
via Jev; o modo legado permanece. `ref05/jev.py` constrói um pedido permitido
explicitamente e não recebe registros do banco. Nomes permanecem no pedido local
e na comparação dentro do nó simulado; não são copiados para histórico ou provedor.
O transporte local de pessoa é versionado `ref05-{ato}-person-v2`; somente a rota
legada usa o contrato de token descrito acima. O mesmo snapshot de nós é utilizado
para priorização e execução, evitando divergência de elegibilidade.

A migração acrescenta nome, ano do evento e região aos registros sintéticos.
O seed v4 preenche esses campos em atualizações v2/v3 e preserva o histórico.
O modelo não acessa a verdade de referência e não decide confirmação ou parada.
A interface e contrato detalhados estão na seção REF-07 do README.
