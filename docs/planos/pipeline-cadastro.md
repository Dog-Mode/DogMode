# Plano — Pipeline de CADASTRO (lado de escrita e orquestração)

| Campo | Valor |
|---|---|
| Status | **APROVADO** (2026-11-06) |
| Data | 2026-11-06 (revisão 4: decisões D1–D19; identidade confirmada por Bolívia e Iran) |
| Autor | Miqueias (M3 — escrita e orquestração) |
| Revisão | Miqueias (plano inteiro) · Yuri (seção **4. Contratos (revisão do Yuri)**) |

Este plano se sustenta sozinho. **Registro histórico da D30: `busca-service` designava o antigo
`worker-service`, cujo repositório e runtime foram retirados na tarefa #91.** O provedor atual dos
contratos completos de leitura/enriquecimento requer acordo dos donos. Referências do repositório:
briefing e regras de domínio em `AGENTS.md`;
especificação do pipeline em `.claude/specs/cadastro_pipeline.md` (REQ-1 a REQ-33); diagrama em
`docs/diagramas/cadastro_pipeline.png`; regras entre serviços em `.claude/rules/architecture.md`; carga
inicial em `etl/AGENTS.md`. Aprovado em 2026-11-06; a implementação segue a ordem da seção 10, um PR
por passo.

---

## 0. Escopo

**(Miqueias), no `cadastro-service`:** Classifica, Schema PDM, Extrai JSON, Normaliza, Decide,
Validação, a pergunta ao solicitante, o orquestrador (acionado por API vinda do Gateway) e o trigger do
saneamento. A versão canônica da normalização passa a morar aqui.

**Yuri, no `busca-service`:** índice (pgvector), Busca exemplos (RAG), Busca similares (exata +
palavras-chave + semântica) e Enriquece. Comunicação só pelos contratos HTTP da seção 4; no
`cadastro-service` existe um cliente com interface + stub até o serviço dele existir.

**De outros:** Bolívia — API Gateway e comunicação entre serviços. Iran — Auth (perfis `solicitante` e
`cadastrista`) e CI/CD.

Princípios que valem para todo o serviço:
- **Nenhum dado mestre é apagado fisicamente.** O que seria "delete" vira mudança de status. Não existe
  rota `DELETE`.
- **Guardrails = Validação determinística em código**, nunca no LLM.
- O LLM sugere; regras e pessoas decidem o que é gravado.

---

## 1. Decisões tomadas (revisões 2 a 4)

| # | Decisão |
|---|---|
| D1 | Repositório novo `Dog-Mode/cadastro-service` (autorizado). O lado do Yuri é **outro serviço**, `busca-service`, com dono, deploy e reindexação próprios. Os dois usam a mesma instância PostgreSQL com **schemas separados**; sugerir ao Yuri pgvector para o índice vetorial |
| D2 | Stack: Python 3.11 · uv · FastAPI · PostgreSQL com a extensão pgvector no `compose.yaml` |
| D3 | Testes com `pytest` (+ `pytest-asyncio` para código async, `httpx` para a API). Prioridade: Validação e Decide |
| D4 | LLM: Anthropic, modelo `claude-sonnet-5-5`, configurável **por etapa** (Classifica, Extrai JSON, redação da pergunta) num cliente próprio. Extrai JSON com saída estruturada (tool use / JSON schema) e `VALORES_PERMITIDOS` como `enum`. Sem `ANTHROPIC_API_KEY` o serviço **falha na inicialização** com mensagem clara. Testes usam um cliente de LLM falso. Parar e avisar o Miqueias antes do primeiro passo que precisa do LLM real |
| D5 | Nenhum dado mestre é apagado. `/materiais`: `POST` cria, `PUT` aplica proposta, junção = `BLOQUEADO` + código ativo. `/pedidos`: `POST` cria; resposta ao "falta informação" = `POST /pedidos/{id}/respostas`; cancelamento = status `CANCELADO`. `/propostas`: criadas pelo pipeline; decisão via `POST /propostas/{id}/aprovar` e `/rejeitar`. Equivalências: `POST` registra; desativar = status |
| D6 | **CONFIRMADA por Bolívia e Iran em 2026-11-06.** Identidade: o gateway valida o usuário e repassa `X-User-Id` e `X-User-Role` (`solicitante` \| `cadastrista`); o serviço só aceita esses headers vindos do gateway. Implementado como dependência FastAPI trocável, com mock nos testes |
| D7 | Atualização do índice sem broker: tabela **outbox** no nosso banco; o `busca-service` consome por polling. Formato do evento na seção 4 |
| D8 | Tabela `ncm_oficial` (código, descrição, vigência) + script de carga do arquivo público do Portal Único Siscomex. Até a carga, V-08 devolve **"não verificado"** (registrado no log da validação) em vez de reprovar |
| D9 | `normalize.py` canônico passa a morar no `cadastro-service`. O ETL vira cliente do serviço (importa o módulo ou chama a API). O `busca-service` recebe o JSON já normalizado |
| D10 | Ficam comigo: Classifica, Schema PDM, Extrai JSON, Normaliza, Decide, Validação, pergunta ao solicitante (template a partir dos atributos nulos; LLM só para redigir, opcional), orquestrador e trigger do saneamento |
| D11 | Contador FORA_DO_PDM: **N = 3**, configurável, contando **itens distintos** (depois da deduplicação), não pedidos. Allowlist aplicada no Enriquece (Yuri) e conferida de novo na Validação; arquivo de configuração versionado; cada domínio confirmado antes de entrar |
| D12 | `QUANDO_SE_APLICA` automatizado por inteiro: 210 "sempre" → obrigatórios; 4 "quando informado pelo fabricante" → opcionais, nunca bloqueiam; 15 condicionais → tabela de regras escrita à mão, um teste por linha; valor desconhecido → não bloqueia e gera aviso |
| D13 | `POST /pedidos` assíncrono: `202` + consulta em `GET /pedidos/{id}`. Sem broker: a própria tabela de pedidos é a fila (status + worker), no mesmo padrão do outbox |
| D14 | **CONFIRMADA por Bolívia e Iran em 2026-11-06.** Identidade em duas camadas: (1) a porta do `cadastro-service` não é publicada fora da rede do Compose — só o gateway é exposto; (2) token interno compartilhado `INTERNAL_SERVICE_TOKEN`, enviado em `X-Internal-Token`; sem ele a requisição é rejeitada **antes** de ler `X-User-Id`/`X-User-Role`. Papéis: `solicitante`, `cadastrista` e `servico` (com `X-Service-Name: busca-service`), que só lê e confirma eventos do outbox. Dependência do Bolívia: o gateway **remove ou sobrescreve** `X-User-Id`/`X-User-Role` vindos do cliente. O `busca-service` lê o outbox **pela API** (`GET /v1/eventos?status=pendente`, `POST /v1/eventos/{id}/ack`), nunca pelo banco. Tudo configurável e trocável |
| D15 | Arquivo do Siscomex versionado em `services/cadastro-service/dados/ncm/`, com a data de download no nome, e `README.md` na pasta com a fonte (Portal Único Siscomex, módulo Classif), a data e como rodar a carga |
| D16 | `contracts/` no raiz guarda a allowlist (`allowlist-dominios.v1.yaml`) e todos os contratos com o `busca-service` (pedido estruturado, busca, Enriquece, evento do outbox), versionados `.v1`. Qualquer mudança em `contracts/` exige revisão do Miqueias e do Yuri |
| D17 | O PR do passo 2 atualiza também `AGENTS.md`, a spec e `etl/AGENTS.md`, em commits separados (código e documentação), e a descrição do PR lista C1, C2, C3 e C8 com uma linha cada sobre o que mudou |
| D18 | A heurística de classe de `etl/pdm.py` vira a **primeira camada do Classifica** no `cadastro-service`: (a) pré-classificação determinística (substantivo no início, qualificador, `GRUPO_MERCADORIA`); (b) LLM só quando a heurística não decide ou é ambígua. Uma lógica só para cadastro e saneamento, e menos custo e tempo nos 23.554 registros. Cada item registra a camada que classificou (`heuristica` \| `llm`). O `etl/pdm.py` passa a chamar o serviço ou é removido depois da migração, e `etl/AGENTS.md` reflete isso |
| D19 | **CONFIRMADA por Bolívia e Iran em 2026-11-06.** (1) Só o gateway publica porta; **todos** os serviços internos (inclusive o `busca-service`) exigem `X-Internal-Token`, com o mesmo valor de `INTERNAL_SERVICE_TOKEN` no gateway e nos serviços. (2) O gateway valida o usuário, repassa `X-User-Id` e `X-User-Role` (`solicitante` \| `cadastrista`) e **remove ou sobrescreve** esses headers quando vêm do cliente. (3) A correção da menção a `DELETE` em `services/gateway-service/AGENTS.md` é do Bolívia; este plano não altera esse arquivo |
| D20 | **Decidida pelo CLI — revisar.** A `main` do raiz (PR #13, merge de 2026-11-06) mapeia todo o M3 para um único `worker-service` (Miqueias + Yuri, sem código). Isso conflita com a D1. A implementação segue a D1 (`cadastro-service` + `busca-service`), não altera o `worker-service` e só acrescenta ao `AGENTS.md` do raiz a linha do `cadastro-service` e uma nota pedindo que o time reconcilie os dois mapeamentos |
| D21 | **Decidida pelo CLI — revisar.** A allowlist proposta em `contracts/` lista só os domínios cuja página oficial foi lida em 2026-11-06 (nsk.com, schaeffler.com, donaldson.com, mann-hummel.com, mann-filter.com, hydac.com). SKF, NTN, Cummins/Fleetguard (hoje Atmus), Baldwin, Caterpillar, Parker, consulta de CA e Siscomex ficam como pendentes até uma pessoa confirmar |
| D22 | **Decidida pelo CLI — revisar.** `ALLOWLIST_DOMINIOS_PATH` é opcional enquanto a allowlist não for acordada; sem ela a V-17 recusa toda fonte com URL (nenhum valor externo entra sem conferência) |
| D23 | **Decidida pelo CLI — revisar.** O stub local de busca (sem `BUSCA_SERVICE_URL`) roda só os modos exato e palavras-chave e responde `busca_completa: true` com `modos_executados` sem `SEMANTICA`, para que ITEM NOVO seja possível sem o busca-service |
| D24 | **Decidida pelo CLI — revisar.** Candidatos legados sem atributos estruturados: até `CADASTRO_CANDIDATOS_EXTRAIR_MAX` (3) por pedido têm os atributos extraídos da própria descrição, com as mesmas travas do Extrai JSON, e guardados com fonte BASE (estado confirmado, evidência PROPOSTO). Sem isso o Decide nunca concluiria JÁ EXISTE sobre a base legada |
| D25 | **Decidida pelo CLI — revisar.** No `POST /v1/materiais` a cadastrista aprova valores existentes e rejeita propostos; um valor novo ou alterado só entra com `fonte_documento`, registrado como fonte `CADASTRISTA` (sem fonte → 422) |
| D26 | **Decidida pelo CLI — revisar.** O carregador da tabela NCM assume o JSON do Portal Único Siscomex (lista `Nomenclaturas` com `Codigo`, `Descricao`, `Data_Inicio`, `Data_Fim`) e recusa outro formato com mensagem clara; conferir com o arquivo real |
| D27 | **Decidida pelo CLI — revisar.** No saneamento, a proposta de BLOQUEIO_DUPLICATA mantém o código mais antigo (menor número) de cada grupo de materiais iguais; a proposta é revisável |
| D28 | **Decidida pelo CLI — revisar.** O saneamento só propõe correção de unidade quando a atual é grafia da unidade padrão (ex.: UN → PC); unidade de embalagem ou outra divergência sem fator cadastrado só entra na contagem do lote |
| D29 | **Decidida pelo CLI — revisar.** Resposta "não sei" do solicitante encerra o laço com ele e leva o pedido à fila `INFORMACAO_INSUFICIENTE` da cadastrista (fila a mais que a seção 5) |
| D30 | **Acordada por Yuri e Miqueias em 2026-11-07.** O papel chamado `busca-service` neste plano é implementado pelo `worker-service` do Yuri (repositório já existente). O escopo dele fica restrito ao lado de leitura: índice, Busca exemplos, Busca similares e Enriquece; lê o cadastro só pelo outbox e grava só o índice no schema `busca`. O `cadastro-service` aceita `X-Service-Name: worker-service` no outbox. Contratos sem mudança de forma. Substitui a pendência da D20 |
| D31 | **Acordada por Yuri e Miqueias em 2026-11-07.** Os pontos da seção 4 estão aceitos como estão: busca devolve só chaves; outbox lido pela API com ack por evento; allowlist em YAML; timeouts de 5 s (busca) e 30 s (enriquecimento); pgvector no schema `busca`; `X-Internal-Token` exigido também pelo `worker-service`. `contracts/` v1 vale como contrato acordado |

---

## 2. O que o repositório tem hoje (levantamento)

| Item | Estado atual | Consequência para o plano |
|---|---|---|
| `services/gateway-service` | Rust · Actix · só `GET /health`; sem auth nem encaminhamento | O `cadastro-service` sobe e é testado sozinho; o gateway encaminha depois |
| `etl/` | Python 3.11 · uv · pandas · SQLite com `material`, `pdm_*`, `pedido`, `pedido_anexo_campo`, `transformacao`, `flag`; normalização própria em `normalize.py` e heurística de classe em `pdm.py` | Carga inicial: importo só as tabelas que são minhas, nunca leio o SQLite em runtime. Pelas D9 e D18, normalização e heurística de classe passam a ser do serviço |
| `contracts/` | **Não existe** | Os schemas da seção 4 criam a pasta |
| `compose.yaml` | Só o gateway; sem banco nem broker | Entram `cadastro-service` e PostgreSQL com pgvector |
| Testes / CI | Nenhum framework de teste nem workflow em PR | `pytest` entra no `cadastro-service` (D3) |
| Base (`01_base_materiais.xlsx`) | 23.554 registros; `STATUS` já tem **ATIVO** (20.014), **BLOQUEADO** (2.331), **OBSOLETO** (1.209); bloqueios legados na descrição: `NAO UTILIZAR - USAR COD 14134058 - ...` | BLOQUEADO **já existe**; o ponteiro para o código ativo só existe como texto (o ETL extrai para `substituto_indicado`) |
| PDM (`03_padrao_cadastro_PDM.xlsx`) | 44 classes; `CLASSES.UNIDADE_PADRAO` e `CRITERIO_IDENTIDADE` (42 por especificação técnica; PDM100 e PDM110 por fabricante + part number); `ATRIBUTOS` com `OBRIGATORIO`, `QUANDO_SE_APLICA`, `FORMATO`, `VALORES_PERMITIDOS` (71 de 229 sem lista); `NCM_REFERENCIA` com 59 linhas, várias condicionais | Base das regras de Validação (seção 7) |
| Pedidos (`02_pedidos_cadastro.xlsx`) | 520 pedidos; PORTAL 279, EMAIL 156, PLANILHA 85; 136 com anexo | Fonte do teste ponta a ponta (seção 8) |

Regra 10 do PDM define identidade: mesma classe, mesmo substantivo e qualificador e mesmos valores nos
**atributos obrigatórios aplicáveis**; nas classes de referência, mesmo fabricante e mesma referência.
Neste plano, "atributo decisivo" = atributo obrigatório aplicável da classe (ou fabricante +
referência, nas classes de referência).

---

## 3. Onde o código vai morar

**Microsserviço novo `cadastro-service`**, repositório `Dog-Mode/cadastro-service`, submodule em
`services/cadastro-service/`, no mesmo padrão do `gateway-service`.

Justificativa:
- **Contexto de negócio próprio.** Dono da capacidade "cadastro de materiais" de ponta a ponta:
  pedidos, decisões, cadastro mestre, propostas, evidências, vínculos e a normalização canônica. Só ele
  grava essas tabelas.
- **Não cabe no gateway** (sem banco, sem regra de negócio, outro dono e outra stack).
- **Não é "serviço de IA".** O LLM é detalhe de implementação de Classifica, Extrai JSON e pergunta.
- **Convenção do repo:** um serviço = um repo = um submodule em kebab-case; o raiz guarda ponteiro,
  `compose.yaml` e `contracts/`.

**Banco (D1/D2):** uma instância PostgreSQL com pgvector no `compose.yaml` raiz, com um **schema e um
usuário por serviço**: `cadastro` (usuário `cadastro_app`) e `busca` (usuário `busca_app`). Cada usuário
só tem permissão no próprio schema, o que mantém a regra "banco por serviço" de `architecture.md`: o
`cadastro-service` nunca lê o schema `busca` e vice-versa. A imagem será `pgvector/pgvector` com tag
exata fixada no passo 2, depois de conferida no registry.

**Rede (D14):** no `compose.yaml`, o `cadastro-service` e o PostgreSQL não têm `ports:` publicadas no
host; só o gateway é exposto. Os outros containers chegam ao serviço pela rede interna do Compose, e
mesmo assim precisam do `X-Internal-Token`.

Estrutura proposta:

```
cadastro-service/
  AGENTS.md            # Owner, Responsibility, Stack, Commands, Conventions, Contracts, Data
  Dockerfile  .env.example  .gitignore  pyproject.toml  uv.lock  openapi.json
  dados/ncm/                        # arquivo público do Siscomex com data no nome + README.md (D15)
  src/cadastro/
    settings.py        # todas as env vars; falha clara na inicialização se faltar obrigatória
    api/               # rotas FastAPI (sem regra de negócio) + dependências de token interno e identidade
    orquestrador/      # fila de pedidos, worker, caminhos, tabela de falhas
    etapas/            # classifica (heurística + LLM), schema_pdm, extrai_json, normaliza, decide, pergunta
    llm/               # cliente próprio (interface + Anthropic + falso para testes)
    validacao/         # regras V-01…V-17 e tabela QUANDO_SE_APLICA
    pdm/               # leitura do PDM do próprio banco
    portas/            # interfaces busca/exemplos/enriquece + clientes HTTP + stubs
    store/             # acesso ao PostgreSQL, migrações, outbox
    importacao/        # carga única do ETL e carga da tabela NCM
  tests/
```

**Configuração** (todas em `settings.py` e `.env.example`; nenhum id de modelo, URL ou credencial fixo
no código):

| Variável | Obrigatória | Valor em `.env.example` | Uso |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | sim | vazio | Sem ela o serviço não sobe: "Configure ANTHROPIC_API_KEY (veja .env.example)" |
| `CADASTRO_LLM_MODEL_CLASSIFICA` | sim | `claude-sonnet-5-5` | Modelo da etapa Classifica |
| `CADASTRO_LLM_MODEL_EXTRAI` | sim | `claude-sonnet-5-5` | Modelo da etapa Extrai JSON |
| `CADASTRO_LLM_MODEL_PERGUNTA` | não | vazio | Vazio = pergunta só por template (D10) |
| `CADASTRO_LLM_TIMEOUT_S` | não | `60` | Timeout por chamada |
| `CADASTRO_DATABASE_URL` | sim | exemplo sem senha real | Conexão com o schema `cadastro` |
| `INTERNAL_SERVICE_TOKEN` | sim | vazio | Token interno exigido em `X-Internal-Token` (D14); sem ele o serviço não sobe |
| `ALLOWLIST_DOMINIOS_PATH` | sim | caminho do `contracts/allowlist-dominios.v1.yaml` montado no container | Conferência V-17 |
| `BUSCA_SERVICE_URL` | não | vazio | Vazio = stub local da busca e do enriquecimento |
| `BUSCA_TIMEOUT_S`, `ENRIQUECE_TIMEOUT_S` | não | `5`, `30` | Timeouts das chamadas ao `busca-service` |
| `FORA_DO_PDM_LIMIAR_N` | não | `3` | Itens distintos para sugerir classe nova (D11) |
| `CADASTRO_BIND_ADDR`, `LOG_LEVEL` | não | `0.0.0.0:8000`, `INFO` | Servidor e log |

`.gitignore` com `.env` entra no **primeiro commit**, antes de qualquer outro arquivo. O `.env` real
nunca é criado por mim; a chave e o token interno nunca são pedidos no chat nem escritos em arquivo. Os testes não leem o
`.env`: recebem as settings por fixture, com o cliente de LLM falso.

---

## 4. Contratos (revisão do Yuri)

Tudo o que cruza com o `busca-service` fica em `contracts/` no raiz (D16): os schemas 4a a 4d em JSON
Schema 2020-12 e a allowlist 4e, todos com versão no nome (`.v1`). **Qualquer mudança em `contracts/`
exige revisão do Miqueias e do Yuri.** Depois de acordado, mudança só compatível (campo opcional novo)
ou nova versão. Exemplos com o pedido `SC-202600037`
("parafuso sextavado metrica grossa m12 150 mm 5.8 aco carbono zincado branco din 933").

Toda chamada entre serviços leva `traceparent` e `X-Internal-Token` (D14). Quando o `busca-service`
chama o `cadastro-service`, envia também `X-User-Role: servico` e `X-Service-Name: busca-service`.
Quando o `cadastro-service` chama o `busca-service`, envia o mesmo token interno (formato a confirmar
com o Yuri e com Iran/Bolívia — Q1).

### 4a. Pedido estruturado — saída do Extrai JSON (`contracts/especificacao-pedido.v1.json`)

Produzido pelo `cadastro-service` (Extrai JSON + Normaliza); consumido pela Busca similares e pelo
Enriquece. Os valores chegam **já normalizados** (D9).

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "especificacao-pedido.v1",
  "type": "object",
  "required": ["pedido_id", "caminho", "texto_original", "texto_normalizado", "atributos"],
  "properties": {
    "pedido_id": { "type": "string" },
    "caminho": { "enum": ["NORMAL", "FORA_DO_PDM"] },
    "id_pdm": { "type": ["string", "null"], "pattern": "^PDM\\d{3}$" },
    "familia_fora_pdm": { "type": ["string", "null"], "description": "Só no caminho FORA_DO_PDM: substantivo normalizado (ex.: NOTEBOOK)" },
    "texto_original": { "type": "string", "description": "Texto do solicitante como chegou; nunca alterado" },
    "texto_normalizado": { "type": "string", "description": "Maiúsculas, sem acento; só para buscar e comparar" },
    "fabricante": { "$ref": "#/$defs/valor" },
    "referencia_fabricante": { "$ref": "#/$defs/valor", "description": "Hífens, barras e sufixos preservados" },
    "atributos": { "type": "array", "items": { "$ref": "#/$defs/atributo" } },
    "fora_da_identidade": {
      "type": "object",
      "description": "Quantidade, aplicação e contexto: nunca entram na comparação",
      "properties": { "quantidade": { "type": ["string", "null"] }, "aplicacao": { "type": ["string", "null"] } }
    },
    "transformacoes": {
      "type": "array",
      "items": { "type": "object", "required": ["campo", "original", "normalizado", "regra"],
        "properties": { "campo": {"type": "string"}, "original": {"type": "string"}, "normalizado": {"type": "string"}, "regra": {"type": "string"} } }
    }
  },
  "$defs": {
    "valor": { "type": "object", "required": ["original"],
      "properties": { "original": { "type": ["string", "null"] }, "normalizado": { "type": ["string", "null"] } } },
    "atributo": {
      "type": "object",
      "required": ["atributo", "estado", "obrigatorio"],
      "properties": {
        "atributo": { "type": "string", "description": "Nome exato da aba ATRIBUTOS" },
        "valor_original": { "type": ["string", "null"] },
        "valor_normalizado": { "type": ["string", "null"] },
        "estado": { "enum": ["confirmado", "nao_informado", "nao_encontrado", "nao_se_aplica", "conflitante", "proposto_aguardando_validacao"] },
        "obrigatorio": { "type": "boolean", "description": "Já resolvido pela tabela QUANDO_SE_APLICA" },
        "modo": { "enum": ["informado_pelo_solicitante", "extraido", "inferido_de_norma"] },
        "trecho_origem": { "type": ["string", "null"], "description": "Trecho do pedido ou do anexo de onde o valor saiu" }
      }
    }
  }
}
```

### 4b. Busca — `POST {BUSCA_SERVICE_URL}/v1/busca/similares` (`contracts/busca-similares.v1.json`)

Provedor: `busca-service`. Consumidor: orquestrador (Busca similares) e saneamento.

Entrada:

```json
{
  "type": "object",
  "required": ["especificacao", "escopo"],
  "properties": {
    "especificacao": { "$ref": "especificacao-pedido.v1" },
    "escopo": { "type": "array", "items": { "enum": ["BASE", "PEDIDOS_ABERTOS"] }, "description": "FORA_DO_PDM usa os dois (REQ-25)" },
    "status_material": { "type": "array", "items": { "enum": ["ATIVO", "BLOQUEADO", "OBSOLETO"] }, "default": ["ATIVO"] },
    "excluir_chaves": { "type": "array", "items": { "type": "string" }, "description": "Ex.: o próprio código, no saneamento" },
    "limite": { "type": "integer", "minimum": 1, "maximum": 50, "default": 10 }
  }
}
```

Saída:

```json
{
  "type": "object",
  "required": ["busca_completa", "candidatos"],
  "properties": {
    "busca_completa": { "type": "boolean", "description": "false se algum modo falhou; o Decide então nunca devolve ITEM NOVO (REQ-14)" },
    "modos_executados": { "type": "array", "items": { "enum": ["EXATA", "PALAVRAS_CHAVE", "SEMANTICA"] } },
    "versao_indice": { "type": "string", "description": "Último evento do outbox aplicado ao índice" },
    "candidatos": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["tipo_registro", "chave", "score", "tipos_match"],
        "properties": {
          "tipo_registro": { "enum": ["MATERIAL", "PEDIDO"] },
          "chave": { "type": "string", "description": "CODIGO_MATERIAL ou ID_PEDIDO" },
          "score": { "type": "number", "minimum": 0, "maximum": 1, "description": "Só ordena; não é probabilidade calibrada nem prova de identidade" },
          "tipos_match": { "type": "array", "items": { "enum": ["EXATA_REFERENCIA", "EXATA_TEXTO", "PALAVRAS_CHAVE", "SEMANTICA"] } },
          "trecho": { "type": "string", "description": "Texto indexado que casou, para exibição" }
        }
      }
    }
  }
}
```

A busca devolve **chaves, score e tipo de match**, não atributos: o Decide lê os atributos no banco do
`cadastro-service`, que é a fonte de verdade. O índice é uma cópia alimentada pelo outbox (4d).

Busca exemplos (RAG), mesmo provedor: `POST {BUSCA_SERVICE_URL}/v1/busca/exemplos`
`{id_pdm, texto_normalizado, limite, excluir_chaves}` → `{exemplos: [{codigo, descricao_padrao}]}`.
`excluir_chaves` recebe o conjunto reservado da avaliação (REQ-5).

### 4c. Enriquece — `POST {BUSCA_SERVICE_URL}/v1/enriquecimentos` (`contracts/enriquecimento.v1.json`)

Provedor: `busca-service`. Só é chamado se faltar atributo obrigatório **e** houver fabricante + código
ou referência padronizada (REQ-8).

Entrada: `{pedido_id | codigo, id_pdm, fabricante, referencia_fabricante, atributos_faltantes: [...],
valores_permitidos: {atributo: [...]}, anexo?: {tipo, conteudo}, registro_real: bool}`.
`registro_real` indica se o item está entre os 15 últimos da base (REQ-32).

Saída:

```json
{
  "type": "object",
  "required": ["resultados", "nao_encontrados"],
  "properties": {
    "resultados": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["atributo", "valor", "fonte", "metodo", "status"],
        "properties": {
          "atributo": { "type": "string" },
          "valor": { "type": "string" },
          "valor_original": { "type": "string", "description": "Como aparece na fonte, antes de conversão" },
          "fonte": {
            "type": "object",
            "required": ["tipo", "documento"],
            "properties": {
              "tipo": { "enum": ["ANEXO", "PDM", "BASE", "CATALOGO_FABRICANTE", "NORMA", "CA_MTE"] },
              "documento": { "type": "string", "description": "URL ou identificação do documento" },
              "dominio": { "type": ["string", "null"], "description": "Obrigatório quando documento é URL; conferido contra a allowlist (V-17)" },
              "variante_descrita": { "type": "string", "description": "Produto/variante exata que a fonte descreve" },
              "localizacao": { "type": ["string", "null"], "description": "Página, tabela, linha, coluna" },
              "versao_data": { "type": ["string", "null"] }
            }
          },
          "metodo": { "enum": ["extraido", "inferido_de_norma", "informado_pelo_solicitante", "copiado_da_base"] },
          "part_number_exato": { "type": "boolean" },
          "status": { "enum": ["ACEITO", "REJEITADO"] },
          "motivo_rejeicao": { "type": ["string", "null"] }
        }
      }
    },
    "nao_encontrados": { "type": "array", "items": { "type": "string" } }
  }
}
```

Todo valor `ACEITO` entra como `proposto_aguardando_validacao` com um registro de evidência; só vira
`confirmado` com a aprovação da cadastrista (REQ-17). A Validação rejeita valor enriquecido sem fonte
(V-09) ou com domínio fora da allowlist (V-17).

### 4d. Eventos do outbox (`contracts/eventos-cadastro.v1.json`)

Provedor: `cadastro-service`. Consumidor: `busca-service`, por polling **pela API**, nunca pelo banco
(D7, D14). Papel exigido: `servico` com `X-Service-Name: busca-service`.

- `GET /v1/eventos?status=pendente&limite={1..500}` → eventos `PENDENTE` em ordem crescente de
  `evento_id`; cada entrega soma 1 em `tentativas`.
- `POST /v1/eventos/{evento_id}/ack` → marca o evento como `ENTREGUE`. Repetir o ack de um evento já
  entregue devolve `200` sem mudar nada.
- Entrega **pelo menos uma vez**: o consumidor deve ser idempotente por `(chave, versao)` e aplicar os
  eventos de uma mesma chave em ordem de `versao`.

```json
{
  "type": "object",
  "required": ["evento_id", "tipo", "ocorrido_em", "chave", "versao", "dados"],
  "properties": {
    "evento_id": { "type": "integer", "description": "Sequencial, só cresce" },
    "tipo": { "enum": ["material.criado", "material.atualizado", "material.bloqueado", "pedido.aberto", "pedido.encerrado"] },
    "ocorrido_em": { "type": "string", "format": "date-time" },
    "chave": { "type": "string", "description": "CODIGO_MATERIAL ou ID_PEDIDO" },
    "versao": { "type": "integer", "description": "Versão do material/pedido após a mudança" },
    "dados": {
      "type": "object",
      "description": "Estado completo após a mudança (não é diff), para reindexar sem consultar outro serviço",
      "properties": {
        "id_pdm": { "type": ["string", "null"] },
        "status": { "type": "string" },
        "codigo_ativo": { "type": ["string", "null"] },
        "descricao_padrao": { "type": ["string", "null"] },
        "texto_normalizado": { "type": "string" },
        "fabricante": { "type": ["string", "null"] },
        "referencia_fabricante": { "type": ["string", "null"] },
        "atributos": { "type": "array", "items": { "type": "object", "properties": { "atributo": {"type": "string"}, "valor_normalizado": {"type": ["string", "null"]}, "estado": {"type": "string"} } } }
      }
    }
  }
}
```

`pedido.aberto` / `pedido.encerrado` existem para o escopo `PEDIDOS_ABERTOS` (REQ-25): o índice precisa
conhecer os pedidos FORA_DO_PDM em aberto. Na carga inicial, o `busca-service` pode ler todos os
eventos desde `evento_id = 0`; a importação do ETL gera um `material.criado` por material.

### 4e. Allowlist de domínios (D11, D16)

Arquivo `contracts/allowlist-dominios.v1.yaml` no raiz, compartilhado: o Enriquece aplica, a Validação
confere de novo (V-17). Uma cópia em cada serviço divergiria. Conteúdo inicial — **cada domínio será confirmado no site oficial
antes de entrar; nenhum está preenchido ainda**:

| Fonte | Uso | Domínio |
|---|---|---|
| SKF | Rolamentos | a confirmar |
| Schaeffler (FAG) | Rolamentos | a confirmar |
| NSK | Rolamentos | a confirmar |
| NTN | Rolamentos | a confirmar |
| Cummins Filtration (Fleetguard) | Filtros | a confirmar |
| Donaldson | Filtros | a confirmar |
| Baldwin | Filtros | a confirmar |
| Caterpillar | Filtros | a confirmar |
| MANN+HUMMEL | Filtros | a confirmar |
| Parker | Filtros | a confirmar |
| Hydac | Filtros | a confirmar |
| Consulta de CA (Ministério do Trabalho) | EPIs | a confirmar |
| Portal Único Siscomex | NCM | a confirmar |

**Pontos para o Yuri confirmar:** (1) busca devolve só chaves, sem atributos; (2) formato e semântica
do outbox (4d), incluindo `pedido.aberto` e o ack por evento; (3) formato YAML da allowlist (4e);
(4) timeouts esperados (proposta: busca 5 s, enriquecimento 30 s); (5) uso de pgvector no schema
`busca`; (6) o `busca-service` também exige `X-Internal-Token` nas chamadas que recebe.

---

## 5. Endpoints do `cadastro-service`

Base `/v1`. Todas as rotas, exceto `/health`, passam por duas dependências FastAPI trocáveis, nesta
ordem (D6, D14), **antes** de qualquer acesso ao banco:
1. **Token interno:** `X-Internal-Token` igual a `INTERNAL_SERVICE_TOKEN` (comparação em tempo
   constante). Ausente ou diferente → `401`, sem ler mais nenhum header.
2. **Identidade:** `X-User-Role` ∈ {`solicitante`, `cadastrista`, `servico`}; `X-User-Id` obrigatório para
   `solicitante` e `cadastrista`; `X-Service-Name: busca-service` obrigatório para `servico`. O papel
   `servico` só acessa `/v1/eventos`; qualquer outra rota → `403`.

Erros sempre no formato abaixo, com mensagem genérica; mensagem de exceção e stack nunca vão ao cliente:

```json
{ "erro": { "codigo": "VALIDACAO_FALHOU", "mensagem": "Validação falhou", "detalhes": [ { "regra": "V-03", "atributo": "CLASSE RESISTENCIA", "motivo": "valor fora de VALORES_PERMITIDOS" } ] } }
```

Códigos comuns: `401` sem token interno ou sem identidade · `403` perfil sem permissão · `404` inexistente · `405` método não
suportado (qualquer `DELETE`) · `409` conflito de estado ou versão · `422` entrada inválida ou Validação
falhou · `503` dependência obrigatória indisponível.

| Método e rota | Perfil | Entrada | Saída | Erros específicos |
|---|---|---|---|---|
| `GET /health` | público | — | `200 {"status":"ok"}`, sem banco nem dependências | — |
| `POST /v1/pedidos` | solicitante | `{canal: PORTAL\|EMAIL\|PLANILHA, texto, anexo?: {tipo, conteudo}, centro?, urgencia?}` + header `Idempotency-Key` | `202 {pedido_id, status: RECEBIDO}` | `409` mesma chave com corpo diferente · `422` |
| `GET /v1/pedidos/{id}` | solicitante (só os seus) · cadastrista | — | status, caminho, saída, pergunta pendente, comparação lado a lado, evidências, histórico de etapas | `404` · `403` |
| `POST /v1/pedidos/{id}/respostas` | solicitante dono | `{resposta}` ou `{nao_sei: true}`, opcional `atributo` | `202`; volta para a fila com o original preservado | `409` pedido não está `AGUARDANDO_SOLICITANTE` |
| `POST /v1/pedidos/{id}/cancelar` | solicitante dono · cadastrista | `{motivo}` | `200`, status `CANCELADO` | `409` pedido já concluído |
| `POST /v1/pedidos/{id}/resolucoes` | cadastrista | `{acao: USAR_CODIGO\|TRATAR_COMO_NOVO\|DEVOLVER, codigo?, pergunta?, justificativa}` (POSSÍVEL DUPLICATA e SEM_PDM) | `200` com o novo status | `409` fora da fila · `422` |
| `GET /v1/filas/{fila}` | cadastrista | `POSSIVEL_DUPLICATA`, `ITEM_NOVO`, `SEM_PDM`, `FALHA_TECNICA`; filtros `id_pdm`, `urgencia` | lista paginada | `404` |
| `POST /v1/materiais` | cadastrista | `{pedido_id, atributos aprovados (valor + evidência), unidade, ncm, fabricante?, referencia?, pdm_pendente}` | `201 {codigo, status: ATIVO, descricao_padrao}` + evento `material.criado` | `422` Validação · `409` identidade já ATIVA (V-14) |
| `PUT /v1/materiais/{codigo}` | cadastrista | `{proposta_id, versao_material}` | `200` + evento `material.atualizado` ou `material.bloqueado`; proposta vira `APLICADA` | `404` · `409` versão mudou ou proposta não `APROVADA` · `422` |
| `GET /v1/materiais/{codigo}` | solicitante · cadastrista | — | material, atributos com estado e evidência, vínculos, status, código ativo | `404` |
| `POST /v1/equivalencias` | cadastrista | `{codigo_a, codigo_b, tipo: EQUIVALENTE_MARCA\|SUBSTITUICAO_APROVADA, condicoes?, evidencia}` | `201` vínculo `ATIVO` (nunca une códigos — regra 13) | `409` vínculo já ativo |
| `POST /v1/equivalencias/{id}/desativar` | cadastrista | `{motivo}` | `200`, status `INATIVO` | `409` já inativo |
| `POST /v1/saneamento/lotes` | cadastrista | `{id_pdm? \| codigos?: [...], limite}` | `202 {lote_id}`; gera propostas, não grava material | `422` lote vazio ou grande demais |
| `GET /v1/saneamento/lotes/{id}` | cadastrista | — | progresso e contagem por tipo de proposta | `404` |
| `GET /v1/propostas` | cadastrista | filtros `status`, `tipo`, `id_pdm`, `lote_id` | propostas com evidências e histórico | — |
| `POST /v1/propostas/{id}/aprovar` | cadastrista | `{justificativa}` | `200`, status `APROVADA` (ainda não aplicada) | `409` não está `SUGERIDA` |
| `POST /v1/propostas/{id}/rejeitar` | cadastrista | `{justificativa}` | `200`, status `REJEITADA` | `409` não está `SUGERIDA` |
| `GET /v1/eventos?status=pendente` | `servico` (`busca-service`) | `limite` | eventos pendentes (4d) | `403` para qualquer outro papel |
| `POST /v1/eventos/{id}/ack` | `servico` (`busca-service`) | — | `200`, evento `ENTREGUE` (idempotente) | `404` · `403` para qualquer outro papel |

Fluxo de uma proposta: `SUGERIDA` → `aprovar` → `APROVADA` → `PUT /materiais/{codigo}` → `APLICADA`
(ou `SUGERIDA` → `rejeitar` → `REJEITADA`). Aprovar e aplicar são passos separados para que a aplicação
rode a Validação e o controle de versão no momento da gravação.

---

## 6. Fluxo do orquestrador

**Fila sem broker (D13):** a tabela `pedido` é a fila. O worker roda dentro do serviço, pega pedidos
`RECEBIDO` com `SELECT … FOR UPDATE SKIP LOCKED` (mais de um worker não pega o mesmo pedido), marca
`EM_PROCESSAMENTO` e grava cada etapa em `execucao_etapa`. Uma reinicialização retoma pedidos
`EM_PROCESSAMENTO` a partir da última etapa concluída. Planilhas em lote entram como vários pedidos.

Estados do pedido: `RECEBIDO` → `EM_PROCESSAMENTO` → `AGUARDANDO_SOLICITANTE` | `NA_FILA_CADASTRISTA` |
`CONCLUIDO` | `DEVOLVIDO` | `CANCELADO`.

### Caminho NORMAL

1. **Classifica**, em duas camadas (D18) → classe, `SERVICO` ou `FORA_DO_PDM`:
   - **(a) Heurística determinística** (portada de `etl/pdm.py`): expande abreviações, exige o
     substantivo da classe no início e o qualificador nos primeiros tokens, escolhe a frase mais longa e
     usa `GRUPO_MERCADORIA` para detectar ambiguidade entre classes irmãs. Só decide quando há **uma**
     classe; nunca conclui `SERVICO` nem `FORA_DO_PDM`.
   - **(b) LLM** (modelo `CADASTRO_LLM_MODEL_CLASSIFICA`; prompt com as 44 classes e as listas de
     substantivos de PDM110 e PDM050), só quando a heurística não decide ou é ambígua. As classes
     candidatas da heurística vão no prompt.
   - Cada classificação grava a camada (`heuristica` \| `llm`), a regra ou frase que casou e os
     candidatos, para medir a taxa de acerto da heurística e mostrar na demo.
   - Observação: em pedidos de texto livre ("preciso de 10 parafuso…") o substantivo raramente abre o
     texto, então a heurística deve decidir pouco no cadastro; o ganho maior é no saneamento, onde as
     descrições da base começam pelo substantivo.
2. **Schema PDM** (código) → atributos aplicáveis (com a tabela `QUANDO_SE_APLICA`), `VALORES_PERMITIDOS`,
   unidade e NCM de referência.
3. **Busca exemplos** (`busca-service`) → exemplos para o prompt.
4. **Extrai JSON** (LLM, modelo `CADASTRO_LLM_MODEL_EXTRAI`) com **tool use**: o input schema da
   ferramenta é gerado por classe, cada atributo com lista vira `enum` de `VALORES_PERMITIDOS` mais
   `null`; o resultado é validado de novo contra o schema 4a.
5. **Normaliza** (código; versão canônica, D9) → valores normalizados + log de transformações.
6. **Enriquece** (`busca-service`; só com o gatilho do REQ-8) → valores propostos com fonte.
7. **Busca similares** (`busca-service`; escopo `BASE`) → candidatos.
8. **Decide** (código) → saída.
9. **Validação** (código) — pré-checagem automática V-01 a V-17; o resultado vai junto para a
   cadastrista.
10. **Gravação** — só por `POST /v1/materiais` ou `PUT /v1/materiais/{codigo}` da cadastrista, que roda
    a Validação de novo na mesma transação e grava o evento no outbox.

Saídas do Decide: `FALTA_INFORMACAO` → pergunta → `AGUARDANDO_SOLICITANTE` · `JA_EXISTE` → `CONCLUIDO`
com o código · `POSSIVEL_DUPLICATA` → fila `POSSIVEL_DUPLICATA` · `ITEM_NOVO` → fila `ITEM_NOVO`.

**Pergunta ao solicitante (D10):** gerada por **template** a partir dos atributos obrigatórios nulos ou
`conflitantes` (ex.: "Qual a CLASSE RESISTENCIA? Opções: 5.8, 8.8, 10.9, …"). Se
`CADASTRO_LLM_MODEL_PERGUNTA` estiver definido, o LLM só reescreve o texto do template; o conteúdo
(quais atributos, quais opções) nunca vem do LLM.

### Caminho FORA_DO_PDM

Classifica (devolve também `familia_fora_pdm`) → **Normaliza** (texto) → **Busca similares** (escopo
`BASE` + `PEDIDOS_ABERTOS`) → **Decide** → sempre `FORA_DO_PDM` → fila `SEM_PDM` + evento
`pedido.aberto`. Pula Schema PDM, Busca exemplos, Extrai JSON e Enriquece.

**Contador de itens distintos (D11):** cada pedido FORA_DO_PDM é ligado a um `item_fora_pdm`. Se a busca
devolver um pedido aberto com match `EXATA_TEXTO` (mesmo texto normalizado), ou se a cadastrista
resolver como "mesmo item", ele entra no item existente; senão cria um item novo. O contador por
`familia_fora_pdm` conta **itens**, não pedidos: os 4 pedidos de "notebook 16gb ram" contam 1. Ao
atingir `FORA_DO_PDM_LIMIAR_N` (3), o sistema cria uma proposta `CLASSE_NOVA_PDM` para a família.

### Caminho SERVICO

Classifica → para → `DEVOLVIDO` com a mensagem "não é cadastro de material", registrada.

### Quando uma etapa falha

Toda chamada externa tem timeout configurável. Só repito chamadas idempotentes, até 2 vezes, com
backoff exponencial.

| Etapa | Falha | Comportamento |
|---|---|---|
| Classifica | Heurística não decide e o LLM está fora do ar, em timeout ou responde inválido | Fila `FALHA_TECNICA` (nunca força classe) |
| Classifica | Classe incerta | `FORA_DO_PDM` (REQ-26) |
| Schema PDM | Classe sem schema | Erro de dados → `FALHA_TECNICA` |
| Busca exemplos | Serviço fora / timeout | Segue sem exemplos; registra a lacuna |
| Extrai JSON | Saída inválida contra o schema | 1 nova tentativa com o erro de validação no prompt; depois `FALHA_TECNICA` |
| Normaliza | Valor não normalizável | Mantém o original, estado `conflitante`, registra |
| Enriquece | Serviço fora / timeout / nada aceito | Atributo fica `nao_encontrado`; segue |
| Busca similares | Serviço fora ou `busca_completa: false` | Decide **nunca** devolve `ITEM_NOVO`; vai para `POSSIVEL_DUPLICATA` com aviso "busca incompleta" |
| Pergunta (LLM opcional) | LLM fora | Usa o texto do template |
| Decide | Exceção de código | `FALHA_TECNICA` (bug; log com `traceparent`) |
| Gravação | Banco indisponível / conflito | `503` ou `409`; nada parcial (material + evidências + outbox numa transação) |

Cada etapa grava em `execucao_etapa`: tentativa, status, duração, código de erro (sem mensagem de
exceção exposta) e o `traceparent`.

### Saneamento (por classe ou lote)

`POST /v1/saneamento/lotes` cria o lote; o mesmo worker processa. Para cada material: roda o
**mesmo Classifica** (heurística primeiro; LLM só nos casos que ela não decide — D18), Extrai JSON sobre
a descrição longa, Normaliza, Enriquece,
Busca similares (escopo `BASE`, `excluir_chaves` = o próprio código) e Decide. Em vez de gravar, gera
propostas `SUGERIDA`: `BLOQUEIO_DUPLICATA` (código mantido, códigos a bloquear, evidências), `CORRECAO`
(unidade, descrição; NCM só sinalizado para o fiscal) e `ENRIQUECIMENTO`. O relatório do lote mostra
quantos itens cada camada classificou.

---

## 7. Modelo de dados (schema `cadastro`)

**Já existe** (importado uma vez da carga do ETL; nunca lido em runtime):

| Tabela | Origem | Observação |
|---|---|---|
| `material` | ETL `material` | Campos da base, `STATUS` (ATIVO/BLOQUEADO/OBSOLETO), `substituto_indicado`, `id_pdm_proposto` |
| `pdm_classe`, `pdm_atributo`, `pdm_ncm`, `pdm_unidade`, `pdm_grupo`, `pdm_substantivo`, `pdm_regra` | ETL | Somente leitura no serviço |
| `pedido`, `pedido_anexo_campo` | ETL | Pedidos de exemplo (teste ponta a ponta) |
| `transformacao`, `flag` | ETL | Histórico de normalização e defeitos da carga |

**Novo:**

| Tabela / campo | Para quê |
|---|---|
| `material.codigo_ativo` | Ponteiro estruturado para o código ativo quando `BLOQUEADO` (preenchido na importação a partir de `substituto_indicado`, quando ele existe e está ATIVO) |
| `material.versao` | Controle otimista do `PUT` |
| `material.pdm_pendente`, `material.origem` | Cadastro mínimo fora do PDM; `BASE_LEGADA` ou `CADASTRO` |
| `material_atributo` | Um registro por atributo: valor original, valor normalizado, estado |
| `evidencia` | Rastreio por atributo: entidade, chave, atributo, valor, valor original, fonte, domínio, variante descrita, localização, versão/data, método, status, aprovador, data de aprovação |
| `pedido` (colunas novas) | `canal`, `solicitante_id`, `status` (inclui `CANCELADO`), `caminho`, `id_pdm`, `saida`, `idempotency_key`, `bloqueado_ate` (lease do worker) |
| `classificacao` | Uma linha por classificação de pedido ou material: entidade, chave, resultado (`id_pdm`, `SERVICO`, `FORA_DO_PDM`), **camada** (`heuristica` \| `llm`), regra ou frase que casou, candidatos, modelo usado (quando `llm`), data (D18) |
| `pedido_resposta` | Respostas do ITERA (incluindo "não sei"), ligadas ao pedido original |
| `execucao_etapa` | Uma linha por etapa e tentativa |
| `decisao` | Saída, candidatos avaliados, comparação atributo a atributo, pergunta, responsável, data |
| `proposta` | Tipo (`BLOQUEIO_DUPLICATA`, `CORRECAO`, `ENRIQUECIMENTO`, `CLASSE_NOVA_PDM`), alvo, diff, evidências, status (`SUGERIDA` → `APROVADA`/`REJEITADA` → `APLICADA`), revisor, datas, lote |
| `proposta_historico` | Cada mudança de status (visão da gerente: sugerido, revisado, aprovado, rejeitado) |
| `vinculo_material` | `EQUIVALENTE_MARCA` e `SUBSTITUICAO_APROVADA` com condições; status `ATIVO`/`INATIVO`; nunca une códigos |
| `item_fora_pdm` | Item distinto fora do PDM: família, texto normalizado de referência, pedidos ligados |
| `lote_saneamento` | Escopo, progresso, contagens |
| `ncm_oficial` | Código, descrição, início e fim de vigência, arquivo de origem e data de download (D8, D15) |
| `outbox_evento` | `evento_id`, `tipo` (evento), `chave` (material/pedido), `versao`, `dados`, `status` (`PENDENTE`/`ENTREGUE`), `tentativas`, `criado_em`, `entregue_em` (D7, D14) |

Nenhuma rota apaga linha. `BLOQUEADO` + `codigo_ativo` substitui a junção; vínculos e equivalências são
desativados por status; o histórico fica intacto.

---

## 8. Regras da Validação

Funções puras em `validacao/`, com id estável. Recebem a especificação proposta e o schema PDM e
devolvem `ok`, `nao_verificado` ou falhas `{regra, atributo, motivo}`, mais avisos. Rodam como
pré-checagem no orquestrador e, obrigatoriamente, no `POST`/`PUT` antes de gravar. Todo resultado vai
para o log da validação do pedido.

**Aplicabilidade (`QUANDO_SE_APLICA`, D12):**
- `sempre` (210 atributos) → aplica; segue `OBRIGATORIO`.
- `quando informado pelo fabricante` (4) → opcional; nunca bloqueia.
- 15 condicionais → tabela escrita à mão em `validacao/aplicabilidade.py`, uma linha por atributo, com a
  condição sobre substantivo/qualificador ou atributo de tipo. Valores atuais: `somente FLANGE` (2),
  `somente MINIDISJUNTOR DIN e CAIXA MOLDADA` (2), `somente TE REDUCAO, LUVA REDUCAO e BUCHA REDUCAO`,
  `todas, exceto conexões para solda de topo (BW)`, `somente conexões para solda de topo (BW)`,
  `todas, exceto FLANGE`, `somente cabos de 1 condutor`, `somente terminais de OLHAL e FORQUILHA`,
  `somente disjuntor MOTOR`, `somente MINIDISJUNTOR DIN`, `somente VAQUETA e RASPA`,
  `somente CORTE e DESBASTE`, `somente FLAP`.
- Valor fora da tabela → atributo não bloqueia e a validação registra aviso `APLICABILIDADE_DESCONHECIDA`.

| Id | Regra | Fonte | Teste (casos mínimos) |
|---|---|---|---|
| V-01 | Caminho NORMAL tem `id_pdm` existente | `CLASSES` | classe válida; `PDM999`; nula |
| V-02 | Todo atributo obrigatório **aplicável** está preenchido | `OBRIGATORIO` + aplicabilidade, regra 7 | parafuso sem `CLASSE RESISTENCIA` → falha; atributo "somente FLANGE" num item roscado → não exigido; "quando informado pelo fabricante" vazio → ok |
| V-03 | Valor de atributo com lista está **exatamente** em `VALORES_PERMITIDOS` | `VALORES_PERMITIDOS`, regra 4 | `8.8` ok; `8,8` falha; `GALVANIZADO` falha |
| V-04 | Atributo sem lista segue o `FORMATO` (MM com vírgula decimal, fração + POL, BAR, MM2) | `FORMATO`, regras 5 e 6 | `16,25MM` ok; `16.25MM` falha; `1.1/4POL` ok |
| V-05 | Unidade = `UNIDADE_PADRAO` da classe | `CLASSES.UNIDADE_PADRAO`, regra 11 | `PC` ok; `CX` falha; luva `PR` ok |
| V-06 | NCM no formato `0000.00.00` | regra 12 | `7318.15.00` ok; `73181500` falha |
| V-07 | NCM ∈ `NCM_REFERENCIA` da classe; nas regras automatizáveis, o NCM do atributo (PDM110 por `APLICACAO` e exceções por substantivo) | `NCM_REFERENCIA` | porca com `7318.15.00` → falha sugerindo `7318.16.00`; bucha de britador cônico `8474.90.00` ok |
| V-08 | NCM existe e está vigente em `ncm_oficial`; tabela vazia → `nao_verificado` + registro no log | Siscomex (D8) | código inexistente → falha; tabela vazia → `nao_verificado`, não reprova |
| V-09 | Todo atributo enriquecido tem evidência com `fonte.documento` e `metodo` | REQ-8, REQ-30 | enriquecido sem fonte → falha |
| V-10 | Nenhum atributo `confirmado` sem evidência ou sem aprovador | `AGENTS.md` | confirmado sem aprovador → falha |
| V-11 | Descrição no formato `SUBSTANTIVO QUALIFICADOR; ATRIBUTO: VALOR; ...`, maiúsculas, sem acento, na ordem de `ATRIBUTOS.ORDEM` | regras 1–3 | ordem trocada → falha |
| V-12 | Classes de referência (PDM100, PDM110) têm fabricante + referência | `CRITERIO_IDENTIDADE`, regra 9 | filtro sem referência → falha |
| V-13 | `PDM PENDENTE` valida só o mínimo: descrição não vazia e normalizada, unidade ∈ `UNIDADES`, NCM com V-06 e V-08 | REQ-27 | notebook com `PC` e NCM válido ok; sem NCM → falha |
| V-14 | Não existe outro material ATIVO com a mesma identidade (regra 10), checado na transação do `POST` | regra 10 | segundo cadastro igual → `409` |
| V-15 | `PUT` de bloqueio: código ativo existe, está ATIVO, mesma classe, não é o próprio código, não está bloqueado | regra 10 | apontar para BLOQUEADO → falha |
| V-16 | `PUT` só aplica proposta `APROVADA` com `versao_material` igual à atual | controle otimista | versão antiga → `409` |
| V-17 | Fonte externa de valor enriquecido tem domínio na allowlist (conferência dupla, D11) | allowlist 4e | domínio de marketplace → falha; domínio de fabricante listado → ok |

Testes: `pytest.mark.parametrize` com ids de caso; pelo menos um caso que passa e um que falha por regra,
e **um teste por linha** da tabela de aplicabilidade.

---

## 9. Plano de testes

Sem dependência de chave: as settings dos testes são montadas por fixture e o LLM é um cliente falso que
devolve respostas gravadas por caso.

**Unitários — Validação (prioridade):** V-01 a V-17 e a tabela de aplicabilidade, com um PDM mínimo de
fixture (PDM001, PDM003, PDM020, PDM040, PDM050, PDM060, PDM062, PDM070, PDM081, PDM100, PDM110)
copiado da planilha.

**Unitários — Decide (prioridade)**, sem rede:

| Caso | Esperado |
|---|---|
| Válvula esfera 2POL inox 316 NPT, candidato com todos os obrigatórios iguais | `JA_EXISTE` |
| Parafuso M12×50 8.8 vs. candidatos M12×50 sem classe e M12×50 10.9 | nunca `JA_EXISTE`; `POSSIVEL_DUPLICATA` |
| Pedido sem `CLASSE RESISTENCIA` | `FALTA_INFORMACAO`, pergunta lista as opções de `VALORES_PERMITIDOS` |
| `6206-2RSH` vs. `6206-2Z` | não é `JA_EXISTE` |
| Coincidência que depende de atributo obrigatório `proposto` | `POSSIVEL_DUPLICATA` |
| Dois candidatos iguais em todos os obrigatórios | `POSSIVEL_DUPLICATA` |
| Nenhum candidato, busca completa | `ITEM_NOVO` |
| Nenhum candidato, `busca_completa: false` | `POSSIVEL_DUPLICATA` com aviso |
| Filtros equivalentes de marcas diferentes | não é `JA_EXISTE`; sugere vínculo |
| Caminho FORA_DO_PDM | `FORA_DO_PDM` |

**Unitários — Classifica (D18):** os casos de classe que hoje estão em `etl/scripts/verify_spec.py`
(`PARAF. SEXT ...` → PDM001; `PARAFUSO SEXTAVADO INTERNO ...` → PDM002; `ROLETE ...` não é PDM020;
`LUVA` ambígua no grupo EPI01) passam a ser testes da camada heurística; quando a heurística não decide,
o cliente de LLM falso é chamado e a classificação registra `camada = llm`; quando decide, o LLM **não**
é chamado.

**Unitários — orquestrador e outros:** cada linha da tabela "Quando uma etapa falha"; `SKIP LOCKED` com
dois workers; contador de itens distintos (4 pedidos de notebook = 1 item); outbox idempotente;
inicialização sem `ANTHROPIC_API_KEY` ou sem `INTERNAL_SERVICE_TOKEN` falha com a mensagem esperada.

**API (httpx):** cada rota da seção 5 com perfil certo, perfil errado (`403`) e sem headers (`401`);
sem `X-Internal-Token` ou com token errado → `401` mesmo com `X-User-Role: cadastrista` válido; papel
`servico` → `200` em `/v1/eventos` e `403` em `/v1/materiais`, `/v1/pedidos` e `/v1/propostas`;
`servico` sem `X-Service-Name: busca-service` → `403`; ack repetido → `200` sem mudança; qualquer
`DELETE` → `405`.

**Ponta a ponta** (serviço + PostgreSQL + stub do `busca-service`). Duas variantes: com o LLM falso
(roda sempre) e com o LLM real (marcada, pulada sem chave). Resultados esperados entram no gabarito
**antes** de ajustar a solução:

| Pedido | Texto (resumo) | Esperado |
|---|---|---|
| SC-202600001 | bucha excêntrico britador cônico … flsmidth 1626003064 | NORMAL, PDM110, NCM 8474.90.00 |
| SC-202600011 | parafuso sextavado métrica fina 180 mm 8.8 … din 933 | `FALTA_INFORMACAO` (falta BITOLA) |
| SC-202600037 | parafuso sextavado métrica grossa m12 150 mm 5.8 … din 933 | `JA_EXISTE` ou `ITEM_NOVO`, conforme a base (gabarito a preencher) |
| SC-202600131 | rolamento rígido esferas 6211-zz … | NORMAL, PDM020 |
| SC-202600002 | e-mail com ficha técnica de retentor em anexo | NORMAL, PDM032, valores do anexo com evidência |
| SC-202600170, SC-202600253 | notebook 16gb ram | `FORA_DO_PDM`; o segundo cai no mesmo `item_fora_pdm` |
| SC-202600263 | licença de software de cad por 12 meses | `SERVICO` → `DEVOLVIDO` |
| SC-202600052 | serviço de calibração de manômetros | `SERVICO` → `DEVOLVIDO` |

Também: `POST /v1/materiais` aprovado grava e gera `material.criado`; o segundo igual dá `409`; proposta
de bloqueio aprovada + `PUT` deixa o duplicado `BLOQUEADO` com `codigo_ativo` e gera
`material.bloqueado`. No saneamento de uma classe inteira, o relatório mostra quantos itens a
heurística classificou e quantos foram ao LLM.

---

## 10. Ordem de implementação

Cada passo deixa o serviço rodando e termina com uma verificação executada de verdade.

1. **Repositório:** criar `Dog-Mode/cadastro-service`; **primeiro commit só com `.gitignore` (inclui
   `.env`)**; depois `.env.example` com `ANTHROPIC_API_KEY=` vazio.
2. **Esqueleto:** `pyproject` (uv, `pytest`, `pytest-asyncio`, `httpx`), FastAPI com `GET /health`,
   `settings.py` com falha clara sem as obrigatórias, dependências de token interno e de identidade,
   `Dockerfile`, `AGENTS.md` do serviço. No raiz: submodule, `compose.yaml` (serviço + PostgreSQL/pgvector
   com tag fixa + script de schemas e usuários; **sem portas publicadas** para os dois), linha na tabela
   de serviços do `AGENTS.md`. Verificação: `docker compose up --build`, `/health` acessível de dentro
   da rede e **inacessível do host**; subir sem a chave ou sem o token mostra a mensagem esperada.
   **PR do raiz (D17):** commits separados de código e de documentação; o de documentação atualiza
   `AGENTS.md`, `.claude/specs/cadastro_pipeline.md` (e a cópia em `.codex/`) e `etl/AGENTS.md`; a
   descrição do PR lista C1, C2, C3 e C8, uma linha cada sobre o que mudou.
3. **Banco e importação:** migrações da seção 7 e carga única do ETL (preenche `codigo_ativo`; gera
   `material.criado` no outbox).
4. **PDM + aplicabilidade + Validação** (V-01 a V-17) com testes.
5. **Decide** com testes.
6. **Normaliza e heurística de classe canônicas** (portadas de `etl/normalize.py` e `etl/pdm.py`, com
   os 24 casos de `verify_spec.py` como testes).
7. **Contratos:** schemas 4a–4d e allowlist 4e em `contracts/` (após revisão do Yuri, D16), portas,
   clientes HTTP com timeout e token interno, stubs locais; cada domínio da allowlist confirmado no site
   oficial antes de entrar.
8. **Cliente de LLM** (interface, implementação Anthropic, cliente falso) + Classifica em duas camadas
   (heurística → LLM, registrando a camada), Extrai JSON (tool use com `enum`) e pergunta por template,
   testados com o cliente falso.
9. **Orquestrador:** fila na tabela `pedido`, worker com `SKIP LOCKED`, três caminhos, tabela de falhas,
   contador de itens distintos.
10. **Rotas:** pedidos, respostas, cancelar, resoluções, filas, materiais (`POST`/`PUT`), equivalências,
    propostas (aprovar/rejeitar), eventos (`GET ?status=pendente`, `POST /{id}/ack`) só para o papel
    `servico`; `405` para `DELETE`.
11. **NCM oficial:** tabela `ncm_oficial` e script de carga a partir de `dados/ncm/` (arquivo colocado
    pelo Miqueias, com a data de download no nome) + `dados/ncm/README.md` com fonte (Portal Único
    Siscomex, módulo Classif), data e comando de carga.
12. **⏸ Parada:** primeiro passo que precisa do LLM real — aviso o Miqueias para configurar
    `ANTHROPIC_API_KEY` no `.env` local e espero.
13. **Ponta a ponta** com LLM real e com o falso; `openapi.json`; seção Interface de
    `.claude/specs/cadastro_pipeline.md` (e cópia em `.codex/`).
14. **Saneamento:** lotes e propostas.
15. **ETL como cliente (D9, D18):** o ETL passa a usar a normalização e a heurística de classe do
    `cadastro-service` (forma de uso em Q2); `etl/normalize.py` e `etl/pdm.py` deixam de ter lógica
    própria ou são removidos; `verify_spec.py` continua passando; `etl/AGENTS.md` atualizado. PR no raiz.

---

## 11. Contradições encontradas no repositório

C1, C2, C3 e C8 serão resolvidas na documentação do PR do passo 2 (D17). As demais estão registradas
com a forma como o plano as trata.

| # | Decisão / pedido | O que o repositório diz | Onde |
|---|---|---|---|
| C1 | Não existe `DELETE`; nada é apagado (D5) | "Agent de escrita (`POST`, `PUT`, `DELETE`)" | `AGENTS.md` (divisão de responsabilidades) e `services/gateway-service/AGENTS.md`. O PR do passo 2 corrige só o `AGENTS.md` do raiz; **a correção no `gateway-service` é do Bolívia** (D19) |
| C2 | Busca similares = exata + palavras-chave + semântica | "BUSCA SIMILARES — busca semântica no índice" | `AGENTS.md`, REQ-9 da spec, diagrama |
| C3 | Yuri: índice, RAG, Busca similares e Enriquece, num `busca-service` (D1) | Yuri: "Agent de leitura (`GET`), guardrails e RAG"; "a decisão não estabelece dois microsserviços separados para esses agents" | `AGENTS.md` |
| C4 | `busca-service` separado reúne Busca e Enriquece | "Divida por capacidade, nunca por etapa do pipeline" | `architecture.md`. Leitura possível: o `busca-service` é dono da capacidade "recuperação de candidatos e evidência externa", não de etapas soltas |
| C5 | `PUT` aplica proposta de junção (BLOQUEADO + código ativo) | "Fora do MVP: executar consolidação no ERP"; "o MVP gera uma proposta revisável… Não executa migração" | `AGENTS.md`. O plano aplica só no banco do serviço, com aprovação humana, sem migrar saldos nem vínculos |
| C6 | Orquestrador "Decide → Validação → gravação" | ITEM NOVO e POSSÍVEL DUPLICATA passam pela aprovação da cadastrista antes de gravar (REQ-17) | Spec. O plano roda a Validação como pré-checagem e grava só no `POST`/`PUT` da cadastrista |
| C7 | Mesma instância PostgreSQL para os dois serviços (D1) | "Database per service… Never connect to another service's database" | `architecture.md`. Compatível só com schema e usuário separados, sem permissão cruzada (seção 3) |
| C8 | Normalização e heurística de classe canônicas no `cadastro-service`; ETL vira cliente (D9, D18) | "`normalize.py` remains the ETL's normalization implementation"; o ETL gera a carga **antes** de o serviço existir | `etl/AGENTS.md`. O plano faz a troca no último passo, com `verify_spec.py` como checagem |
| C9 | Arquivo `02_pedidos_cadastro` | O ETL espera `pedidos_cadastro.xlsx` (mesmo conteúdo, mesmo SHA-256) | `etl/src/etl_materiais/extract.py` |
| C10 | `GET` de pedidos e materiais no `cadastro-service` | "Yuri — Agent de leitura (`GET`)" | `AGENTS.md` |
| C11 | O serviço falha sem `ANTHROPIC_API_KEY` (D4) | "Local development without cloud access must keep working"; integração opcional deve virar no-op sem env var | `.claude/rules/implementation.md` e `backend.md`. A decisão D4 prevalece; os testes rodam sem chave pelo cliente falso |

---

## 12. Perguntas em aberto

Nenhuma pergunta bloqueia o início da implementação. As questões de identidade foram fechadas pela
D19. Resta uma, que só afeta o passo 15:

| # | Pergunta | Proposta atual (padrão, se ninguém decidir outra coisa até o passo 15) |
|---|---|---|
| Q2 | **ETL como cliente (D9, D18):** o ETL importa o código do `cadastro-service` (dependência de pacote Python apontando para o submodule) ou chama a API? A carga inicial é gerada antes de o serviço ter banco | Importar o pacote: normalização e heurística são funções puras, não precisam do serviço rodando nem de banco, e evitam o ciclo "o serviço precisa da carga, a carga precisa do serviço" |
