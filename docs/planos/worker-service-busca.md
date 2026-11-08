# Briefing — lado de leitura do M3 no `worker-service` (Yuri)

> Histórico: o repositório `worker-service` foi removido e o submódulo/runtime foram retirados na
> tarefa #91. Este plano preserva as decisões anteriores; seus comandos e links ao serviço não
> descrevem um checkout ativo. O provedor dos contratos completos deve ser acordado pelos donos.

| Campo | Valor |
|---|---|
| Para | Yuri (dono do `worker-service`) e o agente que trabalhar no repositório dele |
| Data | 2026-11-07 |
| Origem | Plano `docs/planos/pipeline-cadastro.md` (D1, D30, D31 — acordadas por Yuri e Miqueias); contratos em `contracts/` v1 (acordados) |
| Contraparte | `cadastro-service` (Miqueias), já implementado em `services/cadastro-service/` |

Leia este arquivo primeiro. Ele junta o que está espalhado no repositório e aponta para a fonte de
cada detalhe. Se algo aqui divergir de `contracts/`, vale `contracts/`.

---

## 1. Papel e limites

O `worker-service` é o **lado de leitura** do M3 (D30): índice, Busca exemplos (RAG), Busca similares
e Enriquece. O `cadastro-service` é o lado de escrita e o **único dono** dos dados mestres.

| O `worker-service` faz | O `worker-service` não faz |
|---|---|
| Mantém um índice derivado (pgvector) no schema `busca` | Não grava materiais, pedidos, propostas, decisões nem evidências |
| Responde às 3 rotas da seção 3 | Não lê o schema `cadastro` nem o SQLite do ETL (nem só leitura) |
| Consome o outbox do `cadastro-service` pela API | Não decide identidade: só encontra candidatos |
| Busca valores em fontes externas, com a fonte de cada um | Não confirma valor: o que ele devolve entra como "proposto" |

Regras de `rules/architecture.md` que valem aqui: banco por serviço, contratos versionados,
`traceparent` em toda chamada, timeout em toda chamada de saída, consumidor de eventos idempotente,
`GET /health` sem dependências.

O `AGENTS.md` e o `docs/target-pipeline.md` do `worker-service` já refletem esse escopo
(worker-service#3).

## 2. Como os dois serviços conversam

```
cadastro-service ──POST /v1/busca/exemplos──────────▶ worker-service   (antes do Extrai JSON)
cadastro-service ──POST /v1/enriquecimentos─────────▶ worker-service   (só se faltar atributo obrigatório)
cadastro-service ──POST /v1/busca/similares─────────▶ worker-service   (antes do Decide)
worker-service   ──GET  /v1/eventos?status=pendente─▶ cadastro-service (polling do outbox)
worker-service   ──POST /v1/eventos/{id}/ack────────▶ cadastro-service
```

Todas as chamadas, nos dois sentidos, levam:
- `X-Internal-Token`: mesmo valor de `INTERNAL_SERVICE_TOKEN` no gateway e em todos os serviços. **O
  `worker-service` também deve rejeitar (401) qualquer requisição sem ele.**
- `traceparent`: propague e coloque nos logs.

Quando o `worker-service` chama o `cadastro-service`, envia também `X-User-Role: servico` e
`X-Service-Name: worker-service`. Esse papel só acessa as duas rotas de eventos; qualquer outra
devolve 403.

Timeouts do lado do cadastro: 5 s para busca e exemplos, 30 s para enriquecimento. Ele repete até 2
vezes em 5xx ou erro de rede, nunca em 4xx.

## 3. O que implementar

Schemas completos em `contracts/` (JSON Schema 2020-12). Resumo do que importa para acertar o
comportamento:

### 3.1 `POST /v1/busca/similares` — `contracts/busca-similares.v1.json`

- Entrada: a especificação **já normalizada** (`contracts/especificacao-pedido.v1.json`), o `escopo`
  (`BASE` e/ou `PEDIDOS_ABERTOS`), `status_material` (padrão `["ATIVO"]`), `excluir_chaves`, `limite`.
- Saída: só **chaves**, `score` e `tipos_match`. Não devolva atributos; o cadastro lê os atributos na
  fonte de verdade dele.
- `score` só ordena. Não é probabilidade e não prova identidade.
- `busca_completa: false` sempre que algum modo (exata, palavras-chave, semântica) falhar. Com isso o
  cadastro nunca conclui "item novo".
- `EXATA_REFERENCIA` compara a referência de fabricante **com sufixo**: `6206-2RSH` ≠ `6206-2Z`.
- `PEDIDOS_ABERTOS` vem nos pedidos fora do PDM: o índice precisa conter os pedidos abertos (eventos
  `pedido.aberto` / `pedido.encerrado`). `EXATA_TEXTO` = mesmo texto normalizado; o cadastro usa isso
  para agrupar itens repetidos (4 pedidos de notebook = 1 item).

### 3.2 `POST /v1/busca/exemplos` — `contracts/busca-exemplos.v1.json`

- Materiais ATIVOS da mesma classe (`id_pdm`), parecidos com o texto, com a descrição padrão. Entram no
  prompt do Extrai JSON como exemplo do formato.
- Nunca devolva chaves de `excluir_chaves` (conjunto reservado para a avaliação final).

### 3.3 `POST /v1/enriquecimentos` — `contracts/enriquecimento.v1.json`

O cadastro só chama quando falta atributo obrigatório **e** há fabricante + código ou referência
padronizada. As regras completas estão no `AGENTS.md` raiz, seção "ENRIQUECE: gatilho, fontes e
aceite". Em resumo:
- Ordem das fontes, parando quando preencher: anexo do pedido → PDM → a própria base (outro registro da
  mesma referência) → fontes externas por classe → tabela NCM oficial (só valida, não escolhe).
- Aceite: domínio em `contracts/allowlist-dominios.v1.yaml` (marketplace e fórum, nunca); part number
  **exatamente** na página; valor dentro de `valores_permitidos` (vem na requisição).
- Catálogo só vale quando `registro_real: true` (os 15 últimos registros da base são produtos reais; nos
  demais, fabricante e código são fictícios). Dedução por norma vale sempre.
- Norma não substitui o solicitante: o que a norma não define (ex.: classe 8.8/10.9) fica sem valor.
- Catálogo de variante vizinha não prova nada.
- Cada resultado leva `fonte` (tipo, documento, domínio, variante descrita, localização, data),
  `metodo` e `status` `ACEITO`/`REJEITADO` com motivo. O cadastro confere de novo fonte e domínio
  (regras V-09 e V-17) e grava o valor como "proposto, aguardando validação".

## 4. Outbox: de onde vêm os dados do índice

Contrato: `contracts/eventos-cadastro.v1.json`. Rotas no `services/cadastro-service/openapi.json`.

- `GET /v1/eventos?status=pendente&limite=1..500` devolve eventos pendentes em ordem de `evento_id`; cada
  entrega soma uma tentativa. `POST /v1/eventos/{evento_id}/ack` marca como entregue (repetir não muda
  nada).
- Entrega pelo menos uma vez: seja idempotente por `(chave, versao)` e aplique, para a mesma chave, em
  ordem de `versao`.
- Tipos: `material.criado`, `material.atualizado`, `material.bloqueado`, `pedido.aberto`,
  `pedido.encerrado`. `dados` traz o estado completo depois da mudança (não é diff): classe, status,
  código ativo, descrição padrão, texto normalizado, fabricante, referência e atributos com estado.
- Carga inicial: a importação do ETL gera um `material.criado` por material (23.554 eventos). Material
  `BLOQUEADO` continua no índice (o filtro `status_material` decide se aparece).

## 5. Banco

O `compose.yaml` raiz já cria, na mesma instância PostgreSQL, o schema `busca` com o usuário
`busca_app` (senha `BUSCA_DB_PASSWORD`) e a extensão `vector` instalada nesse schema
(`infra/postgres/init/01-schemas.sh`). `busca_app` não tem permissão no schema `cadastro`, e vice-versa.
URL de exemplo: `postgresql://busca_app:<senha>@postgres:5432/dogmode` com `search_path=busca`.

## 6. Como testar contra o `cadastro-service`

1. `.env` na raiz com as variáveis de `.env.example`. Para só ler o outbox, qualquer valor em
   `ANTHROPIC_API_KEY` serve (o serviço exige a variável para subir; as etapas de LLM falham sem chave
   válida e o pedido vai para a fila de falha técnica, sem quebrar nada).
2. `docker compose up --build postgres cadastro`.
3. Carga inicial (uma vez) e reinício para recarregar o PDM:
   `docker compose run --rm -v "$(pwd)/etl/data/processed:/seed:ro" cadastro /app/.venv/bin/cadastro-importar --sqlite /seed/materiais.sqlite`
   e `docker compose restart cadastro`.
4. O `compose.yaml` raiz já tem o serviço `worker` (build de `services/worker-service`, porta 8000 só
   na rede interna). Dentro da rede, o outbox fica em `http://cadastro:8000/v1/eventos`, com os headers
   da seção 2. Para o seu container falar com o banco, passe `RAG_DATABASE_URL` com o usuário
   `busca_app` e o schema `busca` (seção 5).
5. Quando as 3 rotas existirem, defina `BUSCA_SERVICE_URL=http://worker:8000` no `.env` da raiz; o
   container `cadastro` passa a chamar você. Vazio, ele usa o stub local.

## 7. Referências no código do cadastro (comportamento esperado)

| Arquivo | O que mostra |
|---|---|
| `services/cadastro-service/src/cadastro/portas/http.py` | Exatamente o que o cadastro envia e como reage a erro, timeout e resposta inválida |
| `services/cadastro-service/src/cadastro/portas/stub.py` | Implementação local de referência (só exata + palavras-chave, sem semântica e sem enriquecimento) |
| `services/cadastro-service/src/cadastro/portas/modelos.py` | Os modelos Pydantic dos contratos 4b e 4c |
| `services/cadastro-service/src/cadastro/etapas/decide.py` | Como os candidatos são julgados (por que a busca não precisa decidir identidade) |
| `services/cadastro-service/src/cadastro/store/eventos.py` | Como o `dados` dos eventos é montado |

## 8. Regras de domínio que afetam a busca

Do `AGENTS.md` raiz:
- Parecido, igual e substituível são julgamentos diferentes; similaridade só encontra candidatos.
- Sufixo identifica variante. `2POL = 2" = DN 50` só por regra explícita do PDM. NPT ≠ ISO 7/1.
  A182 F316 (forjado) ≠ A351 CF8M (fundido). Não junte esses casos por semelhança de texto.
- Preserve o valor original; normalize só para buscar e comparar. Hífens, barras e sufixos em
  referência são significativos.
- Equivalência entre marcas é vínculo, nunca junção de códigos.

## 9. O que já está acordado e o que falta

Acordado (D30, D31): o escopo da seção 1, os contratos `contracts/` v1 e os pontos da seção 4 do
plano. O `compose.yaml` raiz já inclui o serviço `worker`.

Falta, no `worker-service`:
1. Implementar as 3 rotas e o consumidor do outbox; regenerar o `openapi.json`.
2. Ligar o container ao banco compartilhado (`busca_app`, schema `busca`) e exigir `X-Internal-Token`.
3. Confirmar os domínios pendentes da allowlist (SKF, NTN, Cummins/Fleetguard, Baldwin, Caterpillar,
   Parker, consulta de CA, Siscomex) — mudança em `contracts/` precisa de Miqueias e Yuri.
4. Quando as rotas existirem, `BUSCA_SERVICE_URL=http://worker:8000` no `.env` da raiz.
