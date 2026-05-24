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

### Phase 3 — Sprint “NFS-e multiemissor pronto para uso real”
- **CONCLUÍDA**: módulo multiemissor completo implementado no ambiente FARM, preparado para migração 1:1 para Next.js 15 + Supabase.

**Entregas principais (Phase 3):**
- **Camada fiscal multiemissor no backend**:
  - Providers: `NFSE_NACIONAL`, `PETROLINA_EL`, `JUAZEIRO_WEBISS`
  - Registry automático por `modo_emissao` (NACIONAL/MUNICIPAL) + `codigoMunicipio`
  - Serviço de domínio NFS-e: `/app/backend/fiscal/nfse/*`
- **Rotas internas do sistema (backend)**:
  - `POST /api/fiscal/nfse/emitir`
  - `GET  /api/fiscal/nfse/{id}/consultar`
  - `POST /api/fiscal/nfse/{id}/cancelar`
  - `POST /api/fiscal/nfse/{id}/substituir`
  - `GET  /api/fiscal/nfse/parametros-municipais`
  - `POST /api/fiscal/nfse/testar-conexao`
  - `POST /api/fiscal/nfse/testar-certificado`
  - `POST /api/fiscal/nfse/testar-login`
  - Downloads:
    - `GET /api/fiscal/nfse/{id}/xml-envio`
    - `GET /api/fiscal/nfse/{id}/xml-retorno`
- **Telas (frontend React)**:
  - `/configuracoes/nfse` (3 cards/tabs: Nacional, Petrolina, Juazeiro)
  - `/emissao/nfse/nova` com **revisão pré-emissão**
  - `/emissao/nfse/historico` com ações: consultar, cancelar, baixar XMLs e copiar erro técnico
  - `/auditoria` (logs fiscais colapsáveis)
- **Segurança (Phase 3):**
  - Criptografia **AES-256-GCM** com prefixo `v2:` para credenciais e certificados (backend)
  - Redaction de logs (sem vazamento de senha/certificado)
  - Rate limit simples em rotas fiscais
  - Guardrails de produção:
    - produção bloqueada por padrão
    - exige `homologacao_validada` + `producao_ativada`
    - ativação de produção exige ADMIN + confirmação textual: `CONFIRMO EMISSÃO EM PRODUÇÃO`
- **Seed + env**:
  - `.env.example` completo em `/app/.env.example`
  - Seed de configurações municipais em `/app/backend/seed_nfse_configs.py` (Petrolina 2611101, Juazeiro 2918407)

**Testes (Phase 3):**
- E2E completo: `/app/test_reports/iteration_3.json` (100% crítico OK)
- Regressão de segurança/criptografia: `/app/test_reports/iteration_4.json` (100% OK)

### Pendências / Dependências externas para avançar
- **Emissão real (homologação/produção) depende de fatores externos**:
  - Credenciais municipais reais (login/senha) e permissões/inscrições ativas
  - Certificado A1 válido (arquivo .pfx + senha) por empresa
  - Endpoints oficiais e parâmetros municipais do Emissor Nacional devidamente configurados (ex.: `NACIONAL_MUNICIPAL_PARAMS_ENDPOINT_*`)
  - Ajustes do layout XML (DPS/RPS/ABRASF) conforme manual oficial e variações municipais — **validar com contador/responsável fiscal**
  - Emissão em produção exige governança (responsável fiscal + procedimentos internos)

---

## 1) Objectives

1) **Manter a entrega no ambiente atual (FARM)** e evoluir para um módulo de NFS-e **multiemissor** pronto para operação real, mantendo a arquitetura preparada para migração 1:1 para **Next.js 15 + Supabase**.

2) Consolidar o conceito de **tela única** onde o usuário escolhe **modo (NACIONAL/MUNICIPAL)** e **município**, e o sistema:
- seleciona automaticamente o **provider** correto
- aplica o **auth mode** correto (`LOGIN_SENHA`, `CERTIFICADO_DIGITAL`, `CERTIFICADO_E_LOGIN_SENHA`, `GOVBR_MANUAL`)
- usa **endpoints/WSDL** corretos por ambiente
- aplica o fluxo fiscal correto.

3) Garantir **segurança fiscal** e rastreabilidade:
- criptografia forte para credenciais e certificados
- upload/validação de A1 no backend
- logs fiscais detalhados sem vazar dados sensíveis
- armazenamento de XML de envio e retorno
- trilha de auditoria.

4) Operação segura por ambiente:
- homologação primeiro
- **produção bloqueada por padrão**
- liberar produção apenas após **homologação validada** + ativação manual ADMIN com confirmação textual.

---

## 2) Implementation Steps

### Phase 1 — Core NFS-e POC (isolated, no mocks; fix-until-works)
**Goal:** validar rotinas reais de teste exigidas por provedor/município.

✅ Concluído:
1) Web research + playbook de integração (por município)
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

### Phase 3 — Sprint “NFS-e multiemissor pronto para uso real”
**Goal:** elevar V1 para um módulo multiemissor completo (configuração segura → registry/providers → emissão homologação → histórico/XML/logs), mantendo FARM e preparando migração 1:1 para Next.js+Supabase.

> Observação crítica: **NUNCA chamar provedor fiscal do frontend**. Toda integração fiscal deve ocorrer no backend.

✅ Concluído (com evidências em testes):

#### 3.1) UI e fluxo de configuração
1) Página **/configuracoes/nfse** (UI “cards por provedor”)
- Emissor Nacional:
  - Ambiente (Produção Restrita/Produção)
  - Upload A1 + senha
  - **Testar certificado**
  - **Consultar parâmetros municipais**
- Petrolina/PE:
  - Login municipal + senha municipal
  - Endpoint/WSDL
  - **Testar conexão Petrolina / Testar login**
  - Certificado A1 opcional
- Juazeiro/BA:
  - Upload A1 + senha
  - Login/senha WebISS
  - Endpoint/WSDL homolog e produção
  - **Testar certificado**, **Testar login WebISS**, **Testar emissão em homologação**

2) Cadastro de credenciais reais (sem expor segredos)
- Senhas/certificados são criptografados no backend
- Interface não reexibe senha após salvar
- Logs de alteração sem vazar valores

3) Estado operacional sem credenciais
- Retorno de `BLOCKED` com `nextSteps` quando faltar credencial/endpoint

#### 3.2) Camada fiscal (providers + registry + rotas internas)
1) Implementação de providers + registry
- `NFSE_NACIONAL`, `PETROLINA_EL`, `JUAZEIRO_WEBISS`
- `NfseAuthMode` e seleção automática por município/modo

2) Rotas internas do sistema (backend)
- Emitir/consultar/cancelar/substituir + testes + parâmetros

3) Persistência e rastreabilidade
- Notas em `nfse_notes`
- Logs fiscais em `fiscal_logs`
- XMLs armazenados e disponíveis para download

#### 3.3) Emissão (homologação → depois produção)
1) Página **/emissao/nfse/nova**
- Formulário completo
- **Revisão pré-emissão** com provider/ambiente/valores

2) Trava de produção
- Produção bloqueada por padrão
- Só libera via:
  - `/api/fiscal/nfse/homologacao/validar` (ADMIN)
  - `/api/fiscal/nfse/ativar-producao` com confirmação textual (ADMIN)

3) Emissão homologação
- Fluxo operacional implementado (sem mocks)
- Resultados reais dependem de credenciais oficiais e regras municipais

#### 3.4) Persistência: notas, XMLs, logs e histórico
- Status internos normalizados:
  - `RASCUNHO | VALIDANDO | PENDENTE_ENVIO | ENVIADA | AUTORIZADA | REJEITADA | CANCELADA | ERRO | PROCESSANDO`
- Tela de histórico com ações e downloads

#### 3.5) Seed, .env.example e documentação
- Seed municipal: Petrolina (2611101), Juazeiro (2918407)
- `.env.example` entregue
- Aviso fiscal fixo na UI

**User stories (Phase 3)**
✅ 1) Credenciais seguras por provedor
✅ 2) Testar certificado/login/conexão com status + correlationId
✅ 3) Emissão em homologação via tela única com revisão
✅ 4) Histórico + download XML envio/retorno
✅ 5) Logs fiscais detalhados sem vazamento

---

### Phase 4 — Migração para Next.js 15 + Supabase (planejada)
**Goal:** migração 1:1 (sem retrabalho funcional), quando projeto Supabase estiver disponível.

1) Portar camada fiscal para `src/lib/fiscal/nfse/` em TypeScript (já existe blueprint inicial no frontend)
2) Implementar Auth real (ADMIN/OPERADOR) + RLS
3) Persistência em Postgres + Storage privado (XML/PDF)
4) Rotas internas via Route Handlers/Server Actions
5) Rate limit robusto + auditoria de alterações (credenciais e produção)

---

## 3) Next Actions

1) **Ativação real em homologação** (operacional)
- Cadastrar credenciais reais via UI:
  - Petrolina: login/senha municipal (+ endpoint de login, se existir)
  - Juazeiro: A1 + senha + login/senha WebISS
  - Emissor Nacional: A1 + senha (+ endpoints oficiais de parâmetros)
- Rodar sequência recomendada:
  - Testar certificado → Testar login → Testar emissão homologação → Validar XML com contador

2) **Completar parâmetros municipais Emissor Nacional**
- Configurar `NACIONAL_MUNICIPAL_PARAMS_ENDPOINT_RESTRITA/PRODUCAO` com URLs oficiais
- Implementar cache (quando integrarmos endpoint oficial com autenticação real)

3) **Ajustar assinatura XML e leiautes oficiais** (dependente de documentação/município)
- Juazeiro/Petrolina: assinatura XMLDSig ABRASF conforme exigência do provedor
- Emissor Nacional: geração/assinatura de DPS conforme manual oficial

4) **Liberação de produção (fase controlada)**
- Somente após homologação validada pelo responsável fiscal
- Checklist operacional e auditoria

---

## 4) Success Criteria

- Phase 1: POC sem mocks comprova conectividade e readiness técnica.
- Phase 2: UI/Backend para configuração e testes com auditoria e correlationId.
- Phase 3: módulo multiemissor pronto para uso real:
  - credenciais seguras por provedor (AES-256-GCM)
  - registry automático e rotas internas
  - emissão homologação com revisão
  - histórico + downloads de XML
  - logs fiscais detalhados
  - produção bloqueada por padrão e governança de ativação
  - testes E2E e regressão aprovados (`iteration_3.json` e `iteration_4.json`).
- Phase 4: migração 1:1 para Next.js+Supabase com RLS/Auth/Storage privado sem retrabalho funcional.
