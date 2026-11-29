> Para a apresentação atual, siga [REF-05 v2](apresentacao_ref05.md). Os tokens abaixo continuam válidos, mas “encontrado” não implica checklist completo, especialmente no óbito.

# Roteiro de demonstração

Reconstrua e inicie com `./scripts/docker.sh up`. A carga atualiza automaticamente a versão anterior de 30 nós para 60 nós, preservando registros anteriores, histórico e configurações de falha. Não remova o volume.

Na tela, selecione um item em **Exemplo para demonstração** e clique em **Executar busca**. O exemplo preenche ato, token obrigatório e orçamento e limpa região e ano para manter a ordem esperada. O ano é opcional e, se informado, deve estar entre 2000 e 2026.

| Tipo | Token sintético | Nó | Orçamento | Rodada esperada |
|---|---|---|---:|---:|
| nascimento | `DEMO-NASC-001` | N-00 | 25% | 1 |
| casamento | `DEMO-CASA-001` | N-01 | 25% | 1 |
| obito | `DEMO-OBIT-001` | N-02 | 25% | 1 |
| nascimento | `DEMO-NASC-002` | N-18 | 50% | 7 |
| casamento | `DEMO-CASA-002` | N-19 | 50% | 7 |
| obito | `DEMO-OBIT-002` | N-20 | 50% | 7 |
| nascimento | `DEMO-NASC-003` | N-54 | 100% | 19 |
| casamento | `DEMO-CASA-003` | N-55 | 100% | 19 |
| obito | `DEMO-OBIT-003` | N-56 | 100% | 19 |

Todos os exemplos positivos devem retornar **Encontrado**, com os nós habilitados, comportamento normal, atraso padrão e tempo suficiente. Cada rodada tem até três nós; o número de expansões é a rodada menos um.

## Contrastes úteis

- `DEMO-NASC-003` com 50%: inconclusivo por orçamento esgotado (nó N-54 fora dos primeiros 30 contatos). Com 100%: encontrado.
- `ABSENT` com 100%, nascimento: não encontrado no escopo, desde que todos os nós respondam normalmente.
- Token vazio: o formulário exige preenchimento e a API rejeita a entrada com `422`, independentemente do orçamento. O cenário sem chave permanece apenas nos testes e experimentos internos.

Se você já configurou indisponibilidade ou atrasos, eles são preservados na atualização e podem alterar os resultados. Não são redefinidos silenciosamente. Ajuste explicitamente o nó desejado com a ferramenta local `ref05.nodes`, conforme o README.

## Dados disponíveis

- 60 nós: `N-00` a `N-59`, distribuídos por seis regiões.
- 1.809 registros: 603 por tipo de ato.
- 1.800 tokens sequenciais: `SYN-0000` a `SYN-1799`. O número módulo 3 determina o ato: resto 0 = nascimento, 1 = casamento, 2 = óbito. Para esses tokens, use orçamento 100% se não conhecer o nó.
- Nove tokens `DEMO-*`, com posições fixas, listados acima. São exemplos sintéticos públicos, não credenciais.

Os 900 registros e 30 nós anteriores mantêm seus identificadores e localização. Novas execuções registram `synthetic-v3-seed-42`; execuções antigas mantêm a versão e o escopo históricos.

Os exemplos são demonstrações operacionais, não novas evidências de desempenho: o relatório experimental anterior usa fixtures separadas e não foi recalculado por esta ampliação.
