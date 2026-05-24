{
  "design_personality": {
    "brand_attributes": [
      "confiável (fiscal/contábil)",
      "operacional e objetivo",
      "calmo e profissional",
      "auditável e transparente",
      "mobile-first sem perder densidade de dados"
    ],
    "visual_style": {
      "primary_style": "Swiss + Bento Grid (cards modulares) com toques de 'monitoring dashboard' (status/health)",
      "secondary_style": "Warm-neutral surfaces (sand) + teal institucional; micro-textura (grain) para evitar visual chapado",
      "do_not": [
        "layouts centralizados tipo landing",
        "gradientes escuros/saturados (especialmente roxo/rosa)",
        "excesso de sombras pesadas",
        "UI muito colorida (status colors só para estados)"
      ]
    }
  },
  "typography": {
    "google_fonts": {
      "display": {
        "family": "Space Grotesk",
        "weights": [500, 600, 700],
        "usage": "títulos de páginas, KPIs, cabeçalhos de cards"
      },
      "body": {
        "family": "Work Sans",
        "weights": [400, 500, 600],
        "usage": "texto, labels, tabelas, formulários"
      },
      "mono": {
        "family": "IBM Plex Mono",
        "weights": [400, 500],
        "usage": "correlationId, IDs, hashes, trechos de XML (quando exibidos)"
      }
    },
    "tailwind_mapping": {
      "font_display": "font-[\"Space_Grotesk\",ui-sans-serif,system-ui]",
      "font_body": "font-[\"Work_Sans\",ui-sans-serif,system-ui]",
      "font_mono": "font-[\"IBM_Plex_Mono\",ui-monospace,SFMono-Regular]"
    },
    "type_scale": {
      "h1": "text-4xl sm:text-5xl lg:text-6xl font-semibold tracking-tight",
      "h2": "text-base md:text-lg font-medium text-muted-foreground",
      "section_title": "text-lg font-semibold",
      "card_title": "text-sm font-semibold",
      "body": "text-sm md:text-base",
      "small": "text-xs text-muted-foreground"
    },
    "numbers": {
      "kpi": "text-2xl md:text-3xl font-semibold tabular-nums",
      "table": "tabular-nums"
    }
  },
  "color_system": {
    "notes": [
      "Evitar roxo (regra para apps de AI/chat; aqui é ERP fiscal, mas manter paleta institucional teal/sand).",
      "Status colors devem ser discretas e usadas em badges/ícones, não em fundos grandes.",
      "Gradientes apenas decorativos e no máximo 20% do viewport (hero do dashboard)."
    ],
    "tokens_hsl_for_shadcn": {
      "light": {
        "background": "38 33% 96%",
        "foreground": "210 18% 14%",
        "card": "40 33% 98%",
        "card-foreground": "210 18% 14%",
        "popover": "40 33% 98%",
        "popover-foreground": "210 18% 14%",
        "primary": "174 74% 28%",
        "primary-foreground": "0 0% 98%",
        "secondary": "36 24% 92%",
        "secondary-foreground": "210 18% 14%",
        "muted": "36 24% 92%",
        "muted-foreground": "210 10% 40%",
        "accent": "174 35% 90%",
        "accent-foreground": "174 74% 18%",
        "destructive": "6 72% 45%",
        "destructive-foreground": "0 0% 98%",
        "border": "34 18% 84%",
        "input": "34 18% 84%",
        "ring": "174 74% 28%",
        "radius": "0.75rem"
      },
      "dark_optional": {
        "background": "210 18% 10%",
        "foreground": "0 0% 98%",
        "card": "210 18% 12%",
        "card-foreground": "0 0% 98%",
        "popover": "210 18% 12%",
        "popover-foreground": "0 0% 98%",
        "primary": "174 60% 45%",
        "primary-foreground": "210 18% 10%",
        "secondary": "210 14% 18%",
        "secondary-foreground": "0 0% 98%",
        "muted": "210 14% 18%",
        "muted-foreground": "210 10% 70%",
        "accent": "174 22% 20%",
        "accent-foreground": "0 0% 98%",
        "destructive": "6 62% 40%",
        "destructive-foreground": "0 0% 98%",
        "border": "210 14% 20%",
        "input": "210 14% 20%",
        "ring": "174 60% 45%",
        "radius": "0.75rem"
      }
    },
    "hex_reference": {
      "teal_600": "#0F766E",
      "teal_700": "#0B5E59",
      "sand_bg": "#F3EBDD",
      "surface": "#FAF6EF",
      "graphite": "#1F2933",
      "border_warm": "#D4C8B8",
      "success": "#1F7A5A",
      "warning": "#B7791F",
      "error": "#B23A2F",
      "info": "#1E6A8A"
    },
    "allowed_gradients": {
      "hero_decorative_only": {
        "css": "radial-gradient(900px circle at 10% 10%, rgba(15,118,110,0.14), transparent 55%), radial-gradient(700px circle at 90% 20%, rgba(183,121,31,0.10), transparent 55%)",
        "usage": "apenas no topo do Dashboard (até ~18% da altura da viewport), atrás do header da página"
      }
    },
    "texture": {
      "noise_overlay": {
        "css": "background-image: url('https://images.pexels.com/photos/7599590/pexels-photo-7599590.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940'); background-size: cover; background-repeat: no-repeat; mix-blend-mode: multiply; opacity: 0.06;",
        "usage": "overlay absoluto em backgrounds grandes (não em cards)"
      }
    }
  },
  "layout_and_grid": {
    "app_shell": {
      "pattern": "Sidebar + Topbar + Content",
      "sidebar": {
        "width": "w-[280px] (desktop), Sheet/Drawer no mobile",
        "sections": [
          "Empresa ativa (switcher)",
          "Módulos: Dashboard, Empresas, Clientes, Serviços, Configuração NFS-e, Testes, Auditoria",
          "Status operacional (chip)"
        ]
      },
      "topbar": {
        "elements": [
          "Breadcrumb",
          "Busca (Command)",
          "Atalhos: Nova NFS-e / Testar integração",
          "Avatar + menu"
        ]
      }
    },
    "content_width": {
      "max": "max-w-[1200px] para páginas de formulário; tabelas podem ir até max-w-[1400px]",
      "padding": "px-4 sm:px-6 lg:px-8 py-6"
    },
    "bento_dashboard": {
      "grid": "grid grid-cols-1 md:grid-cols-12 gap-4",
      "cards": {
        "kpi_row": "md:col-span-12 grid grid-cols-2 lg:grid-cols-4 gap-4",
        "status_panel": "md:col-span-7",
        "activity_panel": "md:col-span-5",
        "tables": "md:col-span-12"
      }
    }
  },
  "components": {
    "component_path": {
      "shadcn": {
        "button": "/app/frontend/src/components/ui/button.jsx",
        "input": "/app/frontend/src/components/ui/input.jsx",
        "label": "/app/frontend/src/components/ui/label.jsx",
        "textarea": "/app/frontend/src/components/ui/textarea.jsx",
        "select": "/app/frontend/src/components/ui/select.jsx",
        "switch": "/app/frontend/src/components/ui/switch.jsx",
        "tabs": "/app/frontend/src/components/ui/tabs.jsx",
        "card": "/app/frontend/src/components/ui/card.jsx",
        "badge": "/app/frontend/src/components/ui/badge.jsx",
        "table": "/app/frontend/src/components/ui/table.jsx",
        "dialog": "/app/frontend/src/components/ui/dialog.jsx",
        "drawer": "/app/frontend/src/components/ui/drawer.jsx",
        "sheet": "/app/frontend/src/components/ui/sheet.jsx",
        "alert": "/app/frontend/src/components/ui/alert.jsx",
        "alert_dialog": "/app/frontend/src/components/ui/alert-dialog.jsx",
        "tooltip": "/app/frontend/src/components/ui/tooltip.jsx",
        "popover": "/app/frontend/src/components/ui/popover.jsx",
        "dropdown_menu": "/app/frontend/src/components/ui/dropdown-menu.jsx",
        "navigation_menu": "/app/frontend/src/components/ui/navigation-menu.jsx",
        "breadcrumb": "/app/frontend/src/components/ui/breadcrumb.jsx",
        "scroll_area": "/app/frontend/src/components/ui/scroll-area.jsx",
        "separator": "/app/frontend/src/components/ui/separator.jsx",
        "skeleton": "/app/frontend/src/components/ui/skeleton.jsx",
        "sonner": "/app/frontend/src/components/ui/sonner.jsx",
        "calendar": "/app/frontend/src/components/ui/calendar.jsx",
        "accordion": "/app/frontend/src/components/ui/accordion.jsx",
        "collapsible": "/app/frontend/src/components/ui/collapsible.jsx",
        "command": "/app/frontend/src/components/ui/command.jsx"
      }
    },
    "custom_components_to_create": [
      {
        "name": "CompanySwitcher",
        "purpose": "trocar empresa ativa (multiempresa) com busca",
        "build_with": ["Popover", "Command", "Avatar", "Badge"],
        "data_testids": ["company-switcher-trigger", "company-switcher-search-input", "company-switcher-option"]
      },
      {
        "name": "ProviderConfigCard",
        "purpose": "card de configuração por provedor (Petrolina/ Juazeiro/ Emissor Nacional) com estados bloqueados",
        "build_with": ["Card", "Tabs", "Input", "Button", "Alert"],
        "data_testids": ["provider-config-card", "provider-config-save-button"]
      },
      {
        "name": "CredentialField",
        "purpose": "campo sensível com máscara + botão revelar + helper text; nunca persistir no frontend",
        "build_with": ["Input", "Button", "Tooltip"],
        "data_testids": ["credential-field-input", "credential-field-toggle-visibility"]
      },
      {
        "name": "A1Upload",
        "purpose": "upload seguro do certificado A1 (pfx) + senha; mostrar status e validade (quando backend fornecer)",
        "build_with": ["Card", "Input", "Button", "Progress", "Alert"],
        "data_testids": ["a1-upload-input", "a1-password-input", "a1-test-button"]
      },
      {
        "name": "IntegrationTestRunner",
        "purpose": "executar testes por provedor com correlationId, logs e estados",
        "build_with": ["Card", "Button", "Badge", "ScrollArea", "Table", "Dialog"],
        "data_testids": ["integration-test-run-button", "integration-test-correlation-id", "integration-test-result"]
      },
      {
        "name": "AuditTimeline",
        "purpose": "linha do tempo de eventos fiscais/operacionais com filtros",
        "build_with": ["Card", "Badge", "Select", "ScrollArea", "Collapsible"],
        "data_testids": ["audit-timeline", "audit-filter-select", "audit-event-row"]
      },
      {
        "name": "OperationalStatusBanner",
        "purpose": "status operacional (SEFAZ/Prefeitura/Emissor Nacional) com última sincronização",
        "build_with": ["Alert", "Badge", "Tooltip"],
        "data_testids": ["operational-status-banner"]
      }
    ],
    "buttons": {
      "shape": "rounded-lg (8–12px) com altura confortável",
      "variants": {
        "primary": "bg-primary text-primary-foreground hover:bg-[color:var(--primary-hover)]",
        "secondary": "bg-secondary text-secondary-foreground hover:bg-secondary/80",
        "ghost": "hover:bg-accent hover:text-accent-foreground",
        "destructive": "bg-destructive text-destructive-foreground hover:bg-destructive/90"
      },
      "sizes": {
        "sm": "h-8 px-3 text-sm",
        "md": "h-10 px-4",
        "lg": "h-11 px-5"
      },
      "interaction": {
        "hover": "shadow-sm + leve translateY(-1px) apenas em botões primários",
        "press": "active:scale-[0.98]",
        "focus": "focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
      }
    },
    "forms": {
      "pattern": "Form sections em Cards com títulos e helper text; campos agrupados por contexto fiscal",
      "field_spacing": "space-y-2 por campo; seções space-y-6",
      "validation": "mensagens curtas e acionáveis; nunca exibir payloads/segredos"
    },
    "tables": {
      "pattern": "Table com header sticky em ScrollArea; filtros em linha acima",
      "row_density": "py-3 (default), opção compacta py-2",
      "empty_state": "Card com ícone + instrução para ativar credenciais/rodar teste"
    },
    "status_badges": {
      "mapping": {
        "ok": "Badge variant=secondary + text-success",
        "warning": "Badge variant=secondary + text-warning",
        "error": "Badge variant=destructive",
        "blocked": "Badge variant=outline + text-muted-foreground"
      },
      "rule": "não usar fundos grandes coloridos; apenas chips e ícones"
    }
  },
  "page_blueprints": {
    "dashboard": {
      "sections": [
        "Header com breadcrumb + seletor de empresa + CTA 'Testar integração'",
        "KPI cards: Emissões hoje, Falhas 24h, Pendências, Último lote",
        "Painel Status Operacional (por provedor) + última verificação",
        "Atividade recente (AuditTimeline compacto)",
        "Tabela 'Últimos testes'"
      ]
    },
    "config_nfse": {
      "layout": "Tabs por provedor: Petrolina/PE, Juazeiro/BA, Emissor Nacional",
      "petrolina": {
        "fields": [
          "login municipal",
          "senha municipal"
        ],
        "actions": ["Testar conexão"],
        "notes": "Sem certificado obrigatório; mostrar estado 'Credenciais não configuradas' até preencher"
      },
      "juazeiro": {
        "fields": [
          "upload A1",
          "senha do certificado",
          "login municipal",
          "senha municipal"
        ],
        "actions": [
          "Testar certificado",
          "Testar login WebISS",
          "Testar emissão em homologação"
        ]
      },
      "emissor_nacional": {
        "fields": [
          "upload A1",
          "senha do certificado",
          "ambiente (Produção Restrita/Produção)"
        ],
        "actions": [
          "Testar certificado",
          "Consultar parâmetros municipais"
        ]
      }
    },
    "integration_tests": {
      "layout": "Lista de testes em cards + painel lateral (Drawer) com detalhes e correlationId",
      "must_have": [
        "correlationId sempre visível e copiável",
        "logs com níveis (info/warn/error)",
        "botão 'Reexecutar'",
        "bloqueio claro quando faltarem credenciais"
      ]
    },
    "audit": {
      "layout": "Filtros (empresa, provedor, tipo evento, período) + timeline + drawer de detalhes",
      "details": [
        "ator (usuário/sistema)",
        "recurso (empresa/cliente/serviço/config)",
        "timestamp",
        "correlationId",
        "mensagem segura",
        "payload redigido (quando aplicável)"
      ]
    }
  },
  "motion_and_microinteractions": {
    "library": {
      "recommended": "framer-motion",
      "install": "npm i framer-motion",
      "usage": [
        "entrada suave de cards (opacity + y)",
        "Drawer/Dialog transitions",
        "feedback de execução de testes (progress + pulse)"
      ]
    },
    "principles": {
      "durations": {
        "fast": "120ms",
        "base": "180ms",
        "slow": "240ms"
      },
      "easing": "cubic-bezier(0.2, 0.8, 0.2, 1)",
      "avoid": ["transition: all"],
      "hover": "apenas em elementos interativos; cards elevam 1 nível no hover quando clicáveis"
    },
    "loading": {
      "pattern": "Skeleton para tabelas/cards; Progress para uploads/testes; Sonner toast para feedback"
    }
  },
  "data_density_and_states": {
    "no_credentials_state": {
      "rule": "Fluxos devem funcionar sem credenciais: mostrar bloqueio + instruções + CTA para configurar",
      "ui": "Alert variant=default com Badge 'Bloqueado' + lista de passos"
    },
    "secure_errors": {
      "rule": "Mensagens acionáveis sem vazar segredos; exibir correlationId e próximos passos",
      "example": "Falha ao autenticar no provedor. Verifique login/senha municipal e tente novamente. CorrelationId: ..."
    }
  },
  "accessibility": {
    "requirements": [
      "WCAG AA: contraste mínimo 4.5:1 para texto",
      "focus visível em todos os controles (ring)",
      "alvos touch >= 44px",
      "labels sempre associados",
      "não depender apenas de cor para status (usar ícone + texto)"
    ],
    "keyboard": [
      "Command palette navegável",
      "Tabs acessíveis",
      "Dialog/Drawer com focus trap"
    ]
  },
  "testing_attributes": {
    "rule": "Todo elemento interativo e informação crítica deve ter data-testid em kebab-case",
    "examples": [
      "data-testid=\"sidebar-dashboard-link\"",
      "data-testid=\"nfse-provider-tab-juazeiro\"",
      "data-testid=\"petrolina-test-connection-button\"",
      "data-testid=\"juazeiro-test-webiss-login-button\"",
      "data-testid=\"emissor-nacional-environment-select\"",
      "data-testid=\"audit-event-correlation-id\""
    ]
  },
  "images": {
    "image_urls": [
      {
        "category": "login/empty-state side panel",
        "description": "Foto discreta para telas de autenticação/boas-vindas (usar com overlay e baixa opacidade)",
        "url": "https://images.pexels.com/photos/7654131/pexels-photo-7654131.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"
      },
      {
        "category": "background texture",
        "description": "Textura neutra para overlay de ruído (aplicar opacity 0.04–0.08)",
        "url": "https://images.pexels.com/photos/7599590/pexels-photo-7599590.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"
      }
    ]
  },
  "instructions_to_main_agent": [
    "Atualizar tokens do shadcn em /frontend/src/index.css (:root e .dark opcional) para a paleta teal/sand acima.",
    "Remover/ignorar estilos default do CRA em App.css (App-header centralizado). Não centralizar container global.",
    "Aplicar fontes via Google Fonts (index.html) e mapear classes utilitárias no layout raiz.",
    "Construir AppShell responsivo: Sidebar fixa no desktop e Sheet no mobile.",
    "Configuração NFS-e deve ser em Tabs por provedor com ProviderConfigCard e estados bloqueados quando faltarem credenciais.",
    "Todos os botões de teste devem disparar execução assíncrona e exibir correlationId (copiável) + Sonner toast.",
    "Nunca persistir senha/certificado no frontend; inputs devem ser controlados e enviados apenas ao backend; exibir apenas status.",
    "Adicionar data-testid em todos os controles e textos críticos conforme regra.",
    "Usar apenas componentes de /components/ui para dropdowns, dialogs, calendar, toast etc.",
    "Preparar componentes para futura migração (interfaces claras, separar camada de API client)."
  ],
  "appendix_general_ui_ux_design_guidelines": "<General UI UX Design Guidelines>\n    - You must **not** apply universal transition. Eg: `transition: all`. This results in breaking transforms. Always add transitions for specific interactive elements like button, input excluding transforms\n    - You must **not** center align the app container, ie do not add `.App { text-align: center; }` in the css file. This disrupts the human natural reading flow of text\n   - NEVER: use AI assistant Emoji characters like`🤖🧠💭💡🔮🎯📚🎭🎬🎪🎉🎊🎁🎀🎂🍰🎈🎨🎰💰💵💳🏦💎🪙💸🤑📊📈📉💹🔢🏆🥇 etc for icons. Always use **FontAwesome cdn** or **lucid-react** library already installed in the package.json\n\n **GRADIENT RESTRICTION RULE**\nNEVER use dark/saturated gradient combos (e.g., purple/pink) on any UI element.  Prohibited gradients: blue-500 to purple 600, purple 500 to pink-500, green-500 to blue-500, red to pink etc\nNEVER use dark gradients for logo, testimonial, footer etc\nNEVER let gradients cover more than 20% of the viewport.\nNEVER apply gradients to text-heavy content or reading areas.\nNEVER use gradients on small UI elements (<100px width).\nNEVER stack multiple gradient layers in the same viewport.\n\n**ENFORCEMENT RULE:**\n    • Id gradient area exceeds 20% of viewport OR affects readability, **THEN** use solid colors\n\n**How and where to use:**\n   • Section backgrounds (not content backgrounds)\n   • Hero section header content. Eg: dark to light to dark color\n   • Decorative overlays and accent elements only\n   • Hero section with 2-3 mild color\n   • Gradients creation can be done for any angle say horizontal, vertical or diagonal\n\n- For AI chat, voice application, **do not use purple color. Use color like light green, ocean blue, peach orange etc**\n\n</Font Guidelines>\n\n- Every interaction needs micro-animations - hover states, transitions, parallax effects, and entrance animations. Static = dead. \n   \n- Use 2-3x more spacing than feels comfortable. Cramped designs look cheap.\n\n- Subtle grain textures, noise overlays, custom cursors, selection states, and loading animations: separates good from extraordinary.\n   \n- Before generating UI, infer the visual style from the problem statement (palette, contrast, mood, motion) and immediately instantiate it by setting global design tokens (primary, secondary/accent, background, foreground, ring, state colors), rather than relying on any library defaults. Don't make the background dark as a default step, always understand problem first and define colors accordingly\n    Eg: - if it implies playful/energetic, choose a colorful scheme\n           - if it implies monochrome/minimal, choose a black–white/neutral scheme\n\n**Component Reuse:**\n\t- Prioritize using pre-existing components from src/components/ui when applicable\n\t- Create new components that match the style and conventions of existing components when needed\n\t- Examine existing components to understand the project's component patterns before creating new ones\n\n**IMPORTANT**: Do not use HTML based component like dropdown, calendar, toast etc. You **MUST** always use `/app/frontend/src/components/ui/ ` only as a primary components as these are modern and stylish component\n\n**Best Practices:**\n\t- Use Shadcn/UI as the primary component library for consistency and accessibility\n\t- Import path: ./components/[component-name]\n\n**Export Conventions:**\n\t- Components MUST use named exports (export const ComponentName = ...)\n\t- Pages MUST use default exports (export default function PageName() {...})\n\n**Toasts:**\n  - Use `sonner` for toasts\"\n  - Sonner component are located in `/app/src/components/ui/sonner.tsx`\n\nUse 2–4 color gradients, subtle textures/noise overlays, or CSS-based noise to avoid flat visuals.\n</General UI UX Design Guidelines>"
}
