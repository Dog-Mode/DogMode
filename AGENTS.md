# Hackathon VX · Desafio 01 — Cadastro e saneamento de materiais

Briefing para agentes. Fontes, em `desafio/`:
`Hackathon VX · Desafio 01 — Dossiê do problema ….pdf` (40 p., a fonte mais detalhada),
`Hackathon_VX_Desafio01_Guia_Executivo.pdf` (7 p.) e `User Stories/*.png`. Se este arquivo e os PDFs
divergirem, vale o PDF.

## O problema

Empresas industriais (mineração, energia, petróleo, saneamento) mantêm dezenas a centenas de milhares de
itens MRO (peças, insumos, ferramentas, EPIs). O cadastro de materiais alimenta compras, estoque,
manutenção, recebimento e fiscal, e ninguém confia nele. A causa raiz é a **identidade de material não
confiável**: ninguém sabe, com evidência, se um item já existe, o que ele é e se pode ser usado.

Sintomas do briefing:

| Sintoma | Registro | Erro |
|---|---|---|
| Duplicidade | `10293847` VALVULA ESFERA 2POL INOX 316 ROSCA NPT · `20384756` VALV ESF 2" AISI 316 NPT · `10482213` VALVULA DE ESFERA DN 50 CORPO INOX 316 EXTREMIDADE NPT | Mesma válvula com 3 códigos |
| Atributo ausente | `17730415` PARAFUSO SEXTAVADO M12X50 ZINCADO | Sem classe de resistência (8.8? 10.9?) |
| Classificação errada | `24019866` PORCA SEXTAVADA M16 CLASSE 8 ZINCADA NCM 7318.15.00 | 7318.15 é parafuso; porca é 7318.16.00 |

Ciclo a quebrar: **a busca falha → pedem código novo → a base se fragmenta → a busca piora**.

## Entregáveis

1. **MVP funcional**, demonstrado na prática.
2. **Análise** de mercado e do problema.
3. **Pitch de 5 min**: 0:00–0:30 dor e usuário · 0:30–1:10 caso e impacto · 1:10–3:40 demo ·
   3:40–4:20 avaliação e limites · 4:20–5:00 comprador, diferencial e expansão.

Dados que o time recebe (**ainda não chegaram**): base de materiais fictícia com defeitos típicos (os
últimos 15 registros são produtos reais), pedidos de cadastro em formatos variados e o material do PDM.
Catálogos de fabricante, normas e a tabela NCM oficial são permitidos, **desde que a fonte de cada dado
fique registrada**. Até os dados chegarem, todo exemplo além do briefing é ilustrativo.

## Recorte do MVP

A solução tem três frentes. Elas não são paralelas nem independentes: **ENRIQUECIMENTO** é uma etapa
que roda dentro de CADASTRO e também dentro de SANEAMENTO.

| Frente | O que faz | Estado |
|---|---|---|
| **CADASTRO** | Recebe um pedido de material e decide se ele já existe, se é duplicata possível, se é item novo ou se falta informação | **Foco atual** |
| **SANEAMENTO** | Aplica o mesmo motor a uma amostra da base e gera **propostas** de saneamento (ex.: consolidar as 3 válvulas, sinalizar o NCM da porca) | Depois de CADASTRO |
| **ENRIQUECIMENTO** | Completa atributos faltantes a partir de fontes externas, sempre com a fonte registrada | Etapa usada pelas outras duas |

### CADASTRO — pipeline

Diagrama de referência: [`docs/diagramas/cadastro_pipeline.png`](docs/diagramas/cadastro_pipeline.png).
Especificação: `.claude/specs/cadastro_pipeline.md` (cópia idêntica em `.codex/specs/`). Onde o diagrama e
o restante deste briefing divergirem, vale o diagrama.

O **solicitante** envia o pedido por **portal**, **e-mail** ou **planilha**. Os três canais entram num
pipeline único, **disparado por código** (sequência fixa de etapas, não um agente que escolhe os próprios
passos):

| # | Etapa | Executor | O que faz |
|---|---|---|---|
| 1 | **CLASSIFICA** | IA | Identifica a classe PDM do item a partir do texto livre, ou devolve **SERVICO** ou **FORA_DO_PDM** (ver abaixo) |
| 2 | **SCHEMA PDM** | Código | Carrega do PDM o schema de atributos da família (obrigatórios e decisivos) |
| 3 | **BUSCA EXEMPLOS** | Busca no índice (RAG) | Recupera do índice da base registros da mesma família e os coloca no prompt como exemplos |
| 4 | **EXTRAI JSON** | IA | Converte o pedido num JSON preso ao schema PDM, preservando o texto original |
| 5 | **NORMALIZA** | Código | Aplica as regras determinísticas de normalização segura |
| 6 | **ENRIQUECE** | IA + fontes externas | **Só se faltar atributo obrigatório e houver fabricante + código (ou referência padronizada):** consulta as fontes em ordem e devolve **dado + fonte** (ver abaixo) |
| 7 | **BUSCA SIMILARES** | Busca semântica no índice | Recupera candidatos no índice vetorial da base (para FORA_DO_PDM, também nos pedidos em aberto) |
| 8 | **DECIDE** | Código | Compara pedido e candidatos atributo a atributo e escolhe uma das cinco saídas |

Saídas do DECIDE:

| Saída | Quando | Destino |
|---|---|---|
| **FALTA INFORMAÇÃO** | Falta atributo decisivo no pedido, há ambiguidade ou conflito | Volta ao solicitante com pergunta objetiva (laço **ITERA**) |
| **JÁ EXISTE** | Um único candidato coincide em todos os atributos decisivos, com evidência vinda do pedido ou da base (nenhum atributo decisivo em estado `proposto, aguardando validação`) | Volta ao solicitante com o código existente (laço **ITERA**), sem etapa humana |
| **POSSÍVEL DUPLICATA** | Há candidato próximo, mas a evidência não basta para afirmar igual nem diferente, **ou** a coincidência depende de atributo decisivo enriquecido (`proposto`) | **Cadastrista** (humana) decide e encaminha para **VALIDAÇÃO** |
| **ITEM NOVO** | Especificação suficiente, busca feita, nenhum candidato com os mesmos atributos decisivos | **VALIDAÇÃO** |
| **FORA DO PDM** | O CLASSIFICA devolveu FORA_DO_PDM | Fila "sem PDM" da **cadastrista**, com os similares encontrados |

#### CLASSIFICA: SERVICO e FORA_DO_PDM

Além das classes, o CLASSIFICA tem duas saídas. Nenhuma delas cria item automaticamente.

- **Classes guarda-chuva primeiro.** Antes de concluir "sem PDM", o CLASSIFICA considera **PDM110**
  (sobressalentes, aba `SUBSTANTIVOS_SOBRESSALENTES`) e **PDM050** (conexões, aba `SUBSTANTIVOS_CONEXOES`).
  O prompt recebe essas duas listas de substantivos junto com as 44 classes. Ex.: `bucha excentrico
  britador conico ... flsmidth 1626003064` → PDM110, com NCM pelo equipamento (8474.90.00).
- **SERVICO** (ex.: `licença de software de CAD por 12 meses`): não é cadastro de material. O pipeline
  para logo depois do CLASSIFICA, sem passar pelas outras etapas, e devolve ao solicitante pelo mesmo
  caminho de devolução das outras saídas, com registro.
- **FORA_DO_PDM** (ex.: cadeira, camisa polo, notebook, toner, café, galão de água, bebedouro, mesa):
  pula as etapas que dependem do schema (SCHEMA PDM, BUSCA EXEMPLOS, EXTRAI JSON, ENRIQUECE), normaliza
  o texto, roda a BUSCA SIMILARES **contra a base e contra os pedidos em aberto** (pedidos se repetem:
  notebook 4×, cadeira 4×) e vai para a fila "sem PDM" da cadastrista.
- **Na dúvida entre uma classe e FORA_DO_PDM, escolha FORA_DO_PDM.** Nunca force classe por proximidade.
- Na fila "sem PDM", a cadastrista cadastra com **padrão mínimo** (descrição normalizada, unidade, NCM),
  marcado **PDM PENDENTE**, ou devolve o pedido. O cadastro mínimo passa pela VALIDAÇÃO, com as regras de
  código restritas a esse padrão.
- **Contador por família FORA_DO_PDM:** ao atingir N pedidos da mesma família, o sistema sugere criar
  classe nova no PDM.

#### ENRIQUECE: gatilho, fontes e aceite

Dispara **só** se faltar atributo obrigatório **e** houver fabricante + código (ou referência
padronizada). Consulta as fontes nesta ordem e para quando preencher:

1. **Anexo do pedido** (ficha técnica, catálogo do fornecedor).
2. **PDM** (NCM e unidade da classe).
3. **A própria base:** outro registro da mesma referência com o atributo preenchido.
4. **Externas, por classe:**
   - Rolamentos: catálogos SKF, Schaeffler (FAG), NSK, NTN (sufixo → vedação/folga; medidas) e a norma
     ISO 15 (medidas pela referência).
   - Filtros: catálogos Fleetguard, Donaldson, Baldwin, Caterpillar, MANN, Parker/Hydac (fabricante,
     tipo, medidas, equivalências).
   - Fixadores: DIN 933/931, ISO 4017/4014 (medidas geométricas).
   - EPIs: consulta pública de CA do Ministério do Trabalho.
   - Sobressalentes: catálogo de fabricante de equipamento raramente é público; na prática, vira
     FALTA INFORMAÇÃO.
5. **Tabela NCM oficial (Siscomex):** só valida existência e vigência. Não escolhe NCM.

Aceite de dado externo (validação em código):
- Domínio na **allowlist** (fabricante, norma, distribuidor oficial). Marketplace e fórum são rejeitados.
- O **part number aparece exatamente** na página.
- O valor está dentro de **VALORES_PERMITIDOS** do PDM.
- Grava o rastreio por atributo: código, atributo, valor, fonte, método, status.
- **Norma não substitui o solicitante:** o que a norma não define (ex.: classe de resistência 8.8/10.9)
  volta como FALTA INFORMAÇÃO.

Restrição do desafio: **dado de catálogo só vale para os 15 últimos registros** (produtos reais). Nos
demais, fabricante e código são fictícios e coincidências não valem. Dedução por norma a partir de
referência padronizada vale para qualquer registro.

**Equivalência entre marcas:** registre o vínculo, nunca junte os códigos (regra 13 do PDM).

Depois da **VALIDAÇÃO**, o material é gravado no **DB + índice vetorial**. Esse índice é o **índice da
base** que alimenta a BUSCA EXEMPLOS e a BUSCA SIMILARES, então cada item aprovado melhora as próximas
buscas. Nada é gravado na base sem passar pela VALIDAÇÃO.

A **VALIDAÇÃO** tem duas camadas, nesta ordem:
1. **Regras de código:** atributos obrigatórios da família, formato da descrição, consistência família ×
   NCM e conversão de unidade só com fator cadastrado. Falha de regra é mostrada à cadastrista com o
   motivo; ela corrige com fonte ou devolve ao solicitante.
2. **Aprovação da cadastrista:** confirma ou rejeita cada valor `proposto, aguardando validação` (em
   especial os enriquecidos) e aprova a gravação. A aprovação preenche aprovador e data no registro de
   evidência de cada atributo; só então o valor passa a `confirmado`.

Um valor enriquecido só é resolvido na VALIDAÇÃO. Por isso o DECIDE nunca conclui **JÁ EXISTE** apoiado
em atributo decisivo `proposto`: o caso vai para POSSÍVEL DUPLICATA. Atributo enriquecido não decisivo
não bloqueia a decisão.

No laço **ITERA**, a resposta do solicitante volta ao início do pipeline como **complemento** do pedido
original, com o contexto preservado, e o solicitante pode responder "não sei". Toda saída, inclusive a
pergunta, fica registrada com decisão, evidências e responsável.

Construir: entrada do pedido pelos três canais, comparação lado a lado, indicação de lacunas, fonte por
atributo, registro e exportação da decisão.

**Fora do MVP:** executar consolidação no ERP · decidir NCM sem o fiscal · aprovar substituição entre
materiais diferentes · dimensionar estoque ou prever demanda. Extensão opcional: consulta de
disponibilidade com dados simulados, **identificados como simulados**.

### Exemplo de ponta a ponta

Pedido: `preciso de 10 parafuso sextavado m16 x 60 galvanizado 8.8 din 933 pra peneira`

| Trecho | Natureza | Destino |
|---|---|---|
| `10` | Quantidade | Requisição, **não** o cadastro |
| `parafuso sextavado` | Família | Escolhe o PDM |
| `m16 x 60` | Bitola, comprimento | Identificação |
| `8.8` | Classe de resistência | Identificação |
| `din 933` | Norma | Identificação; implica ROSCA: METRICA GROSSA (modo "inferido de norma") |
| `galvanizado` | Acabamento | Ambíguo (a fogo ou zincado?) → pergunta, se distinguir códigos na base |
| `pra peneira` | Aplicação | Contexto operacional, **não** identidade |

Formato de descrição sugerido (a confirmar com o PDM): nome do item + pares `ATRIBUTO: VALOR` separados
por `;`, maiúsculas, sem acento. Ex.: `VALVULA ESFERA; DIAMETRO NOMINAL: 2POL; CLASSE PRESSAO: 800#;
MATERIAL CORPO: ACO INOX FORJADO A182 F316`.

## Regras de domínio que o código não pode violar

**Identidade**
- Parecido, igual e substituível são três julgamentos diferentes. Similaridade de texto encontra
  candidatos e **não prova** identidade.
- Só a coincidência dos **atributos decisivos** do PDM confirma igualdade. Uma divergência em qualquer
  um deles separa. Um atributo **ausente não confirma nem nega**.
- Registro incompleto não serve de ponte: A (M12×50 8.8), B (M12×50 sem classe) e C (M12×50 10.9) **não**
  se juntam. B gera pergunta.
- Prefira precisão a cobertura. Juntar materiais diferentes é o erro mais caro (peça errada na
  aplicação, saldo e histórico corrompidos, difícil de desfazer). Nunca consolide sem confirmação humana.
- Substituição aprovada numa aplicação **não** torna dois materiais duplicados. Registre-a à parte, com
  condições.
- Diferenças por unidade industrial (ponto de reposição, localização) não são inconsistência.

**Detalhes técnicos que enganam a comparação**
- Sufixo identifica variante: SKF `6206-2RSH` (vedação) ≠ `6206-2Z` (placa), mesmas dimensões 30×62×16.
- DN é designação nominal. `2POL = 2" = DN 50` só vale por regra explícita do PDM, nunca por conversão.
- Rosca: NPT (60°) ≠ ISO 7/1 (55°). Material: A182 F316 (forjado) ≠ A351 CF8M (fundido).

**Normalização segura**
1. Preserve sempre o valor original.
2. Registre cada transformação e a regra que a justificou.
3. Use a forma normalizada para buscar e comparar, **nunca para sobrescrever**.
4. Hífens, barras e sufixos em referência de fabricante são significativos por padrão.

Armadilhas: `1,25` lido como 125 · `1/2` virando `12` · `00123` virando `123` · `6O06` (letra O) no lugar
de `6006` · `6206-2RSH` virando `6206` · descrição truncada sem aviso.

**Unidades:** unidade de compra ≠ unidade de estoque. 12 caixas × 10 = 120 un. "Caixa" não tem conteúdo
universal: só converta com fator **cadastrado e confirmado**.

**Estados de atributo** (nunca um campo vazio genérico): `confirmado` · `não informado` ·
`não encontrado` · `não se aplica` · `conflitante` · `proposto, aguardando validação`. Nada sem fonte vira
`confirmado`.

**Registro de evidência** (um por valor): fonte (documento/URL) · produto/variante que a fonte descreve ·
localização (página, tabela, linha, coluna) · versão/data · valor original e conversão aplicada · modo
(`extraído`, `inferido de norma`, `informado pelo solicitante`) · aprovador e data. A governança é **por
atributo**, não por registro. Catálogo de variante vizinha não prova nada.

**Autoridade por atributo:** dimensão, material e classe de pressão → fabricante · valores de norma →
a norma (ex. DIN 933) · grupo interno → empresa · substituição → engenharia · NCM → fiscal.

**NCM:** classifica para fins fiscais e não prova identidade. Três checagens: código inexistente na
tabela vigente (regra automática) · código válido incompatível com a família (ex.: família "porca" fora
de 7318.16 → alerta) · caracterização insuficiente (completar a especificação primeiro). O produto
sinaliza e propõe candidatos; quem decide é o fiscal.

**Consolidação:** o MVP gera uma **proposta** revisável: código mantido, códigos a bloquear ("usar
10293847"), evidências, descrição padronizada com estado de cada atributo, diferenças de unidade, vínculos
a tratar e aprovador/status. Não executa migração.

## Divisão de trabalho

| Quem | Faz |
|---|---|
| IA | Classifica a família, extrai o JSON do texto livre, enriquece a partir de fontes externas, redige pergunta, explica diferenças |
| Busca no índice | Recupera exemplos para o prompt (RAG) e candidatos similares (busca semântica) |
| Regras | Carrega o schema PDM, normaliza, decide a saída comparando atributos decisivos, conversão com fator cadastrado, obrigatoriedade por família, formato, consistência família × NCM |
| Pessoas | Cadastrista resolve possível duplicata e aprova na VALIDAÇÃO os valores propostos, consolidar códigos, aprovar substituição, alterar NCM, gravar atributo que muda a identidade |

Confiança declarada pelo modelo **não** é probabilidade calibrada. Caso inconclusivo é encaminhado, nunca
preenchido por suposição. Priorize a revisão humana por risco e benefício, para não criar um novo
gargalo.

## Usuários e User Stories

| Persona | História | Papel no produto | Critério de aceite |
|---|---|---|---|
| Rafael, técnico de manutenção | Achar a peça sem conhecer a linguagem do cadastro | Entrada do fluxo | Com evidência, encaminha com código existente. Sem ela, recebe orientação clara e pode responder "não sei" com o contexto preservado. O sistema não escolhe variante por suposição. |
| Camila, analista de cadastro (**usuária principal**) | Decidir sem refazer a investigação | Núcleo do MVP | Entende e revisa a recomendação. Campo sem evidência fica como desconhecido. Novo cadastro só com especificação suficiente e busca feita. Proposta editável, aprovável e exportável. |
| Bruno, engenheiro de manutenção | Parecer igual ≠ poder usar no mesmo lugar | Qualidade da decisão | O registro sem classe não une os outros dois. Substituição aprovada não vira duplicidade. Distingue mesmo item, item diferente e informação insuficiente. |
| Juliana, compradora | Cotar a mesma coisa com todos | Utilidade do resultado | Descrição padronizada com pendências explícitas, unidade de compra e de estoque separadas, referência de fabricante preservada. Caixa→unidade só com fator confirmado. |
| Fernanda, gerente de suprimentos | Onde corrigir e se está dando resultado | Patrocínio | Propostas por família, tipo de problema e evidência, sem consolidar no ERP. Histórico de sugerido, revisado, aprovado e rejeitado. Antes/depois com tamanho da amostra. Separa melhoria cadastral, oportunidade e benefício realizado. |

## Roteiro da demo

1. **Já existe:** `valv esf 2 aisi 316 npt` encontra o código existente.
2. **Falta informação:** parafuso sem classe gera pergunta, não devolução.
3. **Enriquecer:** `6206-2RSH` ganha Ø int. 30 mm e Ø ext. 62 mm do catálogo SKF, com fonte visível.
4. **Separar:** M12×50 sem classe não é unido a 8.8 nem a 10.9.
5. **Sanear:** o motor propõe consolidar as 3 válvulas e sinaliza o NCM da porca.

Mostre também um caso em que o sistema **não consegue concluir** e pede ajuda (**possível duplicata**
encaminhada à cadastrista).

## Avaliação

Monte o **gabarito antes** de ajustar a solução. Rotule cada par como `mesmo material`, `diferentes` ou
`informação insuficiente`. Inclua casos difíceis (duplicidade com escrita muito diferente, itens
distintos com escrita quase igual, registro incompleto, fonte conflitante, atributo recuperável, item
difícil de achar, correção que exige aprovação) e reserve parte deles para a avaliação final.

Métricas: precisão das sugestões (com tamanho da amostra) · cobertura de duplicidades conhecidas ·
**junções indevidas** (o erro mais grave) · enriquecimento correto e com fonte aplicável · completude por
família · tempo ativo, devoluções e carga de revisão.

No pitch, cada número diz em que estágio está: identificado → estimado → aprovado → executado →
realizado. Não conte o mesmo efeito duas vezes nem apresente economia simulada como observada. Reduzir
códigos não reduz estoque (3 códigos × 5 un. continuam sendo 15 un.).

## Pendências

Ainda sem resposta: tamanho da base e famílias predominantes · frequência de cada um dos 12 tipos de
defeito · famílias cobertas pelo PDM e atributos obrigatórios · formatos dos pedidos · se há unidades,
fatores, fábricas e saldos · quais dos 15 reais têm catálogo público · duplicidades conhecidas para o
gabarito · diferencial a defender no pitch. A aposta inicial são as famílias de alto risco: fixadores,
válvulas e rolamentos.

Do pipeline de CADASTRO: valor de N no contador FORA_DO_PDM · conteúdo da allowlist de domínios do
ENRIQUECE · serviço dono do pipeline e contratos M1 ↔ M3.

## Arquitetura: microserviços em submodules

Os serviços são divididos por **contexto de negócio**: cada um é dono de uma capacidade inteira, com as
regras e os dados dela. Nunca por etapa do fluxo nem por tecnologia, e não há "serviço de IA": o LLM é
detalhe de implementação do contexto que precisa dele. As regras entre serviços (banco por serviço,
contratos, comunicação, Compose) estão em `rules/architecture.md`.

Cada microserviço é um repositório próprio na org `Dog-Mode`, montado aqui como git submodule em
`services/<servico>/` (kebab-case, mesmo nome do repo). **Submodule é só para microserviço.** Este repo
raiz não tem código de microserviço. Ele guarda o harness, este briefing, o `.gitmodules`, os ponteiros
para os serviços, as ferramentas compartilhadas, os schemas que cruzam serviços (`contracts/`) e o
`compose.yaml` que sobe o sistema inteiro.

**Cada serviço tem um dono, e o dono escolhe linguagem, stack e convenções.** Os serviços não
compartilham padrão de código. Cada um documenta o seu no próprio `AGENTS.md` (seções Owner,
Responsibility, Stack, Commands, Conventions, Contracts e Data). Essas convenções valem acima das regras
de estilo e de stack do harness (`rules/coding-standards.md`, `rules/backend.md`, `rules/frontend.md`, o
checklist do `pr-review` e a skill `coding-standards`). Nunca valem acima das invariantes que
`rules/coding-standards.md` lista como não opcionais nem das regras de `rules/architecture.md`.
**O que é comum a todos são os contratos entre serviços.** Mudar um contrato exige acordo dos donos dos
dois lados.

Clone com `git clone --recurse-submodules https://github.com/Dog-Mode/DogMode.git`. As regras de git
estão em `rules/managing-git.md` (seção "Submodules") e o passo a passo na skill `managing-git`. Todo
serviço novo entra na tabela de serviços no mesmo commit que adiciona o submodule. A fonte de verdade de
dono e stack é o `AGENTS.md` do serviço; a tabela é só um índice e é atualizada no commit do pai que sobe
o ponteiro.

### Rodar o sistema

`docker compose up --build` no raiz sobe o gateway Actix em `http://127.0.0.1:8080`.
`GET /health` retorna `{"status":"ok"}` sem depender de Auth, worker ou banco. Para encerrar,
use `docker compose down`. A configuração do gateway está em `services/gateway-service/AGENTS.md`.
As variáveis do Compose estão em `.env.example`: `GATEWAY_PORT` define a porta publicada no host
(padrão `8080`) e `RUST_LOG` ajusta o log (padrão `info`). Se a porta estiver ocupada, use, por exemplo,
`GATEWAY_PORT=18080 docker compose up --build`.

O Compose atual contém apenas o gateway. Auth, worker e broker serão integrados quando houver
implementações e contratos acordados. Autenticação e encaminhamento de requisições ainda não estão
implementados. Cada serviço também deve subir sozinho, configurado por variáveis de ambiente.

### Serviços confirmados

| Serviço | Dono | Stack | Responsabilidade | Dados que só ele grava | Repo |
|---|---|---|---|---|---|
| `gateway-service` | Matheus | Rust · Actix Web · Cargo | API Gateway e comunicação entre microsserviços (M1); servidor e health implementados, integração com Auth/M3 pendente | Nenhum nesta etapa | [Dog-Mode/gateway-service](https://github.com/Dog-Mode/gateway-service) |

Submodule em `services/gateway-service/`. Dono, stack e estado da implementação estão documentados em
[`services/gateway-service/AGENTS.md`](services/gateway-service/AGENTS.md).

### Divisão de responsabilidades — decisão do time

Decisão confirmada em 2026-11-06. O time trabalha em duas duplas, com apoio mútuo dentro de cada turma.

| Turma | Pessoa | Módulo | Responsabilidade |
|---|---|---|---|
| Engenharia | Bolívia | M1 | API Gateway e comunicação entre microsserviços |
| Engenharia | Iran | M2 | Auth e CI/CD |
| IA | Miqueias | M3 | Agent de escrita (`POST`, `PUT`, `DELETE`), guardrails, tool de consulta ao banco de dados e trigger via API |
| IA | Yuri | M3 | Agent de leitura (`GET`), guardrails e RAG |

- **Engenharia:** Bolívia e Iran se ajudam em arquitetura e engenharia de software.
- **IA:** Miqueias e Yuri se ajudam no banco de dados e nos agents. A tool de consulta de Miqueias
  também atende à investigação necessária antes de uma operação de escrita.

Esta é a divisão aprovada de trabalho. Miqueias e Yuri estão ambos em M3; a decisão não estabelece
dois microsserviços separados para esses agents. Os limites dos serviços, a propriedade dos dados
e o mapeamento completo de módulos para repositórios ainda precisam ser definidos pelo time.

**Coordenação entre responsáveis:**
- **M1 ↔ M2:** Iran define a autenticação; Bolívia integra sua verificação no gateway. Cada serviço
  mantém as próprias verificações de autorização. O contrato de identidade é acordado pelos dois.
- **M1 ↔ M3:** acordar contratos de entrada e saída, acionamento dos agents e tratamento de falhas.
- **Dentro de M3:** alinhar leitura, escrita, guardrails, fontes do RAG e acesso aos dados. A divisão
  de trabalho não autoriza compartilhar bancos entre serviços nem executar alterações que exigem
  aprovação humana sem essa aprovação.

Permanecem em aberto: contratos HTTP e de eventos, fronteiras de persistência, importação das tabelas
do ETL, localização da normalização compartilhada, stacks de M2/M3 e responsabilidade pelo cliente web.
As regras de identidade, evidência, aprovação humana e limites do MVP continuam valendo integralmente.

### Ferramentas compartilhadas

Código que não é microserviço e que todo o time usa fica direto neste repo, numa pasta própria, sem
submodule e sem dono único: qualquer pessoa altera por PR. Cada ferramenta tem o seu `AGENTS.md` com
stack, comandos e convenções.

| Pasta | Stack | O que faz |
|---|---|---|
| `etl/` | Python 3.11 · uv · pandas + openpyxl · SQLite | Lê as 3 planilhas, normaliza e grava um SQLite (`data/processed/materiais.sqlite`) com log de cada transformação, classe PDM proposta e flags de defeito. É **carga inicial**: cada serviço importa para o próprio banco só as tabelas que são dele, e nenhum serviço lê o SQLite em runtime. As tabelas estão em `etl/AGENTS.md`; seus serviços importadores ainda serão definidos com M3. |

## Regras de trabalho

O harness vive em `.claude/` (Claude Code) e em `.codex/` (Codex), e os dois são idênticos. Ponto de
entrada de toda tarefa não trivial: `rules/pipeline.md`. Sempre valem `rules/general.md`,
`rules/architecture.md`, `rules/coding-standards.md` e `rules/managing-git.md`. Sob demanda:
`rules/backend.md` (código e testes), `rules/frontend.md` (UI), `rules/implementation.md` (feature nova)
e `rules/pr-review.md` (review). As skills estão em `skills/`.
