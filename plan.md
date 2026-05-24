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
- **CONCLUÍDA**: aplicação completa implementada com:
  - Backend modular: `/app/backend/models.py`, `/app/backend/security_utils.py`, `/app/backend/nfse_providers.py`, `/app/backend/server.py`
  - Frontend completo: `/app/frontend/src/App.js`, `/app/frontend/src/api.js`, `/app/frontend/src/index.css`, `/app/frontend/src/App.css`
  - Design system gerado: `/app/design_guidelines.md`
- Funcionalidades entregues:
  - Multiempresa + cadastros (empresas, clientes, serviços)
  - Configuração NFS-e por provedor (Petrolina/PE, Juazeiro/BA WebISS, Emissor Nacional)
  - Upload seguro de certificado A1 (armazenamento criptografado no backend)
  - Botões de teste exigidos por provedor + retorno padronizado com `correlationId`
  - Auditoria de eventos (payload redigido, sem vazamento de segredos)
- Testes:
  - `testing_agent_v3` executado e **100% dos fluxos críticos aprovados**.
  - Relatório: `/app/test_reports/iteration_1.json`

### Pendências / Dependências externas para avançar
- Emissão real (homologação/produção) depende de:
  - Credenciais municipais (login/senha) e eventuais permissões/inscrições
  - Certificado A1 válido (arquivo + senha) para cada empresa emissora
  - Endpoints oficiais atualizados (prefeitura / Emissor Nacional) e variáveis de ambiente configuradas
  - Validação de regras municipais/tributárias com contador/responsável fiscal.

---

## 1) Objectives

1) **Consolidar V1 em produção** para operação de configuração e diagnóstico NFS-e:
- Multiempresa
- Cadastros essenciais (empresa/cliente/serviço)
- Configuração por provedor
- Testes operacionais com `correlationId`
- Auditoria e rastreabilidade

2) **Ativar integrações com credenciais reais** (homologação e produção) de forma segura:
- Fluxo de onboarding de certificado A1
- Validações de conectividade/autenticação
- Parametrização municipal (quando disponível)

3) **Evoluir para emissão real NFS-e** (Juazeiro/WebISS e, quando aplicável, Emissor Nacional e Petrolina):
- Rascunho → validação → emissão → consulta → exportação
- Cancelamento/substituição conforme regras municipais

4) Preparar **autenticação multiusuário** (RBAC) e hardening operacional.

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
- Padronização de status `PASS|FAIL|BLOCKED` e `correlationId` aplicada na V1.

✅ Concluído:
4) Segurança mínima no POC
- Sem logs com segredos; mensagens acionáveis.

✅ Concluído:
5) Gate de saída
- Evidências registradas + bloqueios formalizados para avanço com credenciais.

**User stories (Phase 1)**
✅ Todas cobertas via script POC + evidência de conectividade.

---

### Phase 2 — V1 App Development (build around proven core; no auth initially)
**Goal:** app funcional para configuração e testes de integração NFS-e + cadastros essenciais.

✅ Concluído:
1) Backend (FastAPI)
- Cadastros: empresas, clientes, serviços
- Configuração NFS-e por provedor
- Upload de certificado A1 (criptografado)
- Endpoints de teste por provedor com auditoria:
  - Petrolina: `POST /api/nfse/petrolina/test-connection`
  - Juazeiro: `POST /api/nfse/juazeiro/test-certificate`, `POST /api/nfse/juazeiro/test-webiss-login`, `POST /api/nfse/juazeiro/test-homolog-issue`
  - Emissor Nacional: `POST /api/nfse/nacional/test-certificate`, `GET /api/nfse/nacional/municipal-params?city=...&environment=...`
- Auditoria: `GET /api/audit-logs?company_id=...`

✅ Concluído:
2) Frontend (React)
- AppShell responsivo (Sidebar + Topbar; Sheet no mobile)
- Páginas:
  - Dashboard (KPIs + eventos recentes)
  - Empresas
  - Clientes
  - Serviços
  - Configuração NFS-e (Tabs por provedor)
  - Auditoria
- UI por provedor conforme solicitado:
  - Petrolina/PE: login, senha, **Testar conexão**
  - Juazeiro/BA: upload A1, senha A1, login, senha, **Testar certificado**, **Testar login WebISS**, **Testar emissão em homologação**
  - Emissor Nacional: upload A1, senha A1, ambiente **Produção Restrita/Produção**, **Testar certificado**, **Consultar parâmetros municipais**
- Resultado de teste com:
  - Status `PASS|FAIL|BLOCKED`
  - `correlationId` copiável
  - details exibidos (sem segredos)

✅ Concluído:
3) Dados (MongoDB)
- Collections em uso:
  - `companies`, `customers`, `services`
  - `nfse_provider_configs`, `certificates`, `audit_logs`

✅ Concluído:
4) Migração futura (Next.js+Supabase)
- Mantida separação lógica por módulos e contratos estáveis de payload/resposta.

✅ Concluído:
5) Testes E2E
- Executado `testing_agent_v3` com 100% de aprovação dos fluxos críticos.

**User stories (Phase 2)**
✅ Todas atendidas:
1) Cadastro e seleção de empresa + seleção de provedor
2) Botões de teste com feedback claro + correlationId
3) Upload A1 e validação sem vazamento de dados
4) Histórico de auditoria por empresa/provedor
5) Consulta de parâmetros municipais (em estado BLOCKED até configurar endpoint oficial)

---

### Phase 3 — Ativação com credenciais reais + Emissão NFS-e (próxima)
**Goal:** sair do modo “diagnóstico/configuração” para emissão real e lifecycle completo.

1) Onboarding operacional (por empresa)
- Checklist de credenciais por provedor:
  - Petrolina/PE: login/senha municipal + confirmar endpoint/fluxo real do portal/API
  - Juazeiro/BA: certificado A1 + senha + login/senha WebISS + validar homologação
  - Emissor Nacional: certificado A1 + senha + definir URLs oficiais por ambiente + endpoint real de parâmetros

2) Implementar emissão real NFS-e (mínimo viável)
- Rascunho (RPS/serviço) → validação → emissão → consulta status
- Armazenamento do retorno (XML/JSON conforme provedor) e protocolo
- Download/visualização do documento (quando aplicável)

3) Eventos fiscais adicionais (dependem do município/provedor)
- Cancelamento
- Substituição
- Consulta por período/chave

4) Hardening
- Rate limit por empresa
- Timeouts, retries, circuit breaker por provedor
- Job de expiração de certificado A1 + alertas

5) Compliance e orientação fiscal
- Regras municipais/ISS variam por município e devem ser validadas com contador.
- Campos IBS/CBS (reforma tributária) podem se tornar mandatórios por cronograma.

**User stories (Phase 3)**
1) Emitir NFS-e real a partir de um serviço cadastrado e obter número/protocolo
2) Consultar/reprocessar emissões com erro
3) Exportar XML/retorno e evidências para contabilidade
4) Cancelar/substituir NFS-e conforme regra municipal
5) Alertar expiração de certificado e falhas recorrentes

---

### Phase 4 — Autenticação/Autorização e expansão
1) Autenticação multiusuário
- Perfis (admin/operador/leitura)
- Restrições para operações de produção

2) Expansão fiscal (futuro)
- NF-e/NFC-e/CT-e/MDF-e via provedor dedicado
- Regras tributárias completas (CST/CSOSN/CFOP etc.)

---

## 3) Next Actions

1) Receber credenciais reais (homologação primeiro) por provedor:
- Petrolina: login/senha municipal + confirmar endpoint/forma de autenticação
- Juazeiro: login/senha + certificado A1 (.pfx) + senha (homologação)
- Emissor Nacional: certificado A1 + definir URLs oficiais/endpoint municipal params

2) Configurar variáveis de ambiente necessárias para endpoints oficiais (especialmente Emissor Nacional params).

3) Implementar emissão real NFS-e (Juazeiro/WebISS primeiro, por ter WSDL homologação acessível) e validar com contador.

4) Adicionar autenticação multiusuário (após aprovação) e controles de acesso.

---

## 4) Success Criteria

- Phase 1: scripts POC executam contra serviços reais e retornam diagnóstico acionável sem vazamento.
- Phase 2: UI completa permite configurar por empresa e executar botões de teste; auditoria registra todas as tentativas com `correlationId`.
- Phase 3: emissão real NFS-e funcionando em homologação e depois produção, com lifecycle (consulta/cancelamento/substituição quando suportado) e armazenamento de evidências.
- Phase 4: multiusuário com RBAC e trilha de auditoria completa, pronto para expansão fiscal.