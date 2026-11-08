# Identidade entre gateway e Cadastro

Decisão do usuário: existe um único papel humano, **User**, com as capacidades de cadastrista.
`solicitante` não é mais papel de autenticação. Autoria original de pedidos, colunas existentes e
modos de evidência como `informado_pelo_solicitante` continuam registrando proveniência, sem migração.

## Navegador → gateway

O cliente envia `Authorization: Bearer <access-token>` do Cognito. O gateway aceita somente tokens
RS256 do emissor e app client configurados, com assinatura, expiração, `iat`, `token_use=access`,
`client_id` e `sub` válidos. Tokens com `aud` de resource binding não são suportados nesta etapa.
O grupo assinado `cognito:groups` deve conter `User`. O grupo é atribuído apenas por administrador;
o app client não pode editar papéis. Token válido sem `User` resulta em 403.

Todos os caminhos exceto `/health` passam pela autenticação; sem configuração a resposta é 503,
sem token válido é 401. `GET /health` continua público e não consulta Cognito, banco ou outros serviços.
O gateway descarta `X-User-Id`, `X-User-Role`, `X-Service-Name` e `X-Internal-Token` recebidos do cliente.

## Gateway → Cadastro

Em `/v1/*`, o gateway usa somente a origem definida em `CADASTRO_SERVICE_URL`, com timeout total de
30 segundos, limite de entrada de 1 MiB e de resposta de 2 MiB. Não segue redirecionamentos.

| Header | Origem confiável |
|---|---|
| `X-User-Id` | `sub` do token verificado |
| `X-User-Role` | `cadastrista`, valor interno do único papel humano User |
| `X-Internal-Token` | segredo de ambiente compartilhado com Cadastro |

Não encaminha Authorization, cookies, Host ou credenciais do chamador. Encaminha apenas Content-Type,
Accept, Idempotency-Key e traceparent quando presentes, além da identidade verificada. Somente
Content-Type e Content-Disposition passam da resposta do serviço; a resposta usa Cache-Control no-store.
Geração de traceparent quando ausente e CORS com as origens reais do frontend ainda estão pendentes.

Cadastro valida o token interno antes da identidade e continua aplicando autorização, validações,
aprovações e autoria nas operações. User pode criar pedidos, consultar/revisar pedidos e materiais,
operar filas e executar gravações aprovadas. Respostas de esclarecimento exigem o autor original
do pedido; outro User não pode se passar por essa pessoa.

## Chamadas técnicas

`servico` permanece uma identidade técnica separada. No outbox de Cadastro, o chamador precisa do
token interno e de `X-Service-Name: worker-service`. Um token humano com grupo `User` não concede
esse papel; `/v1/eventos` e seus descendentes são bloqueados no gateway e protegidos em Cadastro.
Os serviços devem permanecer inacessíveis diretamente pelo navegador na rede de implantação.

## Chaves e revogação

JWKS é obtido apenas do emissor configurado, por HTTPS, com resposta limitada a 64 KiB, timeout de
3 segundos, cache de uma hora e cooldown de refresh de 30 segundos. Uma chave nova pode aguardar
até o cooldown acabar; falha de atualização nunca permite usar cache vencido. Detalhes de exceções
e tokens não são retornados nem registrados pelo código de autenticação.

A verificação JWT offline não detecta revogação/logout imediatamente. O app client emite
access tokens de 15 minutos; o token pode continuar aceito até expirar (mais 30 segundos de tolerância).
Logout/refresh no frontend e a necessidade de revogação imediata devem ser verificados na integração.

## Integração Saneamento

O mesmo grupo User e a mesma identidade interna `cadastrista` protegem Saneamento. O frontend usa
GATEWAY_URL para as duas APIs. O gateway encaminha `/saneamento/api/*` para `/api/*` no serviço,
limitado às rotas de upload, execução, consulta, eventos e quatro arquivos de saída. Ele substitui
X-Internal-Token, X-User-Id e X-User-Role pelos valores confiáveis. Saneamento verifica token e papel
antes de processar qualquer rota, exceto GET /health. Não recebe bearer token ou cookies do navegador.
O espaço de trabalho é compartilhado entre analistas User; não há isolamento multiempresa.
Downloads do frontend usam o mesmo provedor de access token das demais operações.

## Sessão no navegador (F7)

O frontend usa autorização por código + PKCE S256 e nonce explícito; state é consumido uma vez.
Callback remove code/state da URL antes da troca. Access/ID/refresh tokens ficam em sessionStorage
por aba, nunca em localStorage; armazenamento corrompido ou refresh recusado encerra a sessão.
O frontend envia apenas o access token aos seus proxies de mesma origem; eles o encaminham ao
gateway. Claims de perfil no navegador não autorizam operações. O gateway valida cada chamada.

Logout revoga o refresh token quando possível, limpa a sessão local inclusive em falha de rede e
encerra o cookie de login pelo endpoint Cognito. Tokens de acesso já emitidos continuam sujeitos
ao limite de expiração offline acima. Não existe atualização de papéis pelo frontend.
Verificação real local e limites de implantação: [Cognito](../infra/cognito/README.md).
