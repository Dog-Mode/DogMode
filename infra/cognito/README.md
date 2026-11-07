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

## Frontend — F7 (Todo)

- Definir as URLs reais de callback/logout e as origens CORS do frontend.
- Inspecionar/aplicar a atualização que cria o client de navegador e seu domínio; não há URLs fictícias.
- Implementar login por código/PKCE, state, nonce, refresh e logout no frontend.
- Cadastrar as pessoas reais com o fluxo de verificação/MFA e atribuição administrativa do grupo User.
- Verificar o fluxo completo no navegador, incluindo erros, expiração, refresh, logout e CORS.

Por decisão do usuário, estas etapas pertencem ao card **[F7] Integrate frontend authentication with
Cognito**, em **Todo** no [DogMode Kanban](https://github.com/orgs/Dog-Mode/projects/2), para depois.
F5 cobre somente Cognito e autenticação no backend. A entrega dos serviços está nos PRs
[gateway#5](https://github.com/Dog-Mode/gateway-service/pull/5) e
[cadastro#17](https://github.com/Dog-Mode/cadastro-service/pull/17), ambos mergeados.
O card F5 reúne os links da entrega e os resultados da verificação.

## Limites do backend

A validação JWT offline aceita tokens já emitidos até a expiração, mesmo após remoção do grupo/logout.
O client planejado limita access tokens a 15 minutos, com mais 30 segundos de tolerância no gateway;
se revogação imediata for necessária, será preciso um mecanismo adicional. O cooldown de atualização
das chaves pode atrasar o reconhecimento de uma chave nova por até 30 segundos.
O encaminhamento de traceparent recebido funciona; sua geração quando ausente segue como melhoria
de observabilidade fora do escopo de autenticação.

Fluxo (etapas do navegador pendentes):

```mermaid
flowchart LR
    B[Navegador] -->|Código OAuth + PKCE| L[Hosted UI / app client]
    L --> P[User pool Cognito]
    B -->|Access token| G[Gateway: validação JWT]
    G -.->|Chaves públicas| P
```

Diagrama editável: [cognito-bootstrap.drawio](../../docs/diagrams/cognito-bootstrap.drawio).

Referências: [CloudFormation UserPool](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-cognito-userpool.html),
[app client](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-cognito-userpoolclient.html),
[PKCE e OAuth](https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-settings-client-apps.html).
