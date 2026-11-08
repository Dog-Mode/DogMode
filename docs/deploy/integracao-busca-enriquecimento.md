# Busca/enriquecimento: integracao e prontidao de deploy

**Historico da auditoria inicial.** Depois deste levantamento, o usuario autorizou implementar o
login e a persistencia CSV/S3 neste checkout. O estado atual e o repasse de deploy estao em
[`REPASSE-MATHEUS.md`](REPASSE-MATHEUS.md); as lacunas de codigo listadas abaixo nao representam mais
o estado da branch. A verificacao real de AWS continua pendente.

Base: DogMode `origin/main` `56c9ebc`, com as integracoes preservadas em
`feat/integracao_deploy`. Esta branch contem a main; nao substitui nem reverte as mudancas do time.
Frontend, Cadastro e gateway estao em branches de mesmo nome. Seus gitlinks so podem entrar no pai
depois do merge de cada servico em main, conforme `rules/managing-git.md`.

## O que esta integrado neste checkout

- Cadastro executa busca de exemplos/RAG, busca de materiais e enriquecimento nativos quando
  `BUSCA_SERVICE_URL` esta vazio. Similaridade recupera candidatos; regras decidem identidade.
- O agente usa Claude com limites, fontes verificadas e auditoria encadeada compativel com saneamento.
  Valores enriquecidos continuam propostos ate validacao humana.
- O frontend em modo `api` envia texto livre, mostra evidencias/comparacao, preserva o pedido nas
  respostas e exige revisao explicita antes de gravar. Confirma o material por leitura do backend.
- Compose executa frontend, gateway, Cadastro e PostgreSQL local, sem worker ou auth-service.
  PostgreSQL e token interno nao sao expostos ao navegador.
- S3 e uma fonte de leitura opcional para a busca; nao substitui a persistencia PostgreSQL desta
  revisao. Nao ha publicacao de novos cadastros nem promocao/consolidacao da vigente nesta integracao.

## Fontes do time que ainda precisam chegar ao repositorio

Consultados em 2026-11-08. Sao registros de verificacao do time, nao verificacoes AWS desta maquina.
Como verificacao independente de superficie publica, o origin HTTPS registrado em #71 respondeu 200
em `/health` e `/api/auth/config`; este ultimo expoe os campos publicos issuer/clientId/loginUrl/appOrigin.
Nenhum token, identidade ou segredo foi usado. Isso confirma a diferenca entre frontend implantado e
fonte de main; nao prova login nem chamadas de dominio autenticadas nesta retomada.

| Entrega registrada | Evidencia | Disponibilidade neste clone |
|---|---|---|
| Login Cognito publico/PKCE, refresh e logout | [DogMode#71](https://github.com/Dog-Mode/DogMode/issues/71), frontend `bc3bd46`/`e068cf6` | Card diz que nao houve push; commits nao estao em main nem nos objetos locais |
| Hospedagem Next.js em ECS Express e CI/CD | [DogMode#88](https://github.com/Dog-Mode/DogMode/issues/88), pai `bc49795` | Main ainda tem a infraestrutura Amplify antiga; nao representa o ambiente registrado no card |
| Bucket privado/versionado e verificacoes reais | [DogMode#79](https://github.com/Dog-Mode/DogMode/issues/79), pai `d34c93a` | Card registra checkpoints locais sem push; `infra/s3` nao esta nesta main |
| Persistencia CSV transacional no S3 | [cadastro-service#20](https://github.com/Dog-Mode/cadastro-service/issues/20), `f158b83`..`625271b` | Commits ausentes; nosso `Settings` ainda exige `CADASTRO_DATABASE_URL` |
| Entradas reais, Secrets Manager e proposta de Fargate integrado | [DogMode#78](https://github.com/Dog-Mode/DogMode/issues/78) | Card registra testes e template ainda nao aplicado; rollout continua pendente |

Nao publicar esta revisao sobre o ambiente descrito nesses cards sem integrar primeiro as fontes.
Criar um banco de materiais no RDS para contornar a ausencia contrariaria a decisao registrada de S3.

## Revisao de riscos para deploy

| Severidade | Falha concreta | Evidencia no checkout | Acao necessaria |
|---|---|---|---|
| Bloqueador | Interface recebe 401 porque nao obtem access token | `services/frontend/src/lib/auth/sessao.ts`, `obterToken()` retorna null | Trazer o login do #71; manter o fornecedor compartilhado de token usado pelas novas portas |
| Bloqueador | Cadastro nao inicia com a configuracao S3 do time | `services/cadastro-service/src/cadastro/settings.py` exige URL PostgreSQL | Trazer #20 e adaptar `busca/repositorio.py`, que usa pool/SQL, ao repositorio de leitura da persistencia acordada |
| Bloqueador | Workflow antigo publica configuracao incompatível ou usa infraestrutura obsoleta | `infra/frontend` e `infra/fargate` sao bootstraps; #78/#88 descrevem fontes mais novas nao publicadas | Integrar as fontes de infra/CI e preservar os parametros/digests/segredos em uso |
| Bloqueador | Busca S3 falha por nao existir vigente aprovada | `busca/s3.py` exige `vigente.json`, aprovador/data, execucao imutavel e hashes | Confirmar URIs reais e layout; uma proposta de saneamento nao e vigente aprovada. Deixar fonte opcional vazia ate o contrato estar atendido |
| Serio | Auditoria some no restart ou impede o agente de agir | `enriquecimento/auditoria.py`; Compose usa volume local | Em ECS, configurar prefixo S3 autorizado e extra `s3`, ou armazenamento persistente equivalente; validar a cadeia apos reinicio |
| Serio | Agente externo nao encontra fontes ou proposicao nao e aceita | `CADASTRO_ENRIQUECE_FONTES_PATH`, allowlist e proveniencia dos 15 reais | Disponibilizar politica e fontes somente leitura, configurar modelo autorizado e testar variante exata; nao liberar dominios por suposicao |
| Serio | Clone recursivo falha antes do build | `.gitmodules` ainda aponta worker-service e ML-service indisponiveis | Concluir limpeza rastreada em #91; nao remover pastas/dados locais como parte deste diagnostico |
| Serio | Operador publica imagem sem validar auth/persistencia novos juntos | Teste browser usa identidade assinada cfg(test) e PostgreSQL descartavel | Reexecutar com Cognito e persistencia S3 integrados, incluindo expiracao, reinicio e concorrencia |

A falha mais provavel seria usar a imagem PostgreSQL com os parametros S3 ja preparados pelo time.
O teste mais barato antes de qualquer rollout e subir a imagem integrada com a configuracao de teste
S3, criar/aprovar um material, reiniciar e confirmar leitura/idempotencia e auditoria. Somente health
200 ou um login valido nao prova esse fluxo.

O caminho viavel preserva o hosting/Cognito/bucket existentes: publicar as fontes faltantes, integrar
os adaptadores de busca com o novo store e executar o mesmo fluxo pelo browser. Nao requer criar um
auth-service nem refazer PDM/versionamento.

## Ordem para liberar o deploy

1. Responsaveis publicam as branches/checkpoints de #71/#79/#88/#20/#78. Comparar com os digests e
   parametros reais antes de considerar main a fonte do ambiente; preservar essas entregas no merge.
2. Integrar frontend/login, Cadastro/store S3 e busca/enriquecimento sem alterar os contratos HTTP.
   Revalidar os testes de igualdade, ausencia, atributo proposto, fonte, esclarecimento e aprovacao.
3. Confirmar o layout da vigente e publicacoes com saneamento. A API de cadastro continua dona da
   gravacao; S3 da busca e leitura. Fora do escopo: promover proposta de saneamento automaticamente.
4. No runtime, configurar modo `api`, origem privada do gateway, Cognito issuer/client, upstream
   Cadastro e segredo interno. Provedor/segredos ficam no Secrets Manager; frontend nao recebe chave
   Claude nem permissao AWS. Definir modelos, politica de fontes e prefixo de auditoria.
5. Revisar as permissoes do task role por prefixo e as rotas privadas, timeouts, memoria/CPU e workers.
   O card #78 registra pico de saneamento de ~1,6 GiB; nao usar o bootstrap gateway de 512 MiB para o
   conjunto. Jobs de saneamento duraveis e concorrencia sao gates daquele rollout, nao da busca isolada.
6. Testar imagem Linux/non-root, health e falha fechada; depois login real, busca, enriquecimento com
   fonte, aprovacao, leitura apos restart, conflito de escrita, refresh/logout e logs duraveis.
7. Fazer merge dos servicos, atualizar os gitlinks do pai para os commits mergeados e fixar digests.
   Inspecionar o plano de rollout/rollback com os parametros atuais. Aplicacao AWS e posterior a essa
   revisao; esta tarefa nao executa deploy nem altera IAM, bucket ou Cognito.

## Verificacao desta integracao

O procedimento reproduzivel esta em `services/frontend/docs/integracao-cadastro.md`.
Task de acompanhamento: [DogMode#94](https://github.com/Dog-Mode/DogMode/issues/94), In Progress.

| Verificacao nesta retomada | Resultado observado |
|---|---|
| Ancestralidade de `origin/main` no pai e nos tres servicos | Confirmada; branches antigas e backups mantidos |
| Cadastro `uv run pytest -q` com PostgreSQL 17 descartavel | 305 passaram, 2 testes pagos omitidos; um aviso antigo do pytest-asyncio |
| Frontend typecheck/lint/testes | 128 testes passaram em 9 arquivos; typecheck/lint passaram |
| Frontend `npm run build` | Build de producao passou tambem no host Node 24 |
| Gateway `cargo test --locked` | 16 passaram; fixture longa de browser omitida no padrao |
| Compose isolado: build e startup de frontend/gateway/Cadastro/PostgreSQL | Tres imagens Linux construidas; containers sem root; health 200 nos tres servicos |
| Falha fechada | Cadastro anonimo 401; proxy frontend 503 com gateway sem config Cognito |
| Volume local de auditoria | Usuario nao-root gravou arquivo; conteudo preservado apos reiniciar Cadastro |
| Browser contra a imagem Docker real do frontend | 7 cenarios passaram; teste pago Claude omitido |
| Superficie publica registrada no #71 | HTTPS health e config auth 200; sem login/token/mutacao |

Na suite browser, a imagem de producao do frontend foi configurada somente no override descartavel
para chamar o gateway Rust cfg(test) no host. O gateway executou verificacao JWT/JWKS/proxy reais,
com identidade efemera de teste; Cadastro, PostgreSQL, Rag-Tools, decisao, aprovacao, gravacao e
readback foram reais. Apenas o modelo foi um double deterministico. Nenhuma resposta HTTP foi
simulada. O teste incluiu reutilizacao, esclarecimento no mesmo pedido, cadastro aprovado e busca
posterior, valor enriquecido proposto com fonte, nao sei, retomada de conexao e viewport de celular.
Essa verificacao nao substitui o login Cognito nem o backend S3 do ambiente publicado.

Nao foi repetida chamada paga: a evidencia anterior com Claude consta no runbook dos servicos.
Nenhum `.env` real foi carregado nos testes padrao. Artefatos/identidades ficam em `.integration/`
ignorado, fora do contexto Docker; auditoria/dados locais do Cadastro tambem ficam fora do build.
Containers, redes e volumes descartaveis desta verificacao sao removidos ao fim; dados do usuario
e demais containers sao preservados. O teste nao executa publicacao de imagem nem workflow de deploy.

Sem credenciais AWS neste ambiente: nao foi possivel verificar recursos, parametros, digests ou
permissoes reais. Nao confundir as evidencias dos cards com uma nova verificacao da conta.
