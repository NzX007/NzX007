# plan.md

## 0) Status Atual (2026-05-24)
- **Phase 1 (POC Core NFS-e): EXECUTADA PARCIALMENTE** com script único em `/app/tests/poc_nfse_core.py` e relatório em `/app/tests/poc_nfse_core_report.json`.
- Resultado POC: `PASS=2`, `FAIL=0`, `BLOCKED=6`.
- Evidências reais obtidas: DNS e TLS para endpoints fiscais, WSDL WebISS alcançável e operação `GerarNfse` detectada.
- Bloqueios atuais (sem credenciais): login municipal Petrolina, validação A1 real, login WebISS real, emissão homolog Juazeiro, consulta parâmetros municipais no Emissor Nacional com endpoint autenticado.
- Próximo passo imediato: seguir para Phase 2 com app completa (cadastros + configuração/testes NFS-e + auditoria) preparada para plugar credenciais sem retrabalho.

## 1) Objectives
- Provar (POC, sem mocks) o **core fiscal NFS-e**: conectividade/autenticação/assinatura e rotas de teste por provedor **municipal direto** (Petrolina/PE, Juazeiro/BA/WebISS) e **Emissor Nacional**.
- Entregar V1 (FARM: React + FastAPI + MongoDB) com **multiempresa**, cadastros essenciais e módulo NFS-e com trilha de auditoria, pronto para plugar credenciais/certificados com segurança.
- Manter arquitetura com **camada de integração** desacoplada para migração futura para Next.js+Supabase sem retrabalho funcional.

## 2) Implementation Steps

### Phase 1 — Core NFS-e POC (isolated, no mocks; fix-until-works)
**Goal:** validar que conseguimos executar rotinas reais de teste exigidas por cada provedor/município.

1) Web research + playbook de integração (por município)
- Levantar documentação/fluxo real de: Petrolina/PE (portal), Juazeiro/BA (WebISS), Emissor Nacional (Gov.br/NFS-e Nacional) e mapear: endpoints, SOAP/REST, autenticação, formatos, exigências de homologação.
- Produzir “Integration Playbook” (1 página por provedor) com: passos, pré-requisitos, erros comuns, payload mínimo, como validar sucesso.

2) POC scripts (Python) executáveis localmente/CI
- `poc_petrolina_test_connection.py`: login/sessão e verificação de acesso (sem certificado), com timeouts/retries e saída padronizada.
- `poc_juazeiro_test_cert.py`: carregar A1, validar cadeia/expiração e assinar payload de teste.
- `poc_juazeiro_test_webiss_login.py`: validar login portal/API WebISS.
- `poc_juazeiro_test_homolog_issue.py`: emissão mínima em homologação (se houver endpoint), capturar protocolo/retorno.
- `poc_emissor_nacional_test_cert.py`: validar A1.
- `poc_emissor_nacional_query_municipal_params.py`: consultar parâmetros municipais (município/serviço/alíquotas quando disponível).

3) Wrapper de integração (proto) reaproveitável no backend
- Criar interfaces: `NfseProvider` + implementações `PetrolinaProvider`, `JuazeiroWebISSProvider`, `EmissorNacionalProvider`.
- Normalizar respostas: `{ ok, provider, action, raw, parsed, correlationId }`.

4) Segurança mínima já no POC
- Inputs via env/arquivo local ignorado no git; **não logar** senha/cert; mascaramento; logs só com `correlationId`.

5) Gate de saída da Phase 1
- Só avançar quando cada script cumprir o “definition of done”: retorna sucesso/erro explicado, reproduzível, com evidência (log/redacted output) e doc de configuração.

**User stories (Phase 1)**
1. Como dev fiscal, quero rodar um script de “Testar conexão Petrolina” para confirmar que o login municipal funciona antes de integrar na UI.
2. Como dev fiscal, quero validar um certificado A1 localmente para garantir que expiração/senha estão corretas antes de tentar emissão.
3. Como dev fiscal, quero testar o login WebISS de Juazeiro e receber mensagem de erro acionável quando falhar.
4. Como dev fiscal, quero emitir uma NFS-e mínima em homologação (quando disponível) para provar o core end-to-end.
5. Como dev fiscal, quero consultar parâmetros municipais no Emissor Nacional para saber quais campos/configurações serão exigidos.

---

### Phase 2 — V1 App Development (build around proven core; no auth initially)
**Goal:** app funcional para configuração e testes de integração NFS-e + cadastros essenciais.

1) Backend (FastAPI)
- Módulos: `companies`, `customers`, `services`, `nfse_configs`, `nfse_tests`, `audit_logs`.
- Endpoints por provedor:
  - Petrolina: `POST /nfse/petrolina/test-connection`
  - Juazeiro: `POST /nfse/juazeiro/test-certificate`, `POST /nfse/juazeiro/test-webiss-login`, `POST /nfse/juazeiro/test-homolog-issue`
  - Emissor Nacional: `POST /nfse/nacional/test-certificate`, `GET /nfse/nacional/municipal-params?city=...`
- Storage seguro:
  - Certificado A1 armazenado criptografado (envelope key via env) ou apenas em memória/arquivo temporário (modo MVP) + opção “não persistir”.
  - Senhas nunca persistidas por padrão (apenas para teste imediato) — se persistir, usar segredo por empresa com rotação.
- Auditoria: `audit_logs` com `who/when/company/provider/action/status/correlationId` + payload redigido.

2) Frontend (React)
- Tela “Empresas” (multiempresa) e “Configuração NFS-e” por empresa.
- Forms específicos por provedor (exatamente como solicitado):
  - Petrolina/PE: Login municipal, Senha municipal, botão **Testar conexão**.
  - Juazeiro/BA: Upload A1, Senha cert, Login municipal, Senha municipal, botões **Testar certificado**, **Testar login WebISS**, **Testar emissão em homologação**.
  - Emissor Nacional: Upload A1, Senha cert, seletor ambiente **Produção Restrita/Produção**, botões **Testar certificado**, **Consultar parâmetros municipais**.
- UX: estados loading/success/error; exibir `correlationId`; mensagens sem vazar segredos; aviso “validação por contador/legislação municipal”.

3) Dados (MongoDB)
- Collections: `companies`, `customers`, `services`, `nfse_provider_configs`, `audit_logs`.
- Índices: `companyId`, `provider`, `createdAt`.

4) Migração futura (Next.js+Supabase)
- Isolar camada `providers/` (sem dependência de framework).
- Contratos OpenAPI estáveis + DTOs tipados para portar frontend/back.

5) Testes (1 rodada E2E)
- Testar fluxo completo: criar empresa → configurar provedor → rodar botões de teste → registrar auditoria → revisar logs.

**User stories (Phase 2)**
1. Como operador fiscal, quero cadastrar uma empresa e selecionar o provedor NFS-e (Petrolina/Juazeiro/Emissor Nacional) para configurar a emissão.
2. Como operador fiscal, quero testar conexão/login e ver um resultado claro (sucesso/erro) com protocolo/correlationId.
3. Como operador fiscal, quero enviar um certificado A1 e validar se a senha está correta sem expor o arquivo/senha em logs.
4. Como gestor, quero ver um histórico de testes (auditoria) por empresa e por provedor para rastreabilidade.
5. Como operador, quero consultar parâmetros municipais no Emissor Nacional para completar a configuração sem “tentativa e erro”.

---

### Phase 3 — Add features (after V1 stable; then test again)
1) Emissão NFS-e “de verdade” (não só testes)
- Rascunho → validação → emissão → consulta situação → download XML/representação → cancelamento/substituição (se suportado) com trilha de auditoria.

2) Cadastros/ERP mínimo para alimentar NFS-e
- Serviços com CNAE/LC116 (quando aplicável), clientes com endereço, e “lançamentos” de serviços prestados.

3) Hardening & Ops
- Rate limit por empresa, circuit breaker por provedor, filas (se necessário), healthchecks, melhores logs.

4) Autenticação/Autorização (pedir aprovação antes)
- Multiusuário, perfis (admin/operador/leitura), isolamento por empresa.

**User stories (Phase 3)**
1. Como operador fiscal, quero emitir uma NFS-e a partir de um lançamento de serviço e obter número/protocolo e status.
2. Como operador fiscal, quero consultar e reprocessar uma emissão pendente/erro com rastreabilidade.
3. Como gestor, quero exportar XML e comprovantes gerados para auditoria interna/contabilidade.
4. Como admin, quero configurar permissões por usuário para reduzir risco operacional.
5. Como operador, quero cancelar/substituir uma NFS-e conforme regras do município e registrar motivo.

---

### Phase 4+ — Expand (requested)
- Adicionar NF-e/NFC-e/CT-e/MDF-e via provedor dedicado (quando houver decisão), e regras tributárias completas (CST/CSOSN/CFOP etc.).

## 3) Next Actions
1) Executar web research e produzir playbooks (Petrolina, Juazeiro/WebISS, Emissor Nacional).
2) Implementar e rodar scripts Python da Phase 1; registrar evidências e ajustar até passar.
3) Com POC estável: construir endpoints FastAPI + telas React com botões de teste e auditoria.
4) Rodar 1 rodada E2E na V1 e corrigir.
5) Solicitar credenciais reais (quando disponíveis) para ativar emissão/homologação/produção.

## 4) Success Criteria
- Phase 1: todos os scripts POC executam contra os serviços reais e retornam sucesso/erro acionável sem vazamento de segredos.
- Phase 2: UI permite configurar por empresa e executar todos os botões de teste exigidos; auditoria registra cada tentativa com correlationId.
- Sistema é multiempresa, modular (providers isolados) e pronto para migração futura.
- Testes E2E passam para o fluxo principal (configurar → testar → auditar).