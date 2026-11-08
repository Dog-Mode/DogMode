# DogMode — cadastro e saneamento de materiais

MVP do Hackathon VX, Desafio 01. O projeto ajuda a cadastrista a identificar materiais industriais
MRO, evitar novos códigos duplicados e revisar propostas de saneamento com evidências.

Descrições parecidas não provam que duas peças são iguais. A decisão compara os atributos decisivos
do PDM; lacunas e conflitos permanecem explícitos. O sistema preserva o pedido original, registra
fontes e transformações e exige a aprovação humana prevista nas regras de negócio.

## Arquitetura atual

O frontend fala com o gateway. Cadastro é o dono dos materiais, pedidos e evidências; Saneamento
produz propostas revisáveis. Os três containers de backend executam em uma task ECS Fargate.
O frontend possui seu próprio serviço ECS Express, com HTTPS gerenciado.

```mermaid
flowchart LR
    U[User / cadastrista] --> FE[Frontend Next.js / ECS Express]
    U --> COG[Amazon Cognito]
    FE -->|access token / rota privada| GW
    subgraph BE[Backend / uma task ECS Fargate]
        GW[Gateway / Rust + Actix Web]
        CAD[Cadastro / FastAPI]
        SAN[Saneamento / FastAPI + pipeline + agente]
        RAG[Rag-Tools / biblioteca Python]
        GW -->|identidade validada + token interno| CAD
        GW -->|identidade validada + token interno| SAN
        CAD --> RAG
    end
    GW -->|valida JWT e grupo User| COG
    GW --> RDS[(RDS / usuários)]
    CAD --> S3[(S3 privado / arquivos e versões)]
    SAN --> S3
    CAD --> LLM[API Anthropic]
    SAN -->|modo agente| LLM
```

| Componente | Responsabilidade |
|---|---|
| [Frontend](services/frontend/AGENTS.md) | Login, cadastro individual e em lote, acompanhamento do saneamento e revisão. Modo API usa os serviços reais; mock é uma escolha explícita. |
| [Gateway](services/gateway-service/AGENTS.md) | Valida tokens Cognito, exige o grupo `User`, propaga identidade confiável e encaminha as APIs internas. |
| [Cadastro](services/cadastro-service/AGENTS.md) | Classificação, extração, validação, comparação, pedidos, materiais, evidências e outbox durável. |
| [Saneamento](services/saneamento-service/AGENTS.md) | Saneamento determinístico ou assistido por agente, auditoria, arquivos de resultado e promoção de versões aprovadas. |
| [Rag-Tools](services/Rag-Tools/AGENTS.md) | Biblioteca dentro do Cadastro para recuperar classes, exemplos e candidatos. Similaridade ordena candidatos; não aprova identidade. |
| [ETL](etl/README.md) | Carga inicial rastreável das planilhas do desafio; não é um banco de runtime. |

O S3 mantém originais, snapshots privados do Cadastro, execuções e versões compartilhadas aprovadas.
A troca da base vigente usa um ponteiro condicional; novos cadastros saem do outbox para objetos
imutáveis antes da consolidação. O RDS guarda usuários autenticados, incluindo nome e e-mail;
senhas e tokens continuam fora dessa tabela. Veja o [contrato de arquivos](contracts/material-files.md)
e o [contrato de identidade](contracts/identity.md).

## Executar localmente

```bash
git clone --recurse-submodules https://github.com/Dog-Mode/DogMode.git
cd DogMode
cp .env.example .env
```

Preencha o `.env` com a configuração do ambiente. O modo API exige Cognito; gateway e serviços
precisam do mesmo `INTERNAL_SERVICE_TOKEN`. Cadastro exige a chave Anthropic e uma carga inicial
válida. Nunca coloque credenciais no Git ou no frontend.

Depois de gerar `etl/data/processed/materiais.sqlite` com o [ETL](etl/README.md), importe a carga
uma vez no volume local de Cadastro:

```bash
docker compose run --rm -v "$(pwd)/etl/data/processed:/seed:ro" cadastro /app/.venv/bin/cadastro-importar --sqlite /seed/materiais.sqlite
docker compose up --build
```

O frontend fica em `http://127.0.0.1:3000` e o gateway em `http://127.0.0.1:8080`.
Os serviços de domínio permanecem internos. `GET /health` não depende de banco, Cognito ou LLM.
Use `docker compose down` para encerrar, preservando os volumes.

Procedimentos e limites: [Cognito](infra/cognito/README.md), [Fargate](infra/fargate/README.md),
[frontend na AWS](infra/frontend-ecs/README.md), [S3](infra/s3/README.md) e
[usuários no RDS](infra/users/README.md). Cada serviço documenta seus próprios comandos e testes.

## Fluxos verificados

Os testes ponta a ponta passaram pelo frontend HTTPS, login Cognito, gateway e serviços reais:
44 classes PDM, consulta de material existente, requisição idempotente, leitura dos arquivos no S3,
saneamento completo e downloads autenticados conferidos pelos hashes do manifesto.
A execução com 23.554 materiais gerou 21.129 registros propostos; isso não representa aprovação
ou consolidação no ERP. Na task anterior de 1 vCPU, levou 7min35s.

Um ambiente isolado com as imagens de produção, Cognito e S3 verificou aprovação explícita,
rejeição de versão desatualizada, novo cadastro, publicação pelo outbox e consolidação idempotente.
Os testes preservaram a base real. Evidências e limites estão no
[registro de verificação](services/frontend/docs/e2e-verification.md).

## Imagem de referência fornecida pelo time

A imagem abaixo foi preservada sem alterações. Ela registra uma versão anterior do desenho:
PostgreSQL para materiais, worker planejado, S3 e login pendentes e Saneamento fora do gateway.
Esses pontos foram substituídos pela arquitetura atual descrita acima; a imagem não é o mapa do deploy.

![Referência histórica da arquitetura fornecida pelo time](docs/diagramas/arquitetura-referencia.jpeg)

## Desenvolvimento

Os serviços são repositórios independentes em submódulos. Entregue o serviço primeiro e atualize o
ponteiro do DogMode depois do merge. Toda tarefa deve ser uma issue atribuída no Kanban, com PR
vinculado pela relação Development. Consulte [CONTRIBUTING.md](CONTRIBUTING.md),
[o briefing e as invariantes](AGENTS.md) e os [contratos](contracts/README.md).
