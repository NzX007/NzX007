# plan.md

## 0) Status Atual (2026-05-24)

### Phase 1 — POC Core NFS-e (sem mocks)
- **CONCLUÍDA** com script único em `/app/tests/poc_nfse_core.py` e relatório em `/app/tests/poc_nfse_core_report.json`.
- Resultado POC (ambiente sem credenciais): `PASS=2`, `FAIL=0`, `BLOCKED=6`.
- Evidências reais obtidas:
  - DNS e TLS OK para endpoints fiscais.
  - WSDL WebISS alcançável e operação `GerarNfse` detectada.
- Bloqueios esperados (sem credenciais/endpoints oficiais configurados):
  - Login municipal real (Petrolina/Juazeiro)
  - Certificado A1 real para testes mTLS/assinatura
  - Emissão Juazeiro em homologação
  - Consulta real de parâmetros municipais no Emissor Nacional via endpoint autenticado.

### Phase 2 — V1 App (FARM: React + FastAPI + MongoDB)
- **CONCLUÍDA**: aplicação completa implementada (base operável) com:
  - Backend modular: `/app/backend/models.py`, `/app/backend/security_utils.py`, `/app/backend/nfse_providers.py`, `/app/backend/server.py`
  - Frontend completo: `/app/frontend/src/App.js`, `/app/frontend/src/api.js`, `/app/frontend/src/index.css`, `/app/frontend/src/App.css`
  - Design system gerado: `/app/design_guidelines.md`
- Funcionalidades entregues:
  - Multiempresa + cadastros (empresas, clientes, serviços)
  - Configuração NFS-e por provedor (Petrolina/PE, Juazeiro/BA WebISS, Emissor Nacional)
  - Upload seguro de certificado A1 (armazenamento criptografado no backend)
  - Botões de teste por provedor + retorno padronizado com `correlationId`
  - Auditoria de eventos (payload redigido, sem vazamento de segredos)
- Testes:
  - `testing_agent_v3` executado e **100% dos fluxos críticos aprovados**.
  - Relatórios: `/app/test_reports/iteration_1.json` e regressão `/app/test_reports/iteration_2.json`.

### Pendências / Dependências externas para avançar
- A **emissão real** (homologação/produção) depende de:
  - Credenciais municipais reais (login/senha) e permissões/inscrições
  - Certificado A1 válido (arquivo .pfx + senha) por empresa
  - Endpoints oficiais atualizados (prefeitura / Emissor Nacional) e variáveis de ambiente configuradas
  - **Validação fiscal** (município/serviço/regime) com contador/responsável fiscal.

---

## 1) Objectives

1) **Manter a entrega no ambiente atual (FARM)** e evoluir para um **módulo NFS-e multiemissor “pronto para uso real”**, preparando migração 1:1 para **Next.js 15 + Supabase** posteriormente.

2) Implementar **sistema único de NFS-e** onde o usuário escolhe **município/emissor** e o sistema:
- seleciona automaticamente o **provider** correto
- aplica o **auth mode** correto (LOGIN/SENHA, CERTIFICADO, CERT+LOGIN)
- usa o **endpoint/WSDL** correto por ambiente
- aplica o **fluxo fiscal** correto.

3) Implementar **configuração segura** de emissores e credenciais, com:
- criptografia de credenciais e certificado A1
- upload/validação de A1
- logs fiscais detalhados sem vazar segredos
- armazenamento de XML envio/retorno
- trilha de auditoria.

4) Implementar **emissão em homologação antes de produção**, com trava:
- produção **bloqueada** até homologação validada (decisão do usuário)
- liberar produção apenas com perfil/fluxo administrativo (fase seguinte)

---

## 2) Implementation Steps

### Phase 1 — Core NFS-e POC (isolated, no mocks; fix-until-works)
**Goal:** validar rotinas reais de teste exigidas por provedor/município.

✅ Concluído:
1) Web research + playbook de integração (por município)
- Petrolina/PE (portal municipal)
- Juazeiro/BA (WebISS) — WSDL homologação alcançável
- Emissor Nacional — doc base e necessidade de endpoint real de parâmetros

✅ Concluído:
2) Script único POC executável
- Implementado em `/app/tests/poc_nfse_core.py`
- Saída estruturada em `/app/tests/poc_nfse_core_report.json`

✅ Concluído:
3) Normalização do resultado
- Padronização de status `PASS|FAIL|BLOCKED` e `correlationId` aplicada.

✅ Concluído:
4) Segurança mínima no POC
- Sem logs com segredos; mensagens acionáveis.

✅ Concluído:
5) Gate de saída
- Evidências registradas + bloqueios formalizados.

**User stories (Phase 1)**
✅ Todas cobertas via script POC.

---

### Phase 2 — V1 App Development (build around proven core; no auth initially)
**Goal:** app funcional para configuração e testes de integração NFS-e + cadastros essenciais.

✅ Concluído:
1) Backend (FastAPI)
- Cadastros: empresas, clientes, serviços
- Configuração NFS-e por provedor
- Upload de certificado A1 (criptografado)
- Endpoints de teste por provedor com auditoria

✅ Concluído:
2) Frontend (React)
- AppShell responsivo
- Páginas: Dashboard, Empresas, Clientes, Serviços, Configuração NFS-e, Auditoria
- UI por provedor com botões exigidos

✅ Concluído:
3) Dados (MongoDB)
- Collections: `companies`, `customers`, `services`, `nfse_provider_configs`, `certificates`, `audit_logs`

✅ Concluído:
4) Migração futura (Next.js+Supabase)
- Mantida separação lógica por módulos e contratos.

✅ Concluído:
5) Testes E2E
- Aprovados (iteration_1 e iteration_2).

**User stories (Phase 2)**
✅ Todas atendidas.

---

### Phase 3 — Sprint “NFS-e multiemissor pronto para uso real” (NOVA, prioritária)
**Goal:** elevar V1 para um módulo fiscal multiemissor completo (configuração segura → registry/providers → emissão homologação → histórico/XML/logs), mantendo FARM e preparando migração 1:1 para Next.js+Supabase.

> Observação crítica: **NUNCA chamar provedor fiscal do frontend**. Toda integração fiscal deve ocorrer no backend.

#### 3.1) UI e fluxo de configuração (primeiro)
1) Criar a página **/configuracoes/nfse** (UI “cards por provedor”)
- Card Emissor Nacional
  - Ambiente: Produção Restrita/Produção
  - Upload A1 + senha
  - Botões: **Testar certificado**, **Consultar parâmetros municipais**
  - Status + último teste
- Card Petrolina/PE
  - Login municipal + senha municipal
  - Endpoint/WSDL produção (conforme env)
  - Botão: **Testar conexão Petrolina**
  - Status + último teste
  - Certificado A1 **opcional**
- Card Juazeiro/BA
  - Upload A1 + senha
  - Login WebISS + senha
  - Endpoint/WSDL homolog e produção
  - Botões: **Testar certificado**, **Testar login WebISS**, **Testar emissão em homologação**
  - Status + último teste

2) Cadastro de credenciais reais (sem expor segredos)
- Regras:
  - nunca persistir senha em texto puro
  - nunca reexibir senha após salvar (somente “atualizar/remover”)
  - logar **mudança de credencial** sem armazenar valor
  - criptografar tudo com chave de ambiente (AES-256 “like”: envelope/fernet/KMS; dependendo do runtime)

3) Estado operacional sem credenciais
- Para qualquer ação fiscal sem credencial necessária: retornar **BLOCKED** com `nextSteps`.

#### 3.2) Camada fiscal (providers + registry + rotas internas)
1) Implementar estrutura-alvo (em TypeScript na futura migração) e equivalência 1:1 em FARM
- Estrutura conceitual:
  - `NfseProvider` interface comum
  - `NfseAuthMode` enum: `LOGIN_SENHA | CERTIFICADO_DIGITAL | CERTIFICADO_E_LOGIN_SENHA | GOVBR_MANUAL`
  - Providers:
    - `NFSE_NACIONAL`
    - `PETROLINA_EL`
    - `JUAZEIRO_WEBISS`
  - Registry:
    - Seleção por `modo` (NACIONAL/MUNICIPAL) + `codigoMunicipio`

2) Criar rotas internas do sistema (backend)
- `POST /api/fiscal/nfse/emitir`
- `GET  /api/fiscal/nfse/[id]/consultar`
- `POST /api/fiscal/nfse/[id]/cancelar`
- `POST /api/fiscal/nfse/[id]/substituir` (quando aplicável)
- `GET  /api/fiscal/nfse/parametros-municipais`
- `POST /api/fiscal/nfse/testar-conexao`
- `POST /api/fiscal/nfse/testar-certificado`
- `POST /api/fiscal/nfse/testar-login`

3) Comportamento obrigatório das rotas
- Validar sessão do usuário (hoje sem auth; preparar RBAC)
- Validar perfil ADMIN/OPERADOR (planejar para quando Auth entrar)
- Validar payload com Zod-equivalente (no backend atual: Pydantic; mapear 1:1)
- Buscar empresa emitente
- Buscar configuração municipal
- Buscar certificado A1 quando necessário
- Descriptografar segredos somente no backend
- Selecionar provider correto
- Gerar XML fiscal
- Assinar XML quando necessário
- Transmitir para provedor correto
- Salvar XML envio + XML retorno
- Salvar endpoint/soapAction/provider
- Atualizar status interno
- Retornar erro fiscal amigável + correlationId.

#### 3.3) Emissão (homologação → depois produção)
1) Criar página **/emissao/nfse/nova** (tela única)
- Campos exigidos (tomador, serviço, valores, ISS, retenções, RPS, etc.)
- Seleção:
  - Modo emissão: NACIONAL ou MUNICIPAL
  - Município (Petrolina/PE, Juazeiro/BA)
  - Provider exibido automaticamente
- Tela de **revisão pré-emissão** com:
  - prestador/tomador
  - município/provider
  - ambiente
  - endpoint previsto
  - aviso fiscal obrigatório.

2) Trava de produção (regra do usuário)
- Produção **não será liberada** nesta sprint.
- Implementar “guardrails”:
  - se ambiente=produção e não homologação validada: bloquear e retornar mensagem.

3) Implementar emissão homologação (primeiro)
- Juazeiro/WebISS homologação: `GerarNfse` e/ou `RecepcionarLoteRpsSincrono`
- Emissor Nacional: DPS XML + assinatura + submissão (conforme endpoints)
- Petrolina: emissão real somente quando documentação/fluxo do WSDL + auth estiverem confirmados

#### 3.4) Persistência: notas, XMLs, logs e histórico
1) Criar/ajustar modelo de dados (no ambiente atual Mongo) e manter blueprint 1:1 para Supabase/Postgres
- Status comuns:
  - `RASCUNHO | VALIDANDO | PENDENTE_ENVIO | ENVIADA | AUTORIZADA | REJEITADA | CANCELADA | ERRO | PROCESSANDO`

2) Implementar armazenamento
- XML envio/retorno:
  - No FARM: armazenamento seguro (Mongo ou storage) com redaction em logs
  - Preparar migração:
    - Supabase Storage privado para XML/PDF
    - Postgres para metadados

3) Logs fiscais detalhados
- Persistir:
  - endpoint, soapAction, requestXml/responseXml (com controle de acesso)
  - requestJson/responseJson (nacional)
  - statusHttp, codigoRetorno, mensagemRetorno
  - sucesso/erroTecnico

#### 3.5) Seed, .env.example e documentação
1) Seed de configurações municipais (Petrolina 2611101, Juazeiro 2918407)
2) `.env.example` completo com URLs/WSDLs e chaves
3) Aviso fiscal fixo na UI:
- “Esta emissão depende da configuração fiscal correta… valide com contador…”

**User stories (Phase 3)**
1) Como admin, quero cadastrar credenciais por provedor sem expor senhas/certificados.
2) Como operador, quero testar certificado/login/conexão e receber status + correlationId.
3) Como operador, quero emitir NFS-e em homologação via tela única com revisão.
4) Como gestor, quero histórico de notas e baixar XML de envio/retorno.
5) Como auditor, quero logs fiscais detalhados sem vazamento de segredos.

---

### Phase 4 — Migração para Next.js 15 + Supabase (planejada)
**Goal:** migração 1:1 (sem retrabalho funcional), quando projeto Supabase estiver disponível.

1) Portar camada fiscal para `src/lib/fiscal/nfse/` em TypeScript
2) Implementar RLS + Auth (ADMIN/OPERADOR)
3) Persistência em Postgres + Storage privado
4) Rotas internas via Route Handlers/Server Actions

---

## 3) Next Actions

1) Implementar Phase 3 na ordem solicitada:
- (1) `/configuracoes/nfse` + credenciais seguras + testes
- (2) providers + registry + rotas internas
- (3) `/emissao/nfse/nova` + revisão + logs + XMLs + histórico

2) Receber credenciais reais via UI (homologação primeiro):
- Petrolina: login/senha municipal
- Juazeiro: login/senha WebISS + A1 (.pfx) + senha
- Emissor Nacional: A1 (.pfx) + senha (ou modo manual com login/senha apenas para portal)

3) Confirmar com contador:
- parâmetros ISS/serviço/LC116/códigos municipais
- regras de cancelamento/substituição por município

4) Após homologação validada, criar fase específica para **liberação de produção** (ADMIN + confirmação textual + auditoria de ativação).

---

## 4) Success Criteria

- Phase 1: POC sem mocks comprova conectividade e readiness técnica.
- Phase 2: UI/Backend para configuração e testes com auditoria e correlationId (feito).
- Phase 3: módulo multiemissor pronto para uso real:
  - credenciais seguras por provedor
  - registry automático e rotas internas
  - emissão em homologação (com XMLs/logs/histórico)
  - produção bloqueada até homologação validada
  - erros fiscais amigáveis.
- Phase 4: migração 1:1 para Next.js+Supabase com RLS/Auth/Storage privado sem retrabalho funcional.