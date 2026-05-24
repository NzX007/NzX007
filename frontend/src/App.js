import { useCallback, useEffect, useMemo, useState } from "react";
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import { z } from "zod";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  Building2,
  ClipboardList,
  Copy,
  FileCheck2,
  LayoutDashboard,
  Menu,
  ReceiptText,
  ShieldCheck,
  Users,
  Wallet,
} from "lucide-react";
import { Toaster, toast } from "sonner";

import "@/App.css";
import { api, getApiErrorMessage } from "@/api";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { Textarea } from "@/components/ui/textarea";

const ROUTES = [
  { path: "/", label: "Dashboard", icon: LayoutDashboard },
  { path: "/empresas", label: "Empresas", icon: Building2 },
  { path: "/clientes", label: "Clientes", icon: Users },
  { path: "/servicos", label: "Serviços", icon: Wallet },
  { path: "/configuracoes/nfse", label: "Configurações NFS-e", icon: FileCheck2 },
  { path: "/emissao/nfse/nova", label: "Nova Emissão", icon: ReceiptText },
  { path: "/emissao/nfse/historico", label: "Histórico NFS-e", icon: ClipboardList },
  { path: "/auditoria", label: "Auditoria", icon: ClipboardList },
];

const motionCard = {
  initial: { opacity: 0, y: 10 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.18, ease: [0.2, 0.8, 0.2, 1] },
};

const companySchema = z.object({
  razao_social: z.string().min(2),
  cnpj: z.string().min(11),
  regime_tributario: z.enum(["simples_nacional", "lucro_presumido", "lucro_real"]),
  municipio: z.string().min(2),
  uf: z.string().length(2),
});

const customerSchema = z.object({
  nome: z.string().min(2),
  documento: z.string().min(11),
  email: z.string().email().optional().or(z.literal("")),
});

const serviceSchema = z.object({
  nome: z.string().min(2),
  codigo_servico_municipal: z.string().optional(),
  valor_unitario: z.coerce.number().gt(0),
});

const emissaoSchema = z.object({
  modo_emissao: z.enum(["NACIONAL", "MUNICIPAL"]),
  ambiente: z.enum(["HOMOLOGACAO", "PRODUCAO"]),
  codigo_municipio: z.enum(["2611101", "2918407", "0000000"]),
  tomador_nome: z.string().min(2),
  tomador_documento: z.string().min(11),
  tomador_endereco: z.string().min(5),
  tomador_municipio_codigo: z.string().min(7),
  tomador_uf: z.string().length(2),
  codigo_servico_municipal: z.string().min(1),
  codigo_lc_116: z.string().optional(),
  discriminacao_servico: z.string().min(5),
  valor_servico: z.coerce.number().gt(0),
  aliquota_iss: z.coerce.number().gte(0),
  iss_retido: z.boolean().default(false),
  retencao_ir: z.coerce.number().min(0),
  retencao_csll: z.coerce.number().min(0),
  retencao_pis: z.coerce.number().min(0),
  retencao_cofins: z.coerce.number().min(0),
  competencia: z.string().optional(),
  serie_rps: z.string().min(1),
  numero_rps: z.string().min(1),
  natureza_operacao: z.string().optional(),
  regime_especial_tributacao: z.string().optional(),
  optante_simples_nacional: z.boolean().default(false),
  incentivador_cultural: z.boolean().default(false),
});

const StatusBadge = ({ status, dataTestId }) => {
  const cls =
    status === "PASS" || status === "AUTORIZADA"
      ? "bg-emerald-600/20 text-emerald-300 border-emerald-500/40"
      : status === "FAIL" || status === "ERRO" || status === "REJEITADA"
        ? "bg-red-600/20 text-red-300 border-red-500/40"
        : status === "BLOCKED" || status === "PROCESSANDO" || status === "PENDENTE_ENVIO"
          ? "bg-amber-500/20 text-amber-200 border-amber-400/40"
          : "bg-slate-600/30 text-slate-200 border-slate-500/40";

  return (
    <Badge data-testid={dataTestId} className={`uppercase tracking-wide text-[11px] border ${cls}`}>
      {status || "--"}
    </Badge>
  );
};

const fiscalNotice =
  "Esta emissão depende da configuração fiscal correta da empresa, do município, do serviço prestado e do regime tributário. Valide as regras com o contador ou responsável fiscal antes de emitir em produção.";

const CompanySwitcher = ({ companies, activeCompanyId, onChange }) => (
  <div className="w-full">
    <Label className="text-xs text-slate-400">Empresa ativa</Label>
    <Select value={activeCompanyId || ""} onValueChange={onChange}>
      <SelectTrigger data-testid="company-switcher-trigger" className="mt-1 bg-slate-900 border-slate-700">
        <SelectValue placeholder="Selecione uma empresa" />
      </SelectTrigger>
      <SelectContent>
        {companies.map((company) => (
          <SelectItem key={company.id} value={company.id}>
            {company.razao_social}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  </div>
);

const AppShell = ({ companies, activeCompanyId, setActiveCompanyId, children }) => {
  const [openMenu, setOpenMenu] = useState(false);

  const SidebarBody = ({ isMobile = false }) => (
    <div className="flex h-full flex-col gap-5">
      <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
        <div className="mb-3 flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-teal-400" />
          <p className="font-semibold tracking-tight text-slate-100">ERP Fiscal Brasil</p>
        </div>
        <CompanySwitcher
          companies={companies}
          activeCompanyId={activeCompanyId}
          onChange={setActiveCompanyId}
        />
      </div>

      <nav className="space-y-2" aria-label="Menu principal">
        {ROUTES.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              onClick={() => isMobile && setOpenMenu(false)}
              className={({ isActive }) =>
                `flex items-center gap-2 rounded-lg border px-3 py-2 text-sm transition-colors ${
                  isActive
                    ? "bg-teal-600 text-white border-teal-500"
                    : "bg-slate-900 border-slate-800 text-slate-200 hover:bg-slate-800"
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {item.label}
            </NavLink>
          );
        })}
      </nav>

      <Card className="mt-auto border-slate-800 bg-slate-900">
        <CardContent className="p-4">
          <div className="flex items-start gap-2 text-xs text-slate-300">
            <AlertTriangle className="mt-0.5 h-4 w-4 text-amber-400" />
            <p>
              Produção bloqueada por padrão. Ative somente após homologação validada e confirmação do
              responsável fiscal.
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );

  return (
    <div className="erp-shell min-h-screen bg-slate-950 text-slate-100">
      <header className="sticky top-0 z-30 border-b border-slate-800 bg-slate-950/95 backdrop-blur">
        <div className="mx-auto flex max-w-[1450px] items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <Sheet open={openMenu} onOpenChange={setOpenMenu}>
              <SheetTrigger asChild>
                <Button variant="outline" size="icon" className="lg:hidden border-slate-700 bg-slate-900">
                  <Menu className="h-4 w-4" />
                </Button>
              </SheetTrigger>
              <SheetContent side="left" className="w-[320px] bg-slate-950 border-slate-800">
                <SheetHeader>
                  <SheetTitle className="text-slate-100">Navegação</SheetTitle>
                </SheetHeader>
                <div className="mt-4 h-[90%]">
                  <SidebarBody isMobile />
                </div>
              </SheetContent>
            </Sheet>

            <div>
              <p className="text-sm font-semibold text-slate-100">NFS-e Multiemissor</p>
              <p className="text-xs text-slate-400">
                Emissor Nacional · Petrolina/PE · Juazeiro/BA
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Badge className="border-amber-500/50 bg-amber-500/20 text-amber-200">HOMOLOGAÇÃO</Badge>
            <Badge className="border-slate-700 bg-slate-900 text-slate-300">Segurança fiscal ativa</Badge>
          </div>
        </div>
      </header>

      <div className="mx-auto grid max-w-[1450px] grid-cols-1 gap-6 px-4 py-6 sm:px-6 lg:grid-cols-[300px_1fr] lg:px-8">
        <aside className="hidden lg:block">
          <SidebarBody />
        </aside>
        <main>{children}</main>
      </div>
    </div>
  );
};

const DashboardPage = ({ activeCompanyId }) => {
  const [notes, setNotes] = useState([]);
  const [fiscalLogs, setFiscalLogs] = useState([]);

  const load = useCallback(async () => {
    if (!activeCompanyId) return;
    const [notesRes, logsRes] = await Promise.all([
      api.get(`/fiscal/nfse/notas?company_id=${activeCompanyId}&limit=200`),
      api.get(`/fiscal/logs?company_id=${activeCompanyId}&limit=200`),
    ]);
    setNotes(notesRes.data);
    setFiscalLogs(logsRes.data);
  }, [activeCompanyId]);

  useEffect(() => {
    load().catch((error) => toast.error(getApiErrorMessage(error)));
  }, [load]);

  const kpis = useMemo(() => {
    return {
      totalNotas: notes.length,
      autorizadas: notes.filter((n) => n.status === "AUTORIZADA").length,
      rejeitadas: notes.filter((n) => n.status === "REJEITADA").length,
      erros: notes.filter((n) => n.status === "ERRO").length,
    };
  }, [notes]);

  if (!activeCompanyId) {
    return (
      <Alert className="border-slate-700 bg-slate-900">
        <AlertTitle>Selecione uma empresa</AlertTitle>
        <AlertDescription>
          Para acompanhar o painel fiscal, selecione uma empresa ativa.
        </AlertDescription>
      </Alert>
    );
  }

  return (
    <div className="space-y-4">
      <motion.div {...motionCard} className="grid grid-cols-1 gap-4 md:grid-cols-4">
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader className="pb-2">
            <CardDescription>Total de notas</CardDescription>
            <CardTitle className="text-2xl tabular-nums">{kpis.totalNotas}</CardTitle>
          </CardHeader>
        </Card>
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader className="pb-2">
            <CardDescription>Autorizadas</CardDescription>
            <CardTitle className="text-2xl tabular-nums text-emerald-300">{kpis.autorizadas}</CardTitle>
          </CardHeader>
        </Card>
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader className="pb-2">
            <CardDescription>Rejeitadas</CardDescription>
            <CardTitle className="text-2xl tabular-nums text-red-300">{kpis.rejeitadas}</CardTitle>
          </CardHeader>
        </Card>
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader className="pb-2">
            <CardDescription>Erros técnicos</CardDescription>
            <CardTitle className="text-2xl tabular-nums text-amber-200">{kpis.erros}</CardTitle>
          </CardHeader>
        </Card>
      </motion.div>

      <motion.div {...motionCard}>
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader>
            <CardTitle>Últimos logs fiscais</CardTitle>
            <CardDescription>Rastreabilidade técnica por operação e provedor.</CardDescription>
          </CardHeader>
          <CardContent>
            <ScrollArea className="h-[350px]">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Quando</TableHead>
                    <TableHead>Operação</TableHead>
                    <TableHead>Provedor</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Erro técnico</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {fiscalLogs.slice(0, 20).map((row) => (
                    <TableRow key={row.id}>
                      <TableCell>{new Date(row.created_at).toLocaleString("pt-BR")}</TableCell>
                      <TableCell>{row.operacao}</TableCell>
                      <TableCell>{row.provider}</TableCell>
                      <TableCell>
                        <StatusBadge status={row.sucesso ? "PASS" : "FAIL"} />
                      </TableCell>
                      <TableCell className="text-xs text-slate-400">
                        {row.erro_tecnico || "-"}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </ScrollArea>
          </CardContent>
        </Card>
      </motion.div>
    </div>
  );
};

const CompaniesPage = ({ onCompanyCreated }) => {
  const [companies, setCompanies] = useState([]);
  const [submitting, setSubmitting] = useState(false);

  const form = useForm({
    resolver: zodResolver(companySchema),
    defaultValues: {
      razao_social: "",
      cnpj: "",
      regime_tributario: "simples_nacional",
      municipio: "",
      uf: "",
    },
  });

  const loadCompanies = useCallback(async () => {
    const { data } = await api.get("/companies");
    setCompanies(data);
  }, []);

  useEffect(() => {
    loadCompanies().catch((error) => toast.error(getApiErrorMessage(error)));
  }, [loadCompanies]);

  const submit = form.handleSubmit(async (values) => {
    try {
      setSubmitting(true);
      await api.post("/companies", values);
      toast.success("Empresa cadastrada com sucesso");
      form.reset();
      await loadCompanies();
      onCompanyCreated?.();
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setSubmitting(false);
    }
  });

  return (
    <div className="grid grid-cols-1 gap-4 xl:grid-cols-[440px_1fr]">
      <motion.div {...motionCard}>
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader>
            <CardTitle>Nova empresa</CardTitle>
            <CardDescription>Base multiempresa para segregação fiscal.</CardDescription>
          </CardHeader>
          <CardContent>
            <form className="space-y-3" onSubmit={submit}>
              <div>
                <Label>Razão Social</Label>
                <Input {...form.register("razao_social")} className="bg-slate-950 border-slate-700" />
              </div>
              <div>
                <Label>CNPJ</Label>
                <Input {...form.register("cnpj")} className="bg-slate-950 border-slate-700" />
              </div>
              <div>
                <Label>Regime Tributário</Label>
                <Select
                  value={form.watch("regime_tributario")}
                  onValueChange={(value) => form.setValue("regime_tributario", value)}
                >
                  <SelectTrigger className="bg-slate-950 border-slate-700">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="simples_nacional">Simples Nacional</SelectItem>
                    <SelectItem value="lucro_presumido">Lucro Presumido</SelectItem>
                    <SelectItem value="lucro_real">Lucro Real</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <Label>Município</Label>
                  <Input {...form.register("municipio")} className="bg-slate-950 border-slate-700" />
                </div>
                <div>
                  <Label>UF</Label>
                  <Input {...form.register("uf")} maxLength={2} className="bg-slate-950 border-slate-700" />
                </div>
              </div>
              <Button disabled={submitting} className="w-full bg-teal-600 hover:bg-teal-500">
                {submitting ? "Salvando..." : "Salvar empresa"}
              </Button>
            </form>
          </CardContent>
        </Card>
      </motion.div>

      <motion.div {...motionCard}>
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader>
            <CardTitle>Empresas cadastradas</CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Empresa</TableHead>
                  <TableHead>CNPJ</TableHead>
                  <TableHead>Homologação</TableHead>
                  <TableHead>Produção</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {companies.map((row) => (
                  <TableRow key={row.id}>
                    <TableCell>{row.razao_social}</TableCell>
                    <TableCell>{row.cnpj}</TableCell>
                    <TableCell>
                      <StatusBadge status={row.homologacao_validada ? "PASS" : "BLOCKED"} />
                    </TableCell>
                    <TableCell>
                      <StatusBadge status={row.producao_ativada ? "PASS" : "BLOCKED"} />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </motion.div>
    </div>
  );
};

const GenericEntityPage = ({
  title,
  activeCompanyId,
  schema,
  fields,
  endpoint,
  tableHeaders,
  rowRender,
}) => {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(false);

  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: fields.reduce((acc, field) => ({ ...acc, [field.name]: "" }), {}),
  });

  const loadRows = useCallback(async () => {
    if (!activeCompanyId) return;
    const { data } = await api.get(`/${endpoint}?company_id=${activeCompanyId}`);
    setRows(data);
  }, [activeCompanyId, endpoint]);

  useEffect(() => {
    loadRows().catch((error) => toast.error(getApiErrorMessage(error)));
  }, [loadRows]);

  const submit = form.handleSubmit(async (values) => {
    if (!activeCompanyId) return;
    try {
      setLoading(true);
      await api.post(`/${endpoint}`, { ...values, company_id: activeCompanyId });
      toast.success(`${title} salvo com sucesso`);
      form.reset(fields.reduce((acc, field) => ({ ...acc, [field.name]: "" }), {}));
      await loadRows();
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setLoading(false);
    }
  });

  if (!activeCompanyId) {
    return (
      <Alert className="border-slate-700 bg-slate-900">
        <AlertTitle>Selecione uma empresa</AlertTitle>
        <AlertDescription>Selecione empresa ativa para cadastrar {title.toLowerCase()}.</AlertDescription>
      </Alert>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 xl:grid-cols-[440px_1fr]">
      <motion.div {...motionCard}>
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader>
            <CardTitle>Novo {title.toLowerCase()}</CardTitle>
          </CardHeader>
          <CardContent>
            <form className="space-y-3" onSubmit={submit}>
              {fields.map((field) => (
                <div key={field.name}>
                  <Label>{field.label}</Label>
                  <Input
                    type={field.type || "text"}
                    step={field.step}
                    className="bg-slate-950 border-slate-700"
                    {...form.register(field.name)}
                  />
                </div>
              ))}
              <Button disabled={loading} className="w-full bg-teal-600 hover:bg-teal-500">
                {loading ? "Salvando..." : `Salvar ${title.toLowerCase()}`}
              </Button>
            </form>
          </CardContent>
        </Card>
      </motion.div>

      <motion.div {...motionCard}>
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader>
            <CardTitle>Registros</CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  {tableHeaders.map((header) => (
                    <TableHead key={header}>{header}</TableHead>
                  ))}
                </TableRow>
              </TableHeader>
              <TableBody>{rows.map((row) => rowRender(row))}</TableBody>
            </Table>
          </CardContent>
        </Card>
      </motion.div>
    </div>
  );
};

const TestResultPanel = ({ result }) => {
  if (!result) return null;
  return (
    <Card className="mt-4 bg-slate-900 border-slate-800">
      <CardHeader>
        <div className="flex items-center justify-between gap-2">
          <div>
            <CardTitle className="text-base">Resultado do teste</CardTitle>
            <CardDescription>{result.message}</CardDescription>
          </div>
          <StatusBadge status={result.status} />
        </div>
      </CardHeader>
      <CardContent>
        <div className="flex items-center justify-between rounded-lg border border-slate-700 bg-slate-950 px-3 py-2">
          <div>
            <p className="text-xs text-slate-400">CorrelationId</p>
            <p className="font-mono text-xs">{result.correlation_id}</p>
          </div>
          <Button
            variant="outline"
            size="sm"
            className="border-slate-700 bg-slate-900"
            onClick={() => {
              navigator.clipboard.writeText(result.correlation_id);
              toast.success("CorrelationId copiado");
            }}
          >
            <Copy className="mr-1 h-4 w-4" /> Copiar
          </Button>
        </div>
        <details className="mt-3 rounded-lg border border-slate-700 bg-slate-950 p-3">
          <summary className="cursor-pointer text-sm text-slate-300">Detalhes técnicos</summary>
          <pre className="mt-2 max-h-[220px] overflow-auto text-xs text-slate-300">
            {JSON.stringify(result.details || {}, null, 2)}
          </pre>
        </details>
      </CardContent>
    </Card>
  );
};

const NfseConfigPage = ({ activeCompanyId, refreshCompanies }) => {
  const [config, setConfig] = useState(null);
  const [lastResult, setLastResult] = useState(null);
  const [running, setRunning] = useState("");
  const [juazeiroFile, setJuazeiroFile] = useState(null);
  const [juazeiroCertPassword, setJuazeiroCertPassword] = useState("");
  const [nacionalFile, setNacionalFile] = useState(null);
  const [nacionalCertPassword, setNacionalCertPassword] = useState("");
  const [cityCode, setCityCode] = useState("2611101");
  const [confirmationText, setConfirmationText] = useState("");

  const petrolina = useForm({
    defaultValues: {
      login_municipal: "",
      senha_municipal: "",
      endpoint_producao: "",
      wsdl_producao: "",
    },
  });

  const juazeiro = useForm({
    defaultValues: {
      login_municipal: "",
      senha_municipal: "",
      endpoint_homologacao: "",
      endpoint_producao: "",
      wsdl_homologacao: "",
      wsdl_producao: "",
      certificate_id: "",
    },
  });

  const nacional = useForm({
    defaultValues: {
      ambiente_padrao: "HOMOLOGACAO",
      certificate_id: "",
    },
  });

  const loadConfig = useCallback(async () => {
    if (!activeCompanyId) return;
    const { data } = await api.get(`/fiscal/nfse/configuracoes/${activeCompanyId}`);
    setConfig(data);

    const p = data.providers?.petrolina;
    if (p) {
      petrolina.setValue("login_municipal", p.login_municipal || "");
      petrolina.setValue("endpoint_producao", p.login_endpoint || "");
    }

    const j = data.providers?.juazeiro_webiss;
    if (j) {
      juazeiro.setValue("login_municipal", j.login_municipal || "");
      juazeiro.setValue("certificate_id", j.certificate_id || "");
      juazeiro.setValue("endpoint_homologacao", j.endpoint_homologacao || "");
      juazeiro.setValue("endpoint_producao", j.endpoint_producao || "");
      juazeiro.setValue("wsdl_homologacao", j.wsdl_homologacao || "");
      juazeiro.setValue("wsdl_producao", j.wsdl_producao || "");
    }

    const n = data.providers?.emissor_nacional;
    if (n) {
      nacional.setValue("ambiente_padrao", (n.environment || "homologacao").toUpperCase());
      nacional.setValue("certificate_id", n.certificate_id || "");
    }
  }, [activeCompanyId, juazeiro, nacional, petrolina]);

  useEffect(() => {
    loadConfig().catch((error) => toast.error(getApiErrorMessage(error)));
  }, [loadConfig]);

  const executeAction = async (id, fn) => {
    try {
      setRunning(id);
      const { data } = await fn();
      setLastResult(data);
      if (data.status === "PASS") toast.success(data.message);
      else if (data.status === "BLOCKED") toast.warning(data.message);
      else toast.error(data.message);
      await loadConfig();
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setRunning("");
    }
  };

  const uploadCertificate = async (provider, file, certPassword, setCertificateId) => {
    if (!activeCompanyId || !file || !certPassword) {
      toast.warning("Selecione arquivo e senha do certificado");
      return;
    }
    const formData = new FormData();
    formData.append("company_id", activeCompanyId);
    formData.append("provider", provider);
    formData.append("cert_password", certPassword);
    formData.append("persist_password", "true");
    formData.append("file", file);

    const { data } = await api.post("/fiscal/nfse/certificados/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    setCertificateId(data.certificate_id);
    toast.success("Certificado validado e vinculado");
  };

  const savePetrolina = petrolina.handleSubmit(async (values) => {
    await api.post("/fiscal/nfse/configuracoes/credenciais", {
      company_id: activeCompanyId,
      provider: "PETROLINA_EL",
      codigo_municipio: "2611101",
      auth_mode: "LOGIN_SENHA",
      ambiente_padrao: "HOMOLOGACAO",
      login_municipal: values.login_municipal,
      senha_municipal: values.senha_municipal,
      endpoint_producao: values.endpoint_producao,
      wsdl_producao: values.wsdl_producao,
    });
    toast.success("Credenciais Petrolina salvas");
    await loadConfig();
  });

  const saveJuazeiro = juazeiro.handleSubmit(async (values) => {
    await api.post("/fiscal/nfse/configuracoes/credenciais", {
      company_id: activeCompanyId,
      provider: "JUAZEIRO_WEBISS",
      codigo_municipio: "2918407",
      auth_mode: "CERTIFICADO_E_LOGIN_SENHA",
      ambiente_padrao: "HOMOLOGACAO",
      login_municipal: values.login_municipal,
      senha_municipal: values.senha_municipal,
      certificate_id: values.certificate_id,
      endpoint_homologacao: values.endpoint_homologacao,
      endpoint_producao: values.endpoint_producao,
      wsdl_homologacao: values.wsdl_homologacao,
      wsdl_producao: values.wsdl_producao,
    });
    toast.success("Credenciais Juazeiro salvas");
    await loadConfig();
  });

  const saveNacional = nacional.handleSubmit(async (values) => {
    await api.post("/fiscal/nfse/configuracoes/credenciais", {
      company_id: activeCompanyId,
      provider: "NFSE_NACIONAL",
      codigo_municipio: "0000000",
      auth_mode: "CERTIFICADO_DIGITAL",
      ambiente_padrao: values.ambiente_padrao,
      certificate_id: values.certificate_id,
    });
    toast.success("Credenciais Emissor Nacional salvas");
    await loadConfig();
  });

  if (!activeCompanyId) {
    return (
      <Alert className="border-slate-700 bg-slate-900">
        <AlertTitle>Selecione uma empresa</AlertTitle>
        <AlertDescription>As credenciais fiscais são cadastradas por empresa.</AlertDescription>
      </Alert>
    );
  }

  return (
    <div className="space-y-4">
      <Alert className="border-amber-500/40 bg-amber-500/10 text-amber-100">
        <AlertTitle>Aviso fiscal</AlertTitle>
        <AlertDescription>{fiscalNotice}</AlertDescription>
      </Alert>

      <motion.div {...motionCard}>
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader>
            <CardTitle>Configuração de emissores NFS-e</CardTitle>
            <CardDescription>
              Prioridade da sprint: credenciais seguras, autenticação e testes de conexão.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Tabs defaultValue="nacional">
              <TabsList className="w-full justify-start overflow-auto bg-slate-950 border border-slate-800">
                <TabsTrigger value="nacional">Emissor Nacional</TabsTrigger>
                <TabsTrigger value="petrolina">Petrolina/PE</TabsTrigger>
                <TabsTrigger value="juazeiro">Juazeiro/BA</TabsTrigger>
              </TabsList>

              <TabsContent value="nacional">
                <Card className="bg-slate-950 border-slate-800">
                  <CardHeader>
                    <CardTitle className="text-base">Card 1 — Emissor Nacional</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="grid gap-3 md:grid-cols-[1fr_220px_auto]">
                      <Input
                        type="file"
                        accept=".pfx,.p12"
                        onChange={(e) => setNacionalFile(e.target.files?.[0] || null)}
                        className="bg-slate-900 border-slate-700"
                      />
                      <Input
                        type="password"
                        value={nacionalCertPassword}
                        onChange={(e) => setNacionalCertPassword(e.target.value)}
                        placeholder="Senha do certificado"
                        className="bg-slate-900 border-slate-700"
                      />
                      <Button
                        className="bg-teal-600 hover:bg-teal-500"
                        onClick={async () => {
                          await uploadCertificate(
                            "emissor_nacional",
                            nacionalFile,
                            nacionalCertPassword,
                            (id) => nacional.setValue("certificate_id", id),
                          );
                        }}
                      >
                        Upload A1
                      </Button>
                    </div>

                    <form className="grid gap-3 md:grid-cols-2" onSubmit={saveNacional}>
                      <div>
                        <Label>Ambiente</Label>
                        <Select
                          value={nacional.watch("ambiente_padrao")}
                          onValueChange={(value) => nacional.setValue("ambiente_padrao", value)}
                        >
                          <SelectTrigger className="bg-slate-900 border-slate-700">
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="HOMOLOGACAO">Produção Restrita</SelectItem>
                            <SelectItem value="PRODUCAO">Produção</SelectItem>
                          </SelectContent>
                        </Select>
                      </div>
                      <div>
                        <Label>ID do certificado</Label>
                        <Input {...nacional.register("certificate_id")} className="bg-slate-900 border-slate-700" />
                      </div>
                      <div className="md:col-span-2 flex flex-wrap gap-2">
                        <Button className="bg-teal-600 hover:bg-teal-500" type="submit">
                          Salvar credenciais
                        </Button>
                        <Button
                          type="button"
                          variant="secondary"
                          className="bg-slate-800 border-slate-700"
                          onClick={() =>
                            executeAction("nac-cert", () =>
                              api.post("/fiscal/nfse/testar-certificado", {
                                company_id: activeCompanyId,
                                provider: "NFSE_NACIONAL",
                                codigo_municipio: "0000000",
                                ambiente: nacional.watch("ambiente_padrao"),
                                certificate_password: nacionalCertPassword || undefined,
                              }),
                            )
                          }
                        >
                          {running === "nac-cert" ? "Executando..." : "Testar certificado"}
                        </Button>
                        <Input
                          value={cityCode}
                          onChange={(e) => setCityCode(e.target.value)}
                          className="max-w-[220px] bg-slate-900 border-slate-700"
                          placeholder="Código município"
                        />
                        <Button
                          type="button"
                          variant="secondary"
                          className="bg-slate-800 border-slate-700"
                          onClick={() =>
                            executeAction("nac-param", () =>
                              api.get(
                                `/fiscal/nfse/parametros-municipais?company_id=${activeCompanyId}&city=${cityCode}&environment=${nacional.watch("ambiente_padrao") === "PRODUCAO" ? "producao" : "producao_restrita"}`,
                              ),
                            )
                          }
                        >
                          {running === "nac-param" ? "Executando..." : "Consultar parâmetros municipais"}
                        </Button>
                      </div>
                    </form>
                  </CardContent>
                </Card>
              </TabsContent>

              <TabsContent value="petrolina">
                <Card className="bg-slate-950 border-slate-800">
                  <CardHeader>
                    <CardTitle className="text-base">Card 2 — Petrolina/PE</CardTitle>
                    <CardDescription>Login/senha municipal. Certificado opcional.</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <form className="grid gap-3 md:grid-cols-2" onSubmit={savePetrolina}>
                      <div>
                        <Label>Login municipal</Label>
                        <Input {...petrolina.register("login_municipal")} className="bg-slate-900 border-slate-700" />
                      </div>
                      <div>
                        <Label>Senha municipal</Label>
                        <Input type="password" {...petrolina.register("senha_municipal")} className="bg-slate-900 border-slate-700" />
                      </div>
                      <div>
                        <Label>Endpoint produção</Label>
                        <Input {...petrolina.register("endpoint_producao")} className="bg-slate-900 border-slate-700" />
                      </div>
                      <div>
                        <Label>WSDL produção</Label>
                        <Input {...petrolina.register("wsdl_producao")} className="bg-slate-900 border-slate-700" />
                      </div>
                      <div className="md:col-span-2 flex gap-2">
                        <Button className="bg-teal-600 hover:bg-teal-500" type="submit">
                          Salvar credenciais
                        </Button>
                        <Button
                          type="button"
                          variant="secondary"
                          className="bg-slate-800 border-slate-700"
                          onClick={() =>
                            executeAction("pet-con", () =>
                              api.post("/fiscal/nfse/testar-login", {
                                company_id: activeCompanyId,
                                provider: "PETROLINA_EL",
                                codigo_municipio: "2611101",
                                ambiente: "HOMOLOGACAO",
                              }),
                            )
                          }
                        >
                          {running === "pet-con" ? "Executando..." : "Testar conexão Petrolina"}
                        </Button>
                      </div>
                    </form>
                  </CardContent>
                </Card>
              </TabsContent>

              <TabsContent value="juazeiro">
                <Card className="bg-slate-950 border-slate-800">
                  <CardHeader>
                    <CardTitle className="text-base">Card 3 — Juazeiro/BA</CardTitle>
                    <CardDescription>Certificado A1 + login/senha WebISS obrigatórios.</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="grid gap-3 md:grid-cols-[1fr_220px_auto]">
                      <Input
                        type="file"
                        accept=".pfx,.p12"
                        onChange={(e) => setJuazeiroFile(e.target.files?.[0] || null)}
                        className="bg-slate-900 border-slate-700"
                      />
                      <Input
                        type="password"
                        value={juazeiroCertPassword}
                        onChange={(e) => setJuazeiroCertPassword(e.target.value)}
                        placeholder="Senha do certificado"
                        className="bg-slate-900 border-slate-700"
                      />
                      <Button
                        className="bg-teal-600 hover:bg-teal-500"
                        onClick={async () => {
                          await uploadCertificate(
                            "juazeiro_webiss",
                            juazeiroFile,
                            juazeiroCertPassword,
                            (id) => juazeiro.setValue("certificate_id", id),
                          );
                        }}
                      >
                        Upload A1
                      </Button>
                    </div>

                    <form className="grid gap-3 md:grid-cols-2" onSubmit={saveJuazeiro}>
                      <div>
                        <Label>Login WebISS</Label>
                        <Input {...juazeiro.register("login_municipal")} className="bg-slate-900 border-slate-700" />
                      </div>
                      <div>
                        <Label>Senha WebISS</Label>
                        <Input type="password" {...juazeiro.register("senha_municipal")} className="bg-slate-900 border-slate-700" />
                      </div>
                      <div>
                        <Label>Endpoint homologação</Label>
                        <Input {...juazeiro.register("endpoint_homologacao")} className="bg-slate-900 border-slate-700" />
                      </div>
                      <div>
                        <Label>Endpoint produção</Label>
                        <Input {...juazeiro.register("endpoint_producao")} className="bg-slate-900 border-slate-700" />
                      </div>
                      <div>
                        <Label>WSDL homologação</Label>
                        <Input {...juazeiro.register("wsdl_homologacao")} className="bg-slate-900 border-slate-700" />
                      </div>
                      <div>
                        <Label>WSDL produção</Label>
                        <Input {...juazeiro.register("wsdl_producao")} className="bg-slate-900 border-slate-700" />
                      </div>
                      <div className="md:col-span-2">
                        <Label>ID do certificado</Label>
                        <Input {...juazeiro.register("certificate_id")} className="bg-slate-900 border-slate-700" />
                      </div>
                      <div className="md:col-span-2 flex flex-wrap gap-2">
                        <Button className="bg-teal-600 hover:bg-teal-500" type="submit">
                          Salvar credenciais
                        </Button>
                        <Button
                          type="button"
                          variant="secondary"
                          className="bg-slate-800 border-slate-700"
                          onClick={() =>
                            executeAction("j-cert", () =>
                              api.post("/fiscal/nfse/testar-certificado", {
                                company_id: activeCompanyId,
                                provider: "JUAZEIRO_WEBISS",
                                codigo_municipio: "2918407",
                                ambiente: "HOMOLOGACAO",
                                certificate_password: juazeiroCertPassword || undefined,
                              }),
                            )
                          }
                        >
                          {running === "j-cert" ? "Executando..." : "Testar certificado"}
                        </Button>
                        <Button
                          type="button"
                          variant="secondary"
                          className="bg-slate-800 border-slate-700"
                          onClick={() =>
                            executeAction("j-login", () =>
                              api.post("/fiscal/nfse/testar-login", {
                                company_id: activeCompanyId,
                                provider: "JUAZEIRO_WEBISS",
                                codigo_municipio: "2918407",
                                ambiente: "HOMOLOGACAO",
                              }),
                            )
                          }
                        >
                          {running === "j-login" ? "Executando..." : "Testar login WebISS"}
                        </Button>
                        <Button
                          type="button"
                          variant="secondary"
                          className="bg-slate-800 border-slate-700"
                          onClick={() =>
                            executeAction("j-homolog", () =>
                              api.post("/nfse/juazeiro/test-homolog-issue", {
                                company_id: activeCompanyId,
                                certificate_password: juazeiroCertPassword || undefined,
                              }),
                            )
                          }
                        >
                          {running === "j-homolog" ? "Executando..." : "Testar emissão em homologação"}
                        </Button>
                      </div>
                    </form>
                  </CardContent>
                </Card>
              </TabsContent>
            </Tabs>
          </CardContent>
        </Card>
      </motion.div>

      <motion.div {...motionCard}>
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader>
            <CardTitle>Trava de produção</CardTitle>
            <CardDescription>
              Produção só pode ser ativada por ADMIN após validação de homologação.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex flex-wrap gap-2">
              <Button
                className="bg-indigo-600 hover:bg-indigo-500"
                onClick={async () => {
                  await api.post("/fiscal/nfse/homologacao/validar", {
                    company_id: activeCompanyId,
                    aprovado: true,
                  });
                  toast.success("Homologação marcada como validada");
                  await refreshCompanies();
                }}
              >
                Marcar homologação validada
              </Button>
              <Input
                value={confirmationText}
                onChange={(e) => setConfirmationText(e.target.value)}
                className="max-w-[380px] bg-slate-950 border-slate-700"
                placeholder="CONFIRMO EMISSÃO EM PRODUÇÃO"
              />
              <Button
                variant="destructive"
                onClick={async () => {
                  await api.post("/fiscal/nfse/ativar-producao", {
                    company_id: activeCompanyId,
                    confirmation_text: confirmationText,
                  });
                  toast.success("Produção ativada manualmente");
                  await refreshCompanies();
                }}
              >
                Ativar produção
              </Button>
            </div>
          </CardContent>
        </Card>
      </motion.div>

      <TestResultPanel result={lastResult} />
    </div>
  );
};

const EmissaoNfseNovaPage = ({ activeCompanyId }) => {
  const [reviewPayload, setReviewPayload] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);

  const form = useForm({
    resolver: zodResolver(emissaoSchema),
    defaultValues: {
      modo_emissao: "MUNICIPAL",
      ambiente: "HOMOLOGACAO",
      codigo_municipio: "2611101",
      tomador_nome: "",
      tomador_documento: "",
      tomador_endereco: "",
      tomador_municipio_codigo: "2611101",
      tomador_uf: "PE",
      codigo_servico_municipal: "",
      codigo_lc_116: "",
      discriminacao_servico: "",
      valor_servico: 0,
      aliquota_iss: 0,
      iss_retido: false,
      retencao_ir: 0,
      retencao_csll: 0,
      retencao_pis: 0,
      retencao_cofins: 0,
      competencia: "",
      serie_rps: "UNICA",
      numero_rps: "",
      natureza_operacao: "",
      regime_especial_tributacao: "",
      optante_simples_nacional: false,
      incentivador_cultural: false,
    },
  });

  const providerPreview = useMemo(() => {
    const modo = form.watch("modo_emissao");
    const codigo = form.watch("codigo_municipio");
    if (modo === "NACIONAL") return "NFSE_NACIONAL";
    if (codigo === "2611101") return "PETROLINA_EL";
    if (codigo === "2918407") return "JUAZEIRO_WEBISS";
    return "NÃO CONFIGURADO";
  }, [form]);

  if (!activeCompanyId) {
    return (
      <Alert className="border-slate-700 bg-slate-900">
        <AlertTitle>Selecione uma empresa</AlertTitle>
        <AlertDescription>Escolha a empresa ativa antes de emitir NFS-e.</AlertDescription>
      </Alert>
    );
  }

  const openReview = form.handleSubmit((values) => {
    setReviewPayload({ ...values, company_id: activeCompanyId });
  });

  const emitir = async () => {
    if (!reviewPayload) return;
    try {
      setSubmitting(true);
      const { data } = await api.post("/fiscal/nfse/emitir", reviewPayload);
      setResult(data);
      setReviewPayload(null);
      toast.success("Emissão enviada com sucesso");
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-4">
      <Alert className="border-amber-500/40 bg-amber-500/10 text-amber-100">
        <AlertTitle>Aviso fiscal obrigatório</AlertTitle>
        <AlertDescription>{fiscalNotice}</AlertDescription>
      </Alert>

      <motion.div {...motionCard}>
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader>
            <CardTitle>Tela única de emissão NFS-e</CardTitle>
            <CardDescription>
              O provider é selecionado automaticamente pelo modo e município.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form className="grid grid-cols-1 gap-3 lg:grid-cols-2" onSubmit={openReview}>
              <div>
                <Label>Modo de emissão</Label>
                <Select value={form.watch("modo_emissao")} onValueChange={(v) => form.setValue("modo_emissao", v)}>
                  <SelectTrigger className="bg-slate-950 border-slate-700"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="NACIONAL">Emissor Nacional</SelectItem>
                    <SelectItem value="MUNICIPAL">Prefeitura Municipal</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label>Ambiente</Label>
                <Select value={form.watch("ambiente")} onValueChange={(v) => form.setValue("ambiente", v)}>
                  <SelectTrigger className="bg-slate-950 border-slate-700"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="HOMOLOGACAO">Homologação</SelectItem>
                    <SelectItem value="PRODUCAO">Produção</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label>Município</Label>
                <Select value={form.watch("codigo_municipio")} onValueChange={(v) => form.setValue("codigo_municipio", v)}>
                  <SelectTrigger className="bg-slate-950 border-slate-700"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="2611101">Petrolina/PE</SelectItem>
                    <SelectItem value="2918407">Juazeiro/BA</SelectItem>
                    <SelectItem value="0000000">Nacional (genérico)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label>Provider selecionado</Label>
                <Input value={providerPreview} readOnly className="bg-slate-900 border-slate-700" />
              </div>

              <div><Label>Tomador</Label><Input {...form.register("tomador_nome")} className="bg-slate-950 border-slate-700" /></div>
              <div><Label>CPF/CNPJ Tomador</Label><Input {...form.register("tomador_documento")} className="bg-slate-950 border-slate-700" /></div>
              <div className="lg:col-span-2"><Label>Endereço Tomador</Label><Input {...form.register("tomador_endereco")} className="bg-slate-950 border-slate-700" /></div>
              <div><Label>Município Tomador (IBGE)</Label><Input {...form.register("tomador_municipio_codigo")} className="bg-slate-950 border-slate-700" /></div>
              <div><Label>UF Tomador</Label><Input {...form.register("tomador_uf")} className="bg-slate-950 border-slate-700" /></div>

              <div><Label>Código serviço municipal</Label><Input {...form.register("codigo_servico_municipal")} className="bg-slate-950 border-slate-700" /></div>
              <div><Label>Código LC 116/2003</Label><Input {...form.register("codigo_lc_116")} className="bg-slate-950 border-slate-700" /></div>
              <div className="lg:col-span-2"><Label>Discriminação do serviço</Label><Textarea {...form.register("discriminacao_servico")} className="bg-slate-950 border-slate-700" /></div>

              <div><Label>Valor do serviço</Label><Input type="number" step="0.01" {...form.register("valor_servico")} className="bg-slate-950 border-slate-700" /></div>
              <div><Label>Alíquota ISS (%)</Label><Input type="number" step="0.01" {...form.register("aliquota_iss")} className="bg-slate-950 border-slate-700" /></div>

              <div><Label>Retenção IR</Label><Input type="number" step="0.01" {...form.register("retencao_ir")} className="bg-slate-950 border-slate-700" /></div>
              <div><Label>Retenção CSLL</Label><Input type="number" step="0.01" {...form.register("retencao_csll")} className="bg-slate-950 border-slate-700" /></div>
              <div><Label>Retenção PIS</Label><Input type="number" step="0.01" {...form.register("retencao_pis")} className="bg-slate-950 border-slate-700" /></div>
              <div><Label>Retenção COFINS</Label><Input type="number" step="0.01" {...form.register("retencao_cofins")} className="bg-slate-950 border-slate-700" /></div>

              <div><Label>Competência</Label><Input {...form.register("competencia")} className="bg-slate-950 border-slate-700" /></div>
              <div><Label>Série RPS</Label><Input {...form.register("serie_rps")} className="bg-slate-950 border-slate-700" /></div>
              <div><Label>Número RPS</Label><Input {...form.register("numero_rps")} className="bg-slate-950 border-slate-700" /></div>
              <div><Label>Natureza operação</Label><Input {...form.register("natureza_operacao")} className="bg-slate-950 border-slate-700" /></div>
              <div><Label>Regime especial tributação</Label><Input {...form.register("regime_especial_tributacao")} className="bg-slate-950 border-slate-700" /></div>

              <div className="lg:col-span-2">
                <Button className="w-full bg-teal-600 hover:bg-teal-500" type="submit">
                  Revisar emissão
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      </motion.div>

      {reviewPayload && (
        <motion.div {...motionCard}>
          <Card className="bg-slate-900 border-slate-800">
            <CardHeader>
              <CardTitle>Revisão pré-emissão</CardTitle>
              <CardDescription>
                Confirme os dados antes de enviar ao endpoint fiscal.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                <div><Label>Prestador (empresa)</Label><Input readOnly value={activeCompanyId} className="bg-slate-950 border-slate-700" /></div>
                <div><Label>Tomador</Label><Input readOnly value={reviewPayload.tomador_nome} className="bg-slate-950 border-slate-700" /></div>
                <div><Label>Município/Provider</Label><Input readOnly value={`${reviewPayload.codigo_municipio} / ${providerPreview}`} className="bg-slate-950 border-slate-700" /></div>
                <div><Label>Ambiente</Label><Input readOnly value={reviewPayload.ambiente} className="bg-slate-950 border-slate-700" /></div>
                <div><Label>Valor</Label><Input readOnly value={`R$ ${Number(reviewPayload.valor_servico).toFixed(2)}`} className="bg-slate-950 border-slate-700" /></div>
                <div><Label>ISS</Label><Input readOnly value={`${reviewPayload.aliquota_iss}%`} className="bg-slate-950 border-slate-700" /></div>
              </div>
              <Alert className="border-amber-500/40 bg-amber-500/10 text-amber-100">
                <AlertTitle>Aviso</AlertTitle>
                <AlertDescription>
                  Endpoint será selecionado automaticamente conforme provider e ambiente. Confirme com o contador antes de produção.
                </AlertDescription>
              </Alert>
              <div className="flex gap-2">
                <Button className="bg-teal-600 hover:bg-teal-500" disabled={submitting} onClick={emitir}>
                  {submitting ? "Emitindo..." : "Confirmar e emitir"}
                </Button>
                <Button variant="outline" className="border-slate-700 bg-slate-900" onClick={() => setReviewPayload(null)}>
                  Voltar
                </Button>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      )}

      {result && (
        <motion.div {...motionCard}>
          <Card className="bg-slate-900 border-slate-800">
            <CardHeader>
              <CardTitle>Retorno da emissão</CardTitle>
            </CardHeader>
            <CardContent>
              <pre className="max-h-[240px] overflow-auto rounded border border-slate-700 bg-slate-950 p-3 text-xs text-slate-300">
                {JSON.stringify(result, null, 2)}
              </pre>
            </CardContent>
          </Card>
        </motion.div>
      )}
    </div>
  );
};

const HistoricoNfsePage = ({ activeCompanyId }) => {
  const [notes, setNotes] = useState([]);
  const [loading, setLoading] = useState(false);

  const loadNotes = useCallback(async () => {
    if (!activeCompanyId) return;
    setLoading(true);
    try {
      const { data } = await api.get(`/fiscal/nfse/notas?company_id=${activeCompanyId}&limit=300`);
      setNotes(data);
    } finally {
      setLoading(false);
    }
  }, [activeCompanyId]);

  useEffect(() => {
    loadNotes().catch((error) => toast.error(getApiErrorMessage(error)));
  }, [loadNotes]);

  if (!activeCompanyId) {
    return (
      <Alert className="border-slate-700 bg-slate-900">
        <AlertTitle>Selecione uma empresa</AlertTitle>
        <AlertDescription>O histórico é exibido por empresa.</AlertDescription>
      </Alert>
    );
  }

  return (
    <Card className="bg-slate-900 border-slate-800">
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle>Histórico de NFS-e</CardTitle>
            <CardDescription>Consulta, cancelamento e download de XMLs.</CardDescription>
          </div>
          <Button variant="outline" className="border-slate-700 bg-slate-900" onClick={loadNotes}>Recarregar</Button>
        </div>
      </CardHeader>
      <CardContent>
        {loading ? (
          <p className="text-sm text-slate-400">Carregando...</p>
        ) : (
          <ScrollArea className="h-[620px]">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Data</TableHead>
                  <TableHead>Provider</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>RPS</TableHead>
                  <TableHead>Mensagem</TableHead>
                  <TableHead>Ações</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {notes.map((note) => (
                  <TableRow key={note.id}>
                    <TableCell>{new Date(note.created_at).toLocaleString("pt-BR")}</TableCell>
                    <TableCell>{note.nfse_provider}</TableCell>
                    <TableCell><StatusBadge status={note.status} /></TableCell>
                    <TableCell>{note.serie_rps}/{note.numero_rps}</TableCell>
                    <TableCell className="max-w-[300px] truncate">{note.mensagem_retorno || "-"}</TableCell>
                    <TableCell>
                      <div className="flex flex-wrap gap-2">
                        <Button
                          size="sm"
                          variant="secondary"
                          className="bg-slate-800 border-slate-700"
                          onClick={async () => {
                            await api.get(`/fiscal/nfse/${note.id}/consultar`);
                            toast.success("Consulta executada");
                            await loadNotes();
                          }}
                        >
                          Consultar
                        </Button>
                        <Button
                          size="sm"
                          variant="secondary"
                          className="bg-slate-800 border-slate-700"
                          onClick={async () => {
                            const motivo = window.prompt("Motivo do cancelamento:", "Cancelamento solicitado") || "Cancelamento solicitado";
                            await api.post(`/fiscal/nfse/${note.id}/cancelar`, { motivo });
                            toast.success("Cancelamento enviado");
                            await loadNotes();
                          }}
                        >
                          Cancelar
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          className="border-slate-700 bg-slate-900"
                          onClick={() => window.open(`${api.defaults.baseURL}/fiscal/nfse/${note.id}/xml-envio`, "_blank")}
                        >
                          XML envio
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          className="border-slate-700 bg-slate-900"
                          onClick={() => window.open(`${api.defaults.baseURL}/fiscal/nfse/${note.id}/xml-retorno`, "_blank")}
                        >
                          XML retorno
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          className="border-slate-700 bg-slate-900"
                          onClick={() => {
                            navigator.clipboard.writeText(note.mensagem_retorno || "Sem erro técnico");
                            toast.success("Mensagem copiada");
                          }}
                        >
                          Copiar erro
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </ScrollArea>
        )}
      </CardContent>
    </Card>
  );
};

const AuditPage = ({ activeCompanyId }) => {
  const [rows, setRows] = useState([]);

  const load = useCallback(async () => {
    if (!activeCompanyId) return;
    const { data } = await api.get(`/fiscal/logs?company_id=${activeCompanyId}&limit=300`);
    setRows(data);
  }, [activeCompanyId]);

  useEffect(() => {
    load().catch((error) => toast.error(getApiErrorMessage(error)));
  }, [load]);

  if (!activeCompanyId) {
    return (
      <Alert className="border-slate-700 bg-slate-900">
        <AlertTitle>Selecione uma empresa</AlertTitle>
        <AlertDescription>Os logs fiscais são segmentados por empresa.</AlertDescription>
      </Alert>
    );
  }

  return (
    <Card className="bg-slate-900 border-slate-800">
      <CardHeader>
        <CardTitle>Logs fiscais detalhados</CardTitle>
        <CardDescription>
          Logs técnicos colapsáveis, sem exposição de credenciais sensíveis.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <ScrollArea className="h-[640px]">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Quando</TableHead>
                <TableHead>Operação</TableHead>
                <TableHead>Provider</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Detalhes</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((row) => (
                <TableRow key={row.id}>
                  <TableCell>{new Date(row.created_at).toLocaleString("pt-BR")}</TableCell>
                  <TableCell>{row.operacao}</TableCell>
                  <TableCell>{row.provider}</TableCell>
                  <TableCell><StatusBadge status={row.sucesso ? "PASS" : "FAIL"} /></TableCell>
                  <TableCell>
                    <details className="rounded border border-slate-700 bg-slate-950 p-2">
                      <summary className="cursor-pointer text-xs text-slate-300">Abrir log técnico</summary>
                      <pre className="mt-2 max-h-[180px] overflow-auto text-[11px] text-slate-300">
                        {JSON.stringify(row, null, 2)}
                      </pre>
                    </details>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </ScrollArea>
      </CardContent>
    </Card>
  );
};

function App() {
  const [companies, setCompanies] = useState([]);
  const [activeCompanyId, setActiveCompanyId] = useState("");

  const refreshCompanies = useCallback(async () => {
    const { data } = await api.get("/companies");
    setCompanies(data);
    if (data.length > 0) setActiveCompanyId((prev) => prev || data[0].id);
  }, []);

  useEffect(() => {
    refreshCompanies().catch((error) => toast.error(getApiErrorMessage(error)));
  }, [refreshCompanies]);

  return (
    <BrowserRouter>
      <AppShell
        companies={companies}
        activeCompanyId={activeCompanyId}
        setActiveCompanyId={setActiveCompanyId}
      >
        <Routes>
          <Route path="/" element={<DashboardPage activeCompanyId={activeCompanyId} />} />
          <Route path="/empresas" element={<CompaniesPage onCompanyCreated={refreshCompanies} />} />
          <Route
            path="/clientes"
            element={
              <GenericEntityPage
                title="Cliente"
                activeCompanyId={activeCompanyId}
                schema={customerSchema}
                endpoint="customers"
                fields={[
                  { name: "nome", label: "Nome/Razão Social" },
                  { name: "documento", label: "CPF/CNPJ" },
                  { name: "email", label: "E-mail" },
                ]}
                tableHeaders={["Nome", "Documento", "E-mail"]}
                rowRender={(row) => (
                  <TableRow key={row.id}>
                    <TableCell>{row.nome}</TableCell>
                    <TableCell>{row.documento}</TableCell>
                    <TableCell>{row.email || "-"}</TableCell>
                  </TableRow>
                )}
              />
            }
          />
          <Route
            path="/servicos"
            element={
              <GenericEntityPage
                title="Serviço"
                activeCompanyId={activeCompanyId}
                schema={serviceSchema}
                endpoint="services"
                fields={[
                  { name: "nome", label: "Descrição" },
                  { name: "codigo_servico_municipal", label: "Código municipal" },
                  { name: "valor_unitario", label: "Valor unitário", type: "number", step: "0.01" },
                ]}
                tableHeaders={["Serviço", "Código", "Valor"]}
                rowRender={(row) => (
                  <TableRow key={row.id}>
                    <TableCell>{row.nome}</TableCell>
                    <TableCell>{row.codigo_servico_municipal || "-"}</TableCell>
                    <TableCell>R$ {Number(row.valor_unitario).toFixed(2)}</TableCell>
                  </TableRow>
                )}
              />
            }
          />
          <Route
            path="/configuracoes/nfse"
            element={<NfseConfigPage activeCompanyId={activeCompanyId} refreshCompanies={refreshCompanies} />}
          />
          <Route path="/nfse" element={<NfseConfigPage activeCompanyId={activeCompanyId} refreshCompanies={refreshCompanies} />} />
          <Route path="/emissao/nfse/nova" element={<EmissaoNfseNovaPage activeCompanyId={activeCompanyId} />} />
          <Route path="/emissao/nfse/historico" element={<HistoricoNfsePage activeCompanyId={activeCompanyId} />} />
          <Route path="/auditoria" element={<AuditPage activeCompanyId={activeCompanyId} />} />
        </Routes>
      </AppShell>

      <Toaster position="top-right" richColors />
    </BrowserRouter>
  );
}

export default App;
