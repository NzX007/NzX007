import { useCallback, useEffect, useMemo, useState } from "react";
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import { z } from "zod";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { motion } from "framer-motion";
import {
  Building2,
  Cable,
  ClipboardList,
  FileCheck2,
  LayoutDashboard,
  Menu,
  ShieldCheck,
  Users,
  Wallet,
  Copy,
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
  { path: "/nfse", label: "Configuração NFS-e", icon: FileCheck2 },
  { path: "/auditoria", label: "Auditoria", icon: ClipboardList },
];

const companySchema = z.object({
  razao_social: z.string().min(2, "Informe a razão social"),
  cnpj: z.string().min(11, "Informe o CNPJ"),
  regime_tributario: z.enum(["simples_nacional", "lucro_presumido", "lucro_real"]),
  municipio: z.string().min(2, "Informe o município"),
  uf: z.string().length(2, "UF com 2 letras"),
});

const customerSchema = z.object({
  nome: z.string().min(2, "Informe o nome"),
  documento: z.string().min(11, "Informe CPF/CNPJ"),
  email: z.string().email("E-mail inválido").optional().or(z.literal("")),
});

const serviceSchema = z.object({
  nome: z.string().min(2, "Informe o serviço"),
  codigo_servico_municipal: z.string().optional(),
  valor_unitario: z.coerce.number().gt(0, "Valor deve ser maior que zero"),
});

const petrolinaSchema = z.object({
  login_municipal: z.string().min(1, "Informe login municipal"),
  senha_municipal: z.string().min(1, "Informe senha municipal"),
  login_endpoint: z.string().optional(),
});

const juazeiroSchema = z.object({
  login_municipal: z.string().min(1, "Informe login municipal"),
  senha_municipal: z.string().min(1, "Informe senha municipal"),
  certificate_id: z.string().optional(),
});

const nacionalSchema = z.object({
  environment: z.enum(["producao_restrita", "producao"]),
  certificate_id: z.string().optional(),
});

const motionCard = {
  initial: { opacity: 0, y: 10 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.18, ease: [0.2, 0.8, 0.2, 1] },
};

const StatusBadge = ({ status, dataTestId }) => {
  const variant =
    status === "PASS"
      ? "secondary"
      : status === "FAIL"
        ? "destructive"
        : "outline";

  return (
    <Badge data-testid={dataTestId} variant={variant} className="uppercase tracking-wide text-[11px]">
      {status || "--"}
    </Badge>
  );
};

const CompanySwitcher = ({ companies, activeCompanyId, onChange }) => (
  <div className="w-full">
    <Label className="text-xs text-muted-foreground">Empresa ativa</Label>
    <Select value={activeCompanyId || ""} onValueChange={onChange}>
      <SelectTrigger data-testid="company-switcher-trigger" className="mt-1 bg-card">
        <SelectValue placeholder="Selecione uma empresa" />
      </SelectTrigger>
      <SelectContent>
        {companies.map((company) => (
          <SelectItem
            key={company.id}
            value={company.id}
            data-testid={`company-switcher-option-${company.id}`}
          >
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
      <div className="rounded-xl border bg-card p-4">
        <div className="mb-3 flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-primary" />
          <p className="font-semibold tracking-tight">ERP Fiscal Brasil</p>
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
              data-testid={`sidebar-link-${item.label.toLowerCase().replace(/\s+/g, "-")}`}
              className={({ isActive }) =>
                `flex items-center gap-2 rounded-lg border px-3 py-2 text-sm transition-colors ${
                  isActive
                    ? "bg-primary text-primary-foreground border-primary"
                    : "bg-card hover:bg-accent hover:text-accent-foreground"
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {item.label}
            </NavLink>
          );
        })}
      </nav>

      <Card className="mt-auto border-dashed">
        <CardContent className="p-4">
          <div className="flex items-start gap-2 text-xs text-muted-foreground">
            <Cable className="mt-0.5 h-4 w-4" />
            <p>
              Status operacional visível por teste. Sem credenciais, os fluxos ficam em
              <strong> BLOCKED</strong> com instruções.
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );

  return (
    <div className="erp-shell min-h-screen bg-background text-foreground">
      <div className="erp-noise-overlay" />
      <header className="sticky top-0 z-30 border-b bg-background/95 backdrop-blur">
        <div className="mx-auto flex max-w-[1400px] items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <Sheet open={openMenu} onOpenChange={setOpenMenu}>
              <SheetTrigger asChild>
                <Button
                  variant="outline"
                  size="icon"
                  className="lg:hidden"
                  data-testid="mobile-menu-button"
                >
                  <Menu className="h-4 w-4" />
                </Button>
              </SheetTrigger>
              <SheetContent side="left" className="w-[300px]">
                <SheetHeader>
                  <SheetTitle>Navegação</SheetTitle>
                </SheetHeader>
                <div className="mt-4 h-[90%]">
                  <SidebarBody isMobile />
                </div>
              </SheetContent>
            </Sheet>
            <div>
              <p className="text-sm font-semibold">Operação fiscal multiempresa</p>
              <p className="text-xs text-muted-foreground">
                NFS-e municipal (Petrolina/Juazeiro) + Emissor Nacional
              </p>
            </div>
          </div>
          <Badge variant="outline" data-testid="operational-status-banner">
            Ambiente seguro · sem exposição de segredos
          </Badge>
        </div>
      </header>

      <div className="mx-auto grid max-w-[1400px] grid-cols-1 gap-6 px-4 py-6 sm:px-6 lg:grid-cols-[280px_1fr] lg:px-8">
        <aside className="hidden lg:block">
          <SidebarBody />
        </aside>
        <main>{children}</main>
      </div>
    </div>
  );
};

const DashboardPage = ({ activeCompanyId }) => {
  const [audits, setAudits] = useState([]);

  useEffect(() => {
    if (!activeCompanyId) return;
    const run = async () => {
      try {
        const { data } = await api.get(`/audit-logs?company_id=${activeCompanyId}&limit=100`);
        setAudits(data);
      } catch (error) {
        toast.error(getApiErrorMessage(error));
      }
    };
    run();
  }, [activeCompanyId]);

  const kpis = useMemo(() => {
    const pass = audits.filter((a) => a.status === "PASS").length;
    const fail = audits.filter((a) => a.status === "FAIL").length;
    const blocked = audits.filter((a) => a.status === "BLOCKED").length;
    return {
      total: audits.length,
      pass,
      fail,
      blocked,
    };
  }, [audits]);

  if (!activeCompanyId) {
    return (
      <Alert>
        <AlertTitle>Selecione uma empresa</AlertTitle>
        <AlertDescription>
          Para visualizar indicadores e executar testes fiscais, selecione a empresa ativa na
          barra lateral.
        </AlertDescription>
      </Alert>
    );
  }

  return (
    <div className="space-y-4">
      <motion.div {...motionCard} className="grid grid-cols-1 gap-4 md:grid-cols-4">
        <Card data-testid="kpi-total-testes">
          <CardHeader className="pb-2">
            <CardDescription>Total de testes</CardDescription>
            <CardTitle className="text-2xl tabular-nums">{kpis.total}</CardTitle>
          </CardHeader>
        </Card>
        <Card data-testid="kpi-pass">
          <CardHeader className="pb-2">
            <CardDescription>Sucesso</CardDescription>
            <CardTitle className="text-2xl tabular-nums text-emerald-700">{kpis.pass}</CardTitle>
          </CardHeader>
        </Card>
        <Card data-testid="kpi-fail">
          <CardHeader className="pb-2">
            <CardDescription>Falhas</CardDescription>
            <CardTitle className="text-2xl tabular-nums text-red-700">{kpis.fail}</CardTitle>
          </CardHeader>
        </Card>
        <Card data-testid="kpi-blocked">
          <CardHeader className="pb-2">
            <CardDescription>Bloqueados</CardDescription>
            <CardTitle className="text-2xl tabular-nums text-amber-700">{kpis.blocked}</CardTitle>
          </CardHeader>
        </Card>
      </motion.div>

      <motion.div {...motionCard}>
        <Card>
          <CardHeader>
            <CardTitle>Últimos eventos de auditoria</CardTitle>
            <CardDescription>
              Rastreabilidade de testes e operações fiscais por correlationId.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ScrollArea className="h-[320px]">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Quando</TableHead>
                    <TableHead>Provedor</TableHead>
                    <TableHead>Ação</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>CorrelationId</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {audits.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={5} className="text-center text-muted-foreground">
                        Sem eventos no momento.
                      </TableCell>
                    </TableRow>
                  ) : (
                    audits.slice(0, 20).map((row) => (
                      <TableRow key={row.id} data-testid={`dashboard-audit-row-${row.id}`}>
                        <TableCell>{new Date(row.created_at).toLocaleString("pt-BR")}</TableCell>
                        <TableCell>{row.provider}</TableCell>
                        <TableCell>{row.action}</TableCell>
                        <TableCell>
                          <StatusBadge status={row.status} dataTestId={`dashboard-status-${row.id}`} />
                        </TableCell>
                        <TableCell className="font-mono text-xs">{row.correlation_id}</TableCell>
                      </TableRow>
                    ))
                  )}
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

  const loadCompanies = async () => {
    const { data } = await api.get("/companies");
    setCompanies(data);
  };

  useEffect(() => {
    loadCompanies();
  }, []);

  const submit = form.handleSubmit(async (values) => {
    try {
      setSubmitting(true);
      await api.post("/companies", values);
      toast.success("Empresa cadastrada com sucesso");
      form.reset({
        razao_social: "",
        cnpj: "",
        regime_tributario: values.regime_tributario,
        municipio: "",
        uf: "",
      });
      await loadCompanies();
      onCompanyCreated?.();
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setSubmitting(false);
    }
  });

  return (
    <div className="grid grid-cols-1 gap-4 xl:grid-cols-[420px_1fr]">
      <motion.div {...motionCard}>
        <Card>
          <CardHeader>
            <CardTitle>Nova empresa</CardTitle>
            <CardDescription>
              Cadastro multiempresa para segregação fiscal e operacional.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form className="space-y-3" onSubmit={submit}>
              <div>
                <Label htmlFor="razao_social">Razão Social</Label>
                <Input id="razao_social" data-testid="company-razao-social-input" {...form.register("razao_social")} />
              </div>
              <div>
                <Label htmlFor="cnpj">CNPJ</Label>
                <Input id="cnpj" data-testid="company-cnpj-input" {...form.register("cnpj")} />
              </div>
              <div>
                <Label>Regime Tributário</Label>
                <Select
                  value={form.watch("regime_tributario")}
                  onValueChange={(value) => form.setValue("regime_tributario", value)}
                >
                  <SelectTrigger data-testid="company-regime-select" className="mt-1">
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
                  <Label htmlFor="municipio">Município</Label>
                  <Input id="municipio" data-testid="company-municipio-input" {...form.register("municipio")} />
                </div>
                <div>
                  <Label htmlFor="uf">UF</Label>
                  <Input id="uf" maxLength={2} data-testid="company-uf-input" {...form.register("uf")} />
                </div>
              </div>

              <Button data-testid="company-save-button" className="w-full" disabled={submitting}>
                {submitting ? "Salvando..." : "Salvar empresa"}
              </Button>
            </form>
          </CardContent>
        </Card>
      </motion.div>

      <motion.div {...motionCard}>
        <Card>
          <CardHeader>
            <CardTitle>Empresas cadastradas</CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Razão Social</TableHead>
                  <TableHead>CNPJ</TableHead>
                  <TableHead>Regime</TableHead>
                  <TableHead>Município/UF</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {companies.map((company) => (
                  <TableRow key={company.id} data-testid={`company-row-${company.id}`}>
                    <TableCell>{company.razao_social}</TableCell>
                    <TableCell>{company.cnpj}</TableCell>
                    <TableCell>{company.regime_tributario}</TableCell>
                    <TableCell>{company.municipio}/{company.uf}</TableCell>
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
  description,
  activeCompanyId,
  schema,
  fields,
  endpoint,
  tableHeaders,
  rowRender,
  testIdPrefix,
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
    loadRows();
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
      <Alert>
        <AlertTitle>Selecione uma empresa</AlertTitle>
        <AlertDescription>
          É necessário selecionar uma empresa para cadastrar {title.toLowerCase()}.
        </AlertDescription>
      </Alert>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 xl:grid-cols-[420px_1fr]">
      <motion.div {...motionCard}>
        <Card>
          <CardHeader>
            <CardTitle>{title}</CardTitle>
            <CardDescription>{description}</CardDescription>
          </CardHeader>
          <CardContent>
            <form className="space-y-3" onSubmit={submit}>
              {fields.map((field) => (
                <div key={field.name}>
                  <Label htmlFor={field.name}>{field.label}</Label>
                  {field.type === "textarea" ? (
                    <Textarea
                      id={field.name}
                      data-testid={`${testIdPrefix}-${field.name}-input`}
                      {...form.register(field.name)}
                    />
                  ) : (
                    <Input
                      id={field.name}
                      type={field.type || "text"}
                      step={field.step}
                      data-testid={`${testIdPrefix}-${field.name}-input`}
                      {...form.register(field.name)}
                    />
                  )}
                </div>
              ))}
              <Button data-testid={`${testIdPrefix}-save-button`} className="w-full" disabled={loading}>
                {loading ? "Salvando..." : `Salvar ${title.toLowerCase()}`}
              </Button>
            </form>
          </CardContent>
        </Card>
      </motion.div>

      <motion.div {...motionCard}>
        <Card>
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
              <TableBody>
                {rows.length === 0 ? (
                  <TableRow>
                    <TableCell className="text-muted-foreground" colSpan={tableHeaders.length}>
                      Nenhum registro para esta empresa.
                    </TableCell>
                  </TableRow>
                ) : (
                  rows.map((row) => rowRender(row))
                )}
              </TableBody>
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
    <Card className="mt-4" data-testid="integration-test-result">
      <CardHeader>
        <div className="flex items-center justify-between gap-3">
          <div>
            <CardTitle className="text-base">Resultado do teste</CardTitle>
            <CardDescription>{result.message}</CardDescription>
          </div>
          <StatusBadge status={result.status} dataTestId="integration-test-status-badge" />
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex items-center justify-between rounded-lg border bg-secondary/40 px-3 py-2">
          <div>
            <p className="text-xs text-muted-foreground">CorrelationId</p>
            <p className="font-mono text-xs" data-testid="integration-test-correlation-id">
              {result.correlation_id}
            </p>
          </div>
          <Button
            variant="outline"
            size="sm"
            data-testid="integration-test-copy-correlation-button"
            onClick={() => {
              navigator.clipboard.writeText(result.correlation_id);
              toast.success("CorrelationId copiado");
            }}
          >
            <Copy className="mr-1 h-4 w-4" /> Copiar
          </Button>
        </div>
        <pre className="max-h-[220px] overflow-auto rounded-lg border bg-card p-3 text-xs">
          {JSON.stringify(result.details || {}, null, 2)}
        </pre>
      </CardContent>
    </Card>
  );
};

const NfseConfigPage = ({ activeCompanyId }) => {
  const [loadingConfig, setLoadingConfig] = useState(false);
  const [runningAction, setRunningAction] = useState("");
  const [lastResult, setLastResult] = useState(null);
  const [juazeiroFile, setJuazeiroFile] = useState(null);
  const [juazeiroCertPassword, setJuazeiroCertPassword] = useState("");
  const [nacionalFile, setNacionalFile] = useState(null);
  const [nacionalCertPassword, setNacionalCertPassword] = useState("");
  const [cityCode, setCityCode] = useState("2611101");

  const petrolinaForm = useForm({
    resolver: zodResolver(petrolinaSchema),
    defaultValues: { login_municipal: "", senha_municipal: "", login_endpoint: "" },
  });
  const juazeiroForm = useForm({
    resolver: zodResolver(juazeiroSchema),
    defaultValues: { login_municipal: "", senha_municipal: "", certificate_id: "" },
  });
  const nacionalForm = useForm({
    resolver: zodResolver(nacionalSchema),
    defaultValues: { environment: "producao_restrita", certificate_id: "" },
  });

  const loadConfig = useCallback(async () => {
    if (!activeCompanyId) return;
    try {
      setLoadingConfig(true);
      const { data } = await api.get(`/nfse/config/${activeCompanyId}`);

      if (data?.petrolina) {
        petrolinaForm.setValue("login_municipal", data.petrolina.login_municipal || "");
        petrolinaForm.setValue("login_endpoint", data.petrolina.login_endpoint || "");
      }
      if (data?.juazeiro_webiss) {
        juazeiroForm.setValue("login_municipal", data.juazeiro_webiss.login_municipal || "");
        juazeiroForm.setValue("certificate_id", data.juazeiro_webiss.certificate_id || "");
      }
      if (data?.emissor_nacional) {
        nacionalForm.setValue(
          "environment",
          data.emissor_nacional.environment || "producao_restrita",
        );
        nacionalForm.setValue("certificate_id", data.emissor_nacional.certificate_id || "");
      }
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setLoadingConfig(false);
    }
  }, [activeCompanyId, nacionalForm, petrolinaForm, juazeiroForm]);

  useEffect(() => {
    loadConfig();
  }, [loadConfig]);

  const executeAction = async (actionId, actionFn) => {
    try {
      setRunningAction(actionId);
      const result = await actionFn();
      setLastResult(result);
      if (result.status === "PASS") toast.success(result.message);
      else if (result.status === "BLOCKED") toast.warning(result.message);
      else toast.error(result.message);
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setRunningAction("");
    }
  };

  const savePetrolina = petrolinaForm.handleSubmit(async (values) => {
    await api.put("/nfse/petrolina/config", { ...values, company_id: activeCompanyId });
    toast.success("Configuração Petrolina salva");
    await loadConfig();
  });

  const saveJuazeiro = juazeiroForm.handleSubmit(async (values) => {
    await api.put("/nfse/juazeiro/config", { ...values, company_id: activeCompanyId });
    toast.success("Configuração Juazeiro salva");
    await loadConfig();
  });

  const saveNacional = nacionalForm.handleSubmit(async (values) => {
    await api.put("/nfse/nacional/config", { ...values, company_id: activeCompanyId });
    toast.success("Configuração Emissor Nacional salva");
    await loadConfig();
  });

  const uploadCertificate = async ({ provider, file, certPassword, setCertificateId }) => {
    if (!activeCompanyId || !file || !certPassword) {
      toast.warning("Selecione arquivo .pfx/.p12 e informe senha do certificado");
      return;
    }

    const formData = new FormData();
    formData.append("company_id", activeCompanyId);
    formData.append("provider", provider);
    formData.append("cert_password", certPassword);
    formData.append("persist_password", "true");
    formData.append("file", file);

    const { data } = await api.post("/nfse/certificates/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });

    setCertificateId(data.certificate_id);
    toast.success("Certificado A1 validado e vinculado");
  };

  if (!activeCompanyId) {
    return (
      <Alert>
        <AlertTitle>Selecione uma empresa</AlertTitle>
        <AlertDescription>
          A configuração NFS-e é feita por empresa. Selecione uma empresa ativa para continuar.
        </AlertDescription>
      </Alert>
    );
  }

  return (
    <div className="space-y-4">
      <motion.div {...motionCard}>
        <Card>
          <CardHeader>
            <CardTitle>Configuração NFS-e por provedor</CardTitle>
            <CardDescription>
              Fluxos sem credenciais retornam estado <strong>BLOCKED</strong> com próximos passos.
              Regras fiscais podem variar por município/UF e devem ser validadas com contador.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {loadingConfig ? (
              <p className="text-sm text-muted-foreground">Carregando configurações...</p>
            ) : (
              <Tabs defaultValue="petrolina" data-testid="nfse-provider-tabs">
                <TabsList className="w-full justify-start overflow-auto">
                  <TabsTrigger value="petrolina" data-testid="nfse-provider-tab-petrolina">
                    Petrolina/PE
                  </TabsTrigger>
                  <TabsTrigger value="juazeiro" data-testid="nfse-provider-tab-juazeiro">
                    Juazeiro/BA (WebISS)
                  </TabsTrigger>
                  <TabsTrigger value="nacional" data-testid="nfse-provider-tab-nacional">
                    Emissor Nacional
                  </TabsTrigger>
                </TabsList>

                <TabsContent value="petrolina">
                  <Card data-testid="provider-config-card-petrolina">
                    <CardHeader>
                      <CardTitle className="text-base">Petrolina/PE</CardTitle>
                      <CardDescription>
                        Login municipal, senha municipal e teste de conexão. Certificado não obrigatório.
                      </CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-3">
                      <form className="grid gap-3 md:grid-cols-2" onSubmit={savePetrolina}>
                        <div>
                          <Label>Login municipal</Label>
                          <Input
                            data-testid="petrolina-login-input"
                            {...petrolinaForm.register("login_municipal")}
                          />
                        </div>
                        <div>
                          <Label>Senha municipal</Label>
                          <Input
                            type="password"
                            data-testid="petrolina-password-input"
                            {...petrolinaForm.register("senha_municipal")}
                          />
                        </div>
                        <div className="md:col-span-2">
                          <Label>Endpoint de login (opcional)</Label>
                          <Input
                            data-testid="petrolina-login-endpoint-input"
                            placeholder="https://..."
                            {...petrolinaForm.register("login_endpoint")}
                          />
                        </div>
                        <div className="md:col-span-2 flex gap-2">
                          <Button data-testid="petrolina-save-config-button" type="submit">
                            Salvar configuração
                          </Button>
                          <Button
                            type="button"
                            variant="secondary"
                            data-testid="petrolina-test-connection-button"
                            disabled={runningAction === "petrolina-test"}
                            onClick={() =>
                              executeAction("petrolina-test", async () => {
                                const { data } = await api.post("/nfse/petrolina/test-connection", {
                                  company_id: activeCompanyId,
                                });
                                return data;
                              })
                            }
                          >
                            {runningAction === "petrolina-test" ? "Executando..." : "Testar conexão"}
                          </Button>
                        </div>
                      </form>
                    </CardContent>
                  </Card>
                </TabsContent>

                <TabsContent value="juazeiro">
                  <Card data-testid="provider-config-card-juazeiro">
                    <CardHeader>
                      <CardTitle className="text-base">Juazeiro/BA - WebISS</CardTitle>
                      <CardDescription>
                        Upload A1, senha do certificado, login/senha municipal e testes operacionais.
                      </CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-4">
                      <div className="rounded-xl border bg-secondary/40 p-3">
                        <Label>Upload certificado A1 (.pfx/.p12)</Label>
                        <div className="mt-2 grid gap-2 md:grid-cols-[1fr_220px_auto]">
                          <Input
                            type="file"
                            accept=".pfx,.p12"
                            data-testid="juazeiro-a1-upload-input"
                            onChange={(e) => setJuazeiroFile(e.target.files?.[0] || null)}
                          />
                          <Input
                            type="password"
                            placeholder="Senha do certificado"
                            value={juazeiroCertPassword}
                            data-testid="juazeiro-a1-password-input"
                            onChange={(e) => setJuazeiroCertPassword(e.target.value)}
                          />
                          <Button
                            type="button"
                            data-testid="juazeiro-upload-cert-button"
                            onClick={async () => {
                              await uploadCertificate({
                                provider: "juazeiro_webiss",
                                file: juazeiroFile,
                                certPassword: juazeiroCertPassword,
                                setCertificateId: (id) => juazeiroForm.setValue("certificate_id", id),
                              });
                            }}
                          >
                            Enviar A1
                          </Button>
                        </div>
                        <p className="mt-1 text-xs text-muted-foreground">
                          Certificado é armazenado criptografado no backend. Senha não aparece em logs.
                        </p>
                      </div>

                      <form className="grid gap-3 md:grid-cols-2" onSubmit={saveJuazeiro}>
                        <div>
                          <Label>Login municipal</Label>
                          <Input
                            data-testid="juazeiro-login-input"
                            {...juazeiroForm.register("login_municipal")}
                          />
                        </div>
                        <div>
                          <Label>Senha municipal</Label>
                          <Input
                            type="password"
                            data-testid="juazeiro-password-input"
                            {...juazeiroForm.register("senha_municipal")}
                          />
                        </div>
                        <div className="md:col-span-2">
                          <Label>ID do certificado</Label>
                          <Input
                            data-testid="juazeiro-certificate-id-input"
                            {...juazeiroForm.register("certificate_id")}
                          />
                        </div>
                        <div className="md:col-span-2 flex flex-wrap gap-2">
                          <Button data-testid="juazeiro-save-config-button" type="submit">
                            Salvar configuração
                          </Button>
                          <Button
                            type="button"
                            variant="secondary"
                            data-testid="juazeiro-test-certificate-button"
                            disabled={runningAction === "jua-cert"}
                            onClick={() =>
                              executeAction("jua-cert", async () => {
                                const { data } = await api.post("/nfse/juazeiro/test-certificate", {
                                  company_id: activeCompanyId,
                                  certificate_password: juazeiroCertPassword || undefined,
                                });
                                return data;
                              })
                            }
                          >
                            {runningAction === "jua-cert" ? "Executando..." : "Testar certificado"}
                          </Button>
                          <Button
                            type="button"
                            variant="secondary"
                            data-testid="juazeiro-test-webiss-login-button"
                            disabled={runningAction === "jua-login"}
                            onClick={() =>
                              executeAction("jua-login", async () => {
                                const { data } = await api.post("/nfse/juazeiro/test-webiss-login", {
                                  company_id: activeCompanyId,
                                });
                                return data;
                              })
                            }
                          >
                            {runningAction === "jua-login" ? "Executando..." : "Testar login WebISS"}
                          </Button>
                          <Button
                            type="button"
                            variant="secondary"
                            data-testid="juazeiro-test-homolog-issue-button"
                            disabled={runningAction === "jua-issue"}
                            onClick={() =>
                              executeAction("jua-issue", async () => {
                                const { data } = await api.post("/nfse/juazeiro/test-homolog-issue", {
                                  company_id: activeCompanyId,
                                  certificate_password: juazeiroCertPassword || undefined,
                                });
                                return data;
                              })
                            }
                          >
                            {runningAction === "jua-issue"
                              ? "Executando..."
                              : "Testar emissão em homologação"}
                          </Button>
                        </div>
                      </form>
                    </CardContent>
                  </Card>
                </TabsContent>

                <TabsContent value="nacional">
                  <Card data-testid="provider-config-card-nacional">
                    <CardHeader>
                      <CardTitle className="text-base">Emissor Nacional NFS-e</CardTitle>
                      <CardDescription>
                        Upload A1, ambiente (Produção Restrita/Produção), teste de certificado e consulta de
                        parâmetros municipais.
                      </CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-4">
                      <div className="rounded-xl border bg-secondary/40 p-3">
                        <Label>Upload certificado A1 (.pfx/.p12)</Label>
                        <div className="mt-2 grid gap-2 md:grid-cols-[1fr_220px_auto]">
                          <Input
                            type="file"
                            accept=".pfx,.p12"
                            data-testid="nacional-a1-upload-input"
                            onChange={(e) => setNacionalFile(e.target.files?.[0] || null)}
                          />
                          <Input
                            type="password"
                            placeholder="Senha do certificado"
                            value={nacionalCertPassword}
                            data-testid="nacional-a1-password-input"
                            onChange={(e) => setNacionalCertPassword(e.target.value)}
                          />
                          <Button
                            type="button"
                            data-testid="nacional-upload-cert-button"
                            onClick={async () => {
                              await uploadCertificate({
                                provider: "emissor_nacional",
                                file: nacionalFile,
                                certPassword: nacionalCertPassword,
                                setCertificateId: (id) => nacionalForm.setValue("certificate_id", id),
                              });
                            }}
                          >
                            Enviar A1
                          </Button>
                        </div>
                      </div>

                      <form className="grid gap-3 md:grid-cols-2" onSubmit={saveNacional}>
                        <div>
                          <Label>Ambiente</Label>
                          <Select
                            value={nacionalForm.watch("environment")}
                            onValueChange={(value) => nacionalForm.setValue("environment", value)}
                          >
                            <SelectTrigger data-testid="emissor-nacional-environment-select">
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="producao_restrita">Produção Restrita</SelectItem>
                              <SelectItem value="producao">Produção</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                        <div>
                          <Label>ID do certificado</Label>
                          <Input
                            data-testid="nacional-certificate-id-input"
                            {...nacionalForm.register("certificate_id")}
                          />
                        </div>
                        <div className="md:col-span-2 flex flex-wrap gap-2">
                          <Button data-testid="nacional-save-config-button" type="submit">
                            Salvar configuração
                          </Button>
                          <Button
                            type="button"
                            variant="secondary"
                            data-testid="nacional-test-certificate-button"
                            disabled={runningAction === "nac-cert"}
                            onClick={() =>
                              executeAction("nac-cert", async () => {
                                const { data } = await api.post("/nfse/nacional/test-certificate", {
                                  company_id: activeCompanyId,
                                  certificate_password: nacionalCertPassword || undefined,
                                });
                                return data;
                              })
                            }
                          >
                            {runningAction === "nac-cert" ? "Executando..." : "Testar certificado"}
                          </Button>
                        </div>
                        <div className="md:col-span-2 grid gap-2 md:grid-cols-[1fr_auto]">
                          <Input
                            value={cityCode}
                            onChange={(e) => setCityCode(e.target.value)}
                            placeholder="Código IBGE do município"
                            data-testid="nacional-city-code-input"
                          />
                          <Button
                            type="button"
                            variant="secondary"
                            data-testid="nacional-consult-municipal-params-button"
                            disabled={runningAction === "nac-params"}
                            onClick={() =>
                              executeAction("nac-params", async () => {
                                const env = nacionalForm.getValues("environment");
                                const { data } = await api.get(
                                  `/nfse/nacional/municipal-params?company_id=${activeCompanyId}&city=${cityCode}&environment=${env}`,
                                );
                                return data;
                              })
                            }
                          >
                            {runningAction === "nac-params"
                              ? "Executando..."
                              : "Consultar parâmetros municipais"}
                          </Button>
                        </div>
                      </form>
                    </CardContent>
                  </Card>
                </TabsContent>
              </Tabs>
            )}
          </CardContent>
        </Card>
      </motion.div>

      <TestResultPanel result={lastResult} />
    </div>
  );
};

const AuditPage = ({ activeCompanyId }) => {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    if (!activeCompanyId) return;
    try {
      setLoading(true);
      const { data } = await api.get(`/audit-logs?company_id=${activeCompanyId}&limit=200`);
      setRows(data);
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setLoading(false);
    }
  }, [activeCompanyId]);

  useEffect(() => {
    load();
  }, [load]);

  if (!activeCompanyId) {
    return (
      <Alert>
        <AlertTitle>Selecione uma empresa</AlertTitle>
        <AlertDescription>
          A trilha de auditoria é segmentada por empresa para rastreabilidade fiscal.
        </AlertDescription>
      </Alert>
    );
  }

  return (
    <motion.div {...motionCard}>
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between gap-2">
            <div>
              <CardTitle>Auditoria de eventos fiscais</CardTitle>
              <CardDescription>
                Logs seguros com payload redigido, status e correlationId.
              </CardDescription>
            </div>
            <Button variant="outline" data-testid="audit-reload-button" onClick={load}>
              Recarregar
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <p className="text-sm text-muted-foreground">Carregando auditoria...</p>
          ) : (
            <ScrollArea className="h-[560px]">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Quando</TableHead>
                    <TableHead>Provedor</TableHead>
                    <TableHead>Ação</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>CorrelationId</TableHead>
                    <TableHead>Mensagem</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {rows.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={6} className="text-muted-foreground">
                        Nenhum evento encontrado.
                      </TableCell>
                    </TableRow>
                  ) : (
                    rows.map((row) => (
                      <TableRow key={row.id} data-testid="audit-event-row">
                        <TableCell>{new Date(row.created_at).toLocaleString("pt-BR")}</TableCell>
                        <TableCell>{row.provider}</TableCell>
                        <TableCell>{row.action}</TableCell>
                        <TableCell>
                          <StatusBadge status={row.status} dataTestId={`audit-status-${row.id}`} />
                        </TableCell>
                        <TableCell className="font-mono text-xs" data-testid="audit-event-correlation-id">
                          {row.correlation_id}
                        </TableCell>
                        <TableCell>{row.message}</TableCell>
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>
            </ScrollArea>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
};

function App() {
  const [companies, setCompanies] = useState([]);
  const [activeCompanyId, setActiveCompanyId] = useState("");

  const refreshCompanies = useCallback(async () => {
    try {
      const { data } = await api.get("/companies");
      setCompanies(data);
      if (data.length > 0) {
        setActiveCompanyId((previous) => previous || data[0].id);
      }
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }, []);

  useEffect(() => {
    refreshCompanies();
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
          <Route
            path="/empresas"
            element={<CompaniesPage onCompanyCreated={refreshCompanies} />}
          />
          <Route
            path="/clientes"
            element={
              <GenericEntityPage
                title="Cliente"
                description="Cadastro de tomadores para operações de NFS-e."
                activeCompanyId={activeCompanyId}
                schema={customerSchema}
                endpoint="customers"
                testIdPrefix="customer"
                fields={[
                  { name: "nome", label: "Nome/Razão Social" },
                  { name: "documento", label: "CPF/CNPJ" },
                  { name: "email", label: "E-mail" },
                ]}
                tableHeaders={["Nome", "Documento", "E-mail"]}
                rowRender={(row) => (
                  <TableRow key={row.id} data-testid={`customer-row-${row.id}`}>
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
                description="Cadastro de serviços e códigos municipais para futura emissão."
                activeCompanyId={activeCompanyId}
                schema={serviceSchema}
                endpoint="services"
                testIdPrefix="service"
                fields={[
                  { name: "nome", label: "Descrição do serviço" },
                  { name: "codigo_servico_municipal", label: "Código municipal" },
                  { name: "valor_unitario", label: "Valor unitário", type: "number", step: "0.01" },
                ]}
                tableHeaders={["Serviço", "Código", "Valor"]}
                rowRender={(row) => (
                  <TableRow key={row.id} data-testid={`service-row-${row.id}`}>
                    <TableCell>{row.nome}</TableCell>
                    <TableCell>{row.codigo_servico_municipal || "-"}</TableCell>
                    <TableCell className="tabular-nums">
                      R$ {Number(row.valor_unitario).toFixed(2)}
                    </TableCell>
                  </TableRow>
                )}
              />
            }
          />
          <Route path="/nfse" element={<NfseConfigPage activeCompanyId={activeCompanyId} />} />
          <Route path="/auditoria" element={<AuditPage activeCompanyId={activeCompanyId} />} />
        </Routes>
      </AppShell>

      <Toaster position="top-right" richColors />
    </BrowserRouter>
  );
}

export default App;
