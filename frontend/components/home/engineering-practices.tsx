import { ArrowUpRight, Activity, GitBranch, ShieldCheck, TestTube2 } from "lucide-react";

import { PageContainer } from "@/components/layout/page-container";
import { Card } from "@/components/ui/card";

const repository = "https://github.com/fredtamashiro/smartdocs-ai";

const practices = [
  {
    title: "Código com responsabilidades claras",
    description:
      "Rotas HTTP, serviços e worker têm papéis distintos. SOLID, Clean Code, design patterns e Arquitetura Limpa orientam mudanças quando ajudam a reduzir o acoplamento.",
    evidence: "Explorar o backend",
    href: `${repository}/tree/main/backend/app`,
    icon: GitBranch,
  },
  {
    title: "Qualidade verificada no CI",
    description:
      "Testes de regressão no backend, lint e build do frontend rodam no GitHub Actions em pushes e pull requests. TDD é uma diretriz para regras e correções com comportamento definido.",
    evidence: "Ver o workflow",
    href: `${repository}/blob/main/.github/workflows/ci.yml`,
    icon: TestTube2,
  },
  {
    title: "Segurança aplicada aos fluxos",
    description:
      "Upload de PDF validado, acesso administrativo protegido, limites de uso no chat e configuração segura em produção. OWASP é referência para a revisão desses controles.",
    evidence: "Ver testes de segurança",
    href: `${repository}/blob/main/backend/tests/test_security_boundaries.py`,
    icon: ShieldCheck,
  },
  {
    title: "Operação observável",
    description:
      "Health checks, logs de uso e rastreamento do pipeline de IA ajudam a diagnosticar falhas. CI e observabilidade seguem capacidades recomendadas pela DORA.",
    evidence: "Ver observabilidade",
    href: "/observabilidade",
    icon: Activity,
  },
] as const;

export function EngineeringPractices() {
  return (
    <section id="engenharia" className="scroll-mt-28 bg-[var(--surface-soft)] py-16">
      <PageContainer className="grid gap-8">
        <div className="max-w-3xl">
          <p className="text-sm font-semibold uppercase tracking-[0.18em] text-[var(--accent-secondary)]">
            Por trás do produto
          </p>
          <h2 className="heading-2 mt-3 text-[var(--foreground)]">
            Engenharia que dá para conferir
          </h2>
          <p className="mt-4 text-sm leading-7 text-[var(--muted-foreground)]">
            As práticas abaixo são aplicadas conforme a necessidade de cada mudança.
            Os links mostram exemplos concretos no projeto.
          </p>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          {practices.map((practice) => {
            const Icon = practice.icon;

            return (
              <Card
                key={practice.title}
                className="flex h-full flex-col rounded-[20px] border-[var(--border)] bg-[var(--surface)] p-6"
              >
                <span className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-[var(--accent-soft)] text-[var(--accent-secondary)]">
                  <Icon aria-hidden="true" className="h-6 w-6" />
                </span>
                <h3 className="heading-4 mt-5 text-[var(--foreground)]">
                  {practice.title}
                </h3>
                <p className="mt-3 flex-1 text-sm leading-7 text-[var(--muted-foreground)]">
                  {practice.description}
                </p>
                <a
                  href={practice.href}
                  target={practice.href.startsWith("https://") ? "_blank" : undefined}
                  rel={practice.href.startsWith("https://") ? "noreferrer" : undefined}
                  className="mt-5 inline-flex w-fit items-center gap-2 text-sm font-semibold text-[var(--accent-secondary)] hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent-secondary)]"
                >
                  {practice.evidence}
                  <ArrowUpRight aria-hidden="true" className="h-4 w-4" />
                </a>
              </Card>
            );
          })}
        </div>
      </PageContainer>
    </section>
  );
}
