# Contratos entre serviços

Tipos que cruzam serviços (plano `docs/planos/pipeline-cadastro.md`, seção 4 e D16). Cada arquivo tem
a versão no nome (`.v1`). Depois de acordado, mudança só compatível (campo opcional novo) ou nova
versão. **Qualquer mudança aqui exige revisão do Miqueias e do Yuri.**

O `worker-service` foi retirado do projeto após a remoção de seu repositório. Os nomes abaixo
registram os participantes originais dos contratos v1; não representam um serviço ativo. Payloads
e a identidade técnica legada são preservados até uma migração acordada pelos donos. A remoção
não atribui automaticamente esses contratos completos ao Rag-Tools ou a outro provedor.

| Arquivo | Provedor e consumidor | Conteúdo |
|---|---|---|
| `identity.md` | gateway-service para cadastro-service | Único papel humano User, mapeado para `cadastrista`; separação de `servico`, validação Cognito e headers confiáveis |
| `especificacao-pedido.v1.json` | cadastro-service para worker-service | Pedido estruturado e normalizado (4a) |
| `busca-similares.v1.json` | worker-service para cadastro-service | `POST /v1/busca/similares`: chaves, score e tipo de match (4b) |
| `busca-exemplos.v1.json` | worker-service para cadastro-service | `POST /v1/busca/exemplos`: exemplos para o prompt (4b) |
| `enriquecimento.v1.json` | worker-service para cadastro-service | `POST /v1/enriquecimentos`: valor, fonte, método e aceite (4c) |
| `eventos-cadastro.v1.json` | cadastro-service para worker-service | Evento do outbox, lido por `GET /v1/eventos?status=pendente` e `POST /v1/eventos/{id}/ack` (4d) |
| `allowlist-dominios.v1.yaml` | compartilhado | Domínios aceitos como fonte externa (4e) |

Toda chamada entre serviços leva `X-Internal-Token` e `traceparent`.
