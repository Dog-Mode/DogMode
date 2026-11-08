# Repasse para deploy

Branch de entrega: **feat/integracao_deploy**, no DogMode, cadastro-service, frontend e gateway-service.
Pedido do usuario: publicar o estado atual e interromper validacoes para o repasse ao Matheus.
O pai fixa os commits dessas branches para permitir reproduzir o conjunto antes do merge em main.
Esta e a excecao de entrega solicitada; nao houve merge, deploy ou mudanca de recurso AWS.

## Pegar exatamente o conjunto entregue

```bash
git fetch origin
git switch feat/integracao_deploy
git pull --ff-only origin feat/integracao_deploy
git submodule update --init services/Rag-Tools services/cadastro-service services/frontend services/gateway-service
```

Usar essa lista explicita: o .gitmodules historico ainda referencia worker-service e ML-service
indisponiveis. Nao e necessario auth-service. Nenhuma dessas pastas locais antigas foi removida.

## O que esta no codigo

- Busca/RAG e enriquecimento nativos no Cadastro, com regras de identidade, aprovacao e auditoria.
- Frontend assistido, complemento no mesmo pedido, evidencias e gravacao confirmada pelo backend.
- Login Cognito code/PKCE, state/nonce de uso unico, assinatura JWT, grupo User, refresh e logout.
  Access/refresh ficam no sessionStorage da aba; nao ha client secret nem chave Claude no browser.
- Gateway protege Cadastro e `/api/saneamento/*`, injeta identidade interna e nao encaminha bearer
  ao servico de dominio. Downloads do saneamento usam o fornecedor de token compartilhado.
- Cadastro pode persistir um arquivo ZIP privado de tabelas CSV no S3. SQLite e somente uma projecao
  em memoria; nao existe arquivo SQLite de runtime nem necessidade de RDS de materiais.
  Grava material/evidencia/outbox juntos; usa ETag/If-Match e If-None-Match na primeira publicacao.
- `compose.runtime.yaml` monta o runtime sem PostgreSQL. O Compose antigo permanece para compatibilidade.

## Configuracao necessaria

Usar Secrets Manager/task role no deploy; os arquivos .env reais e chaves nao foram publicados.

| Onde | Variaveis |
|---|---|
| Frontend | FRONTEND_DATA_MODE=api, GATEWAY_URL (privada), COGNITO_ISSUER, COGNITO_APP_CLIENT_ID, COGNITO_LOGIN_URL (origin HTTPS), FRONTEND_ORIGIN (origin publico exato) |
| Gateway | COGNITO_ISSUER/COGNITO_APP_CLIENT_ID iguais aos do frontend, CADASTRO_SERVICE_URL, INTERNAL_SERVICE_TOKEN; SANEAMENTO_SERVICE_URL se habilitar saneamento |
| Cadastro | CADASTRO_ESTADO_URI=s3://bucket/prefixo-privado-cadastro/estado.zip; CADASTRO_DATABASE_URL vazio; ANTHROPIC_API_KEY, INTERNAL_SERVICE_TOKEN; modelos CLASSIFICA/EXTRAI/ENRIQUECE; AWS_DEFAULT_REGION |
| Enriquecimento | CADASTRO_ENRIQUECE_AUDITORIA em prefixo S3 autorizado ou volume duravel; politica/fontes e allowlist conforme runbook do servico |

O client Cognito deve ser publico, sem segredo, com fluxo code e callbacks exatos
`<FRONTEND_ORIGIN>/auth/callback` e `<FRONTEND_ORIGIN>/auth/logout`. Grupo humano: User.
O gateway continua validando os tokens independentemente do frontend. Logout revoga o refresh;
um access token ja emitido pode valer ate expirar na verificacao JWT offline.

Para S3, construir Cadastro com `CADASTRO_S3_EXTRA=1` (ja definido no compose.runtime.yaml).
Task role precisa GetObject/PutObject no arquivo privado de estado e no prefixo de auditoria usado,
sem DeleteObject e sem escrita em arquivos_originais. Preservar bucket privado/versionado/criptografado.
Nao usar arquivos_originais, arquivos_sanitizados ou agent_logs para o arquivo de estado privado.
O arquivo interno nao substitui a vigente/intercambio do saneamento.

## Carga inicial e publicacao

1. Confirmar a conta/regiao, configuracoes e digests atuais antes de aplicar infraestrutura antiga:
   os cards #71/#78/#79/#88 registram entregas com fontes locais que nao estavam neste clone.
2. Importar o SQLite de seed do ETL para um destino de estado novo e privado (nao sobrescreve existente):
   `uv run --extra s3 cadastro-importar-csv --sqlite <materiais.sqlite>` com CADASTRO_ESTADO_URI configurada.
   Carregar NCM oficial com `cadastro-carregar-ncm --arquivo <ncm_AAAA-MM-DD.json>` no mesmo ambiente.
3. Um arquivo ja existente com outro formato e rejeitado; nao existe migracao automatica entre
   arquivos produzidos por implementacoes diferentes. Preservar o estado atual e conferir o formato.
4. Construir as imagens dessas revisoes e configurar HTTPS/frontend, rotas privadas, segredos,
   roles e armazenamento. O runtime local pode ser subido com `docker compose -f compose.runtime.yaml up --build`.
5. Conferir login real, gravacao/reinicio, concorrencia S3 e auditoria no ambiente de destino antes
   de liberar usuarios. O gateway deve ser o unico caminho ate os servicos privados.

## Evidencia e limites

Ultimas execucoes completas registradas: Cadastro CSV **311 passaram / 2 pagos omitidos**;
frontend **133 passaram** e build; gateway **17 passaram / fixture longa omitida**.
O novo caso de browser passou com PKCE/JWT assinado, busca real, logout e callback forjado;
o provedor OIDC desse teste e local, nao o Cognito da AWS. Houve pequenos ajustes posteriores e o
usuario pediu encerrar as validacoes; nao foi executada uma rodada final adicional.

Nao houve novo teste de escrita na AWS, login com pessoa real, IAM ou rollout nesta maquina.
Publicacao/consolidacao da vigente e novos_cadastros do saneamento continuam fora desta entrega.
Os workflows antigos de deploy nao devem ser disparados sem conferir compatibilidade com a
infraestrutura realmente implantada. Nao afirmar prontidao de producao apenas porque health e 200.
