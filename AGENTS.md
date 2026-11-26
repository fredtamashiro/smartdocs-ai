# Diretrizes de engenharia — SmartDocs AI

Estas orientações se aplicam a mudanças no backend, frontend, worker, infraestrutura e documentação. Use julgamento técnico proporcional ao problema. Ao propor ou implementar uma mudança, considere o custo de manutenção, a segurança e a facilidade de verificar o resultado. Explique decisões arquiteturais relevantes quando a escolha não for óbvia.

## Código e arquitetura

- Aplique Clean Code de forma pragmática: nomes claros, responsabilidades identificáveis, fluxo simples e tratamento explícito de erros. Prefira uma solução pequena que resolva o caso real.
- Use SOLID como ferramenta para avaliar coesão, acoplamento e capacidade de evolução. Extraia interfaces ou dependências apenas quando houver uma necessidade concreta, como variação de implementação, isolamento de efeitos externos ou testes difíceis.
- Aplique design patterns quando simplificarem um problema recorrente. Não introduza camadas, abstrações ou patterns só para demonstrar seu uso.
- Preserve limites claros entre rotas HTTP, regras de negócio, persistência, integrações externas e processamento assíncrono. Use ideias de Arquitetura Limpa quando elas reduzirem dependências indevidas; não exija uma estrutura formal para alterações pequenas.
- Refatore trechos próximos da mudança quando isso tornar a implementação mais clara ou segura, sem ampliar desnecessariamente o escopo.

## Testes e entrega

- Para correções de bugs e regras com comportamento bem definido, considere TDD: reproduza o comportamento em um teste, implemente a correção e refatore. Para exploração, UI e integração com serviços externos, escolha a forma de validação mais adequada; TDD não é obrigatório.
- Acrescente testes proporcionais ao risco da mudança. Priorize comportamentos observáveis, casos de erro e regressões reais. Evite testes que apenas copiem a implementação.
- Inspire-se nas [capacidades DORA](https://dora.dev/capabilities/): mudanças pequenas, testes automatizados com retorno rápido, integração frequente, deploy reproduzível e observabilidade. Ao alterar fluxos de deploy ou operação, considere health checks, diagnóstico de falhas e recuperação. Não afirme desempenho DORA sem medir as [métricas de entrega](https://dora.dev/guides/dora-metrics/).
- Ao concluir uma mudança, informe o que foi validado, o que não foi possível validar e eventuais riscos restantes.

## Segurança e privacidade

- Use o [OWASP Top 10](https://owasp.org/projects/Top-Ten) como referência de revisão para mudanças em autenticação, autorização, entradas, upload de arquivos, configuração, dependências e tratamento de erros. Para o pipeline RAG, consulte também o [OWASP Top 10 para aplicações com LLM](https://genai.owasp.org/top-10-for-llm-applications-2026/).
- Verifique controles pertinentes ao fluxo alterado: autorização no servidor, validação de entrada e arquivo, limites de uso, proteção de cookies e segredos, exposição de dados em respostas e logs, e conteúdo não confiável em documentos e prompts.
- Trate conteúdo de PDFs e perguntas como dados não confiáveis. Teste cenários de abuso relevantes, inclusive prompt injection e divulgação indevida, quando alterar ingestão, recuperação ou geração de respostas.
- Registre achados e limitações de segurança com precisão. A adoção dessas referências não equivale a auditoria ou conformidade OWASP.
