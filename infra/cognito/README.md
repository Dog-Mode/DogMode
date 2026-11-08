# Autenticação com Cognito

Configuração CloudFormation para o ambiente de desenvolvimento. O perfil AWS local é `dogmode`;
a região escolhida é `us-east-1`. Sempre confira a identidade antes de executar comandos de alteração:

```bash
aws sts get-caller-identity --profile dogmode
aws configure get region --profile dogmode
```

Não versionar credenciais, usuários ou saídas específicas da conta. A fonte de verdade dos recursos
implantados é o stack `dogmode-dev-cognito`, consultável pelo CLI.

## Recursos

`template.json` cria um user pool Lite com login por e-mail, nomes sem distinção de maiúsculas,
contas criadas somente por administrador, recuperação por e-mail verificado e MFA opcional por
aplicativo autenticador. A senha exige 12 caracteres, maiúsculas, minúsculas, números e símbolos.
Cria o grupo `User`, único papel humano (cadastrista), com associação controlada por administrador.
Não cria usuários permanentes, SMS, identity pool ou permissões IAM.

O pool tem proteção contra exclusão e políticas `Retain` na exclusão/substituição do stack.
Antes de atualizar atributos de login ou schema, inspecione o change set: substituir um pool não
migra seus usuários. Excluir o stack mantém o pool e pode deixar recursos cobrados fora do stack.

## Primeiro deploy

Sem frontend, mantenha `CallbackUrl` e `LogoutUrl` vazios. O change set inicial deve adicionar
`UserPool` e o grupo `User`, sem app client nem domínio de login:

```bash
aws cloudformation validate-template --template-body file://infra/cognito/template.json --profile dogmode
aws cloudformation create-change-set --stack-name dogmode-dev-cognito --change-set-name bootstrap-user-pool --change-set-type CREATE --template-body file://infra/cognito/template.json --profile dogmode
aws cloudformation describe-change-set --stack-name dogmode-dev-cognito --change-set-name bootstrap-user-pool --profile dogmode
aws cloudformation execute-change-set --stack-name dogmode-dev-cognito --change-set-name bootstrap-user-pool --profile dogmode
aws cloudformation describe-stacks --stack-name dogmode-dev-cognito --profile dogmode --query 'Stacks[0].{Status:StackStatus,Outputs:Outputs}'
```

Execute somente depois que o change set estiver `CREATE_COMPLETE` e as alterações tiverem sido
inspecionadas. Para um stack existente use um novo change set `UPDATE`, preservando os parâmetros
em uso; não execute o comando `CREATE` novamente. Não há workflow de deploy neste repo ainda.

## Quando o frontend existir

Forneça as duas URLs exatas nos parâmetros de um change set de atualização. URLs implantadas usam
HTTPS; HTTP em localhost serve somente para desenvolvimento. Apenas uma URL preenchida é rejeitada.
As URLs vazias não são exemplos a substituir silenciosamente por um domínio fictício. A condição
dos recursos exige ambas as URLs; criar um change set não comprova a execução das regras de validação.

Com as duas URLs, o template adiciona um app client público sem segredo e um domínio Cognito com
hosted UI clássico, compatível com Lite. Somente o fluxo OAuth de código está habilitado; o frontend
deve implementar PKCE S256, `state` e `nonce`. A configuração do pool não implementa nem garante
essas verificações no cliente. Tokens de acesso/ID duram 15 minutos; o refresh token dura um dia.
O client permite atualizar somente o atributo `email`; papéis não são editáveis pelo usuário.

As saídas `UserPoolId`, `Issuer` e `JwksUrl` identificam o pool. `BrowserClientId` e `LoginBaseUrl`
só aparecem depois que o frontend for configurado. O gateway valida assinatura, emissor,
expiração, tipo e destinatário apropriado dos tokens; os serviços mantêm suas autorizações.
O gateway exige o grupo assinado `User` e encaminha seu papel interno `cadastrista`; Cadastro rejeita
o antigo papel `solicitante`. A identidade técnica `servico` permanece exclusiva dos serviços.
Contrato atual: [`contracts/identity.md`](../../contracts/identity.md).

## Verificação

Após o deploy, compare as configurações usando `describe-user-pool` e `list-groups`, consulte os
outputs do stack e confira o documento OIDC/JWKS. O teste vivo
`services/gateway-service/scripts/verify_cognito.py` usa um client não OAuth e um usuário sintético
temporários, sem envio de e-mail, e remove ambos ao final. Ele verifica Cognito → gateway → Cadastro
sem precisar de URLs do frontend. Não cria nem altera materiais.

## Frontend — F7 (autenticação verificada)

O frontend implementa código/PKCE com oidc-client-ts, nonce explícito, callback de uso único,
refresh compartilhado, sessões por aba e logout. `/auth/callback` e `/auth/logout` são páginas reais.
As chamadas usam proxies de mesma origem do Next.js; não há abertura de CORS no gateway.

Na verificação de 2026-11-08, o stack recebeu somente `BrowserClient` e `LoginDomain`, preservando
pool/grupo/usuários. Os primeiros callbacks usaram localhost:3000 para verificar a aplicação local. No deploy público
autorizado em seguida, foram substituídos por `/auth/callback` e `/auth/logout` na origem HTTPS
real do frontend ECS. As páginas foram verificadas antes da troca. Os callbacks locais não estão
mais autorizados neste client.
Leia IDs/domínio nas saídas do stack; não copie valores específicos da conta para o repositório.

| Saída/configuração | Frontend | Gateway |
|---|---|---|
| `Issuer` | `COGNITO_ISSUER` | `COGNITO_ISSUER` |
| `BrowserClientId` | `COGNITO_CLIENT_ID` | `COGNITO_APP_CLIENT_ID` |
| `LoginBaseUrl` | `COGNITO_LOGIN_URL` | não usa |
| Origem exata da aplicação | `FRONTEND_PUBLIC_URL` | não usa |

No Compose, `COGNITO_APP_CLIENT_ID` alimenta ambos os nomes de client ID. O template ECS do frontend
recebe `CognitoIssuer`, `CognitoClientId`, `CognitoLoginUrl`, `FrontendPublicUrl`; o gateway recebe
os dois primeiros. Todos vazios mantêm o login desabilitado; configuração parcial é rejeitada.
As configurações Cognito do frontend e gateway estão aplicadas nos respectivos stacks ECS.
Deploys normais de imagem preservam todos esses parâmetros com `UsePreviousValue`.

Verificação realizada:
- 143 testes unitários frontend, typecheck, lint e build; três testes Chromium com OAuth simulado.
- Navegador Chromium com Cognito real: primeiro login e troca obrigatória da senha temporária,
  callback, refresh real e frontend → gateway → Saneamento com 200.
- Conta sem grupo `User`: login aceito pelo Cognito e 403 no gateway. Anônimo: 401.
- Logout real: sessão local apagada, refresh revogado e rejeitado pelo Cognito.
- Conta sintética e credenciais de teste removidas. Convite real enviado ao endereço autorizado pelo
  responsável, com grupo User. Ele confirmou o login; AWS confirmou conta CONFIRMED/enabled e
  associação User. O atributo email_verified permanece ausente.

O card [F7/#71](https://github.com/Dog-Mode/DogMode/issues/71) está Done por instrução do responsável,
após verificação da autenticação. Inscrição TOTP real, código inválido rejeitado, código válido aceito e
desafio MFA na hosted UI pública passaram com conta descartável. Login/PKCE, reload, refresh, logout,
revogação e callback forjado também passaram. Conta/client temporários e credenciais foram removidos;
nenhum convite foi enviado e nenhuma preferência MFA da conta real foi alterada.

A configuração mantém criação somente por administrador, verificação de e-mail e recuperação apenas
por e-mail verificado. A API rejeitou a tentativa de um usuário marcar o próprio email_verified.
O e-mail da conta real continua sem confirmação; essa é uma ação do titular antes da recuperação de
senha por e-mail. Não marcar e-mail como verificado sem verificação real. A integração dos serviços
no ambiente público permanece em #78; o proxy retorna503 enquanto o backend não estiver configurado.
Os checkpoints de source ainda aguardam publicação/PR/merge; Done registra a entrega verificada
conforme a instrução explícita do responsável, sem afirmar que esses PRs já foram mergeados.
F5 cobre somente Cognito e autenticação no backend. A entrega dos serviços está nos PRs
[gateway#5](https://github.com/Dog-Mode/gateway-service/pull/5) e
[cadastro#17](https://github.com/Dog-Mode/cadastro-service/pull/17), ambos mergeados.
O card F5 reúne os links da entrega e os resultados da verificação.

## Deploy público verificado

Por solicitação explícita do usuário, a imagem de produção do frontend foi publicada e implantada
pelo CLI/CloudFormation. Origem: saída `FrontendUrl` de `dogmode-dev-frontend-runtime`. Revisão
`bc3bd4642589761ead627551953e08c95b7b352b`; digest
`sha256:8620037282f65ae075024acc95ff585cad27067b6e5c2720acba212973324cce`.

Os change sets revisados modificaram somente FrontendService; TaskDefinition/Service do gateway;
e URLs do BrowserClient. Nenhum pool, usuário existente, regra IAM, subnet ou security group foi
substituído/alterado. Os três stacks terminaram UPDATE_COMPLETE. O frontend tem um target ALB
saudável; o gateway tem um container saudável; ambos têm uma task e nenhuma pendente.

Chromium na URL HTTPS real verificou login/PKCE, callback sem query residual, recarga, refresh,
logout, revogação e rejeição de callback não solicitado. Conta sintética removida. As chamadas de
domínio continuam retornando 503 explícito porque GATEWAY_URL ainda não está configurado no frontend
público; Cadastro mantém mock. A integração completa e sua persistência pertencem a #78.
A entrada HTTP do gateway permanece restrita ao operador e não foi acessível desta máquina; a
verificação de saúde veio do ECS, sem abrir acesso nem enviar tokens por HTTP público.

## Limites do backend

Logout limpa a sessão da aba atual e o cookie Cognito; outras abas têm sessões próprias.
A validação JWT offline aceita tokens já emitidos até a expiração, mesmo após remoção do grupo/logout.
O client limita access tokens a 15 minutos, com mais 30 segundos de tolerância no gateway;
se revogação imediata for necessária, será preciso um mecanismo adicional. O cooldown de atualização
das chaves pode atrasar o reconhecimento de uma chave nova por até 30 segundos.
O encaminhamento de traceparent recebido funciona; sua geração quando ausente segue como melhoria
de observabilidade fora do escopo de autenticação.

Fluxo implementado e verificado localmente:

```mermaid
flowchart LR
    B[Navegador] -->|Código OAuth + PKCE| L[Hosted UI / app client]
    L --> P[User pool Cognito]
    B -->|Access token| F[Proxy Next.js de mesma origem]
    F -->|Access token| G[Gateway: validação JWT]
    G -.->|Chaves públicas| P
```

Diagrama editável: [cognito-bootstrap.drawio](../../docs/diagramas/cognito-bootstrap.drawio).

Referências: [CloudFormation UserPool](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-cognito-userpool.html),
[app client](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-cognito-userpoolclient.html),
[PKCE e OAuth](https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-settings-client-apps.html).
