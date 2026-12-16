# Governança contínua de frontend

A governança P7 roda em GitHub Actions para cada push em `main`, pull request direcionado a `main` e execução manual. O pipeline é separado do runtime Flask: as ferramentas de auditoria ficam nas dependências de desenvolvimento e não alteram a imagem de produção.

## Comandos locais

```bash
python3 -m pip install -r requirements-dev.txt
npm ci
python3 scripts/check_frontend_governance.py
python3 -m pytest --noconftest -q tests/test_frontend_governance.py
```

O pipeline aplica:

- **DjLint** em templates HTML/Jinja (`app/**/*.html`), com os falsos positivos conhecidos de estilo inline e tags condicionais (`H021` e `H025`) explicitamente ignorados;
- **Stylelint** nas folhas CSS próprias, excluindo bundles de terceiros/minificados;
- **ESLint** nos arquivos JavaScript próprios, excluindo bundles de terceiros/minificados;
- auditoria semântica dos templates para imagens sem `width`/`height` (ou `aspect-ratio` explícito), controles de formulário sem nome acessível (`label` associado/aninhado, `aria-label` ou `aria-labelledby`) e scripts/folhas de estilo de CDN sem versão imutável, SRI SHA-384, `crossorigin="anonymous"` ou política `referrerpolicy` restritiva;
- comparação dos resultados por arquivo e regra com `frontend-governance-baseline.json`.

A linha de base registra problemas preexistentes para que a primeira ativação não force uma reescrita geral. O CI falha se a contagem aumentar no mesmo arquivo e regra; arquivos novos começam com limite zero. Corrigir problemas reduz a contagem atual e não exige alterar a baseline. Para registrar reduções, use o ratchet monotônico. Ele recusa a atualização inteira se qualquer limite por arquivo/regra aumentar; o nome antigo `--update-baseline` permanece como alias seguro.

Na captura inicial de 16/12/2026, havia 307 achados DjLint, 42 ESLint (incluindo 2 erros de parsing preexistentes), 226 achados semânticos (166 controles sem label, 25 imagens sem dimensão, 1 recurso CDN sem versão, 8 sem SRI, 7 sem `crossorigin` e 19 sem política restritiva de referrer) e nenhum achado Stylelint. Esses valores são dívida legada observada, não uma aprovação para ampliar os problemas.

```bash
npm run lint:frontend:ratchet
```

Não aumente limites manualmente para acomodar achados novos. Revise e corrija a regressão antes de atualizar a baseline.

As verificações semânticas operam sobre HTML/Jinja literal. HTML gerado dinamicamente por JavaScript deve receber auditoria própria/teste de componente; scripts inline ainda não extraídos também não entram no ESLint. A extração gradual para módulos externos permite ampliar a cobertura sem reescrever telas legadas.

## Revisão Modern Web Guidance — telas e componentes novos ou redesenhados

Toda PR que cria ou altera visualmente uma tela/componente deve responder no template de PR aos itens aplicáveis abaixo. Uma justificativa curta é suficiente quando um item não se aplica.

1. **HTML e acessibilidade:** hierarquia semântica, nomes/labels acessíveis, teclado e foco visível, mensagens de erro associadas, estados não comunicados somente por cor e preferência `prefers-reduced-motion` respeitada.
2. **Layout e identidade:** responsividade em larguras móveis e desktop; tokens M4 (dourado `#c5a059`, preto/grafite e neutros); contraste para texto e estados; sem alteração de rotas/contratos SSR sem decisão explícita.
3. **Imagens e conteúdo:** dimensões intrínsecas ou proporção reservada, texto alternativo adequado, prioridade alta somente para o LCP real e lazy loading fora da primeira dobra.
4. **Performance:** dependências externas versionadas, protegidas por SRI e configuradas com CORS/referrer adequados; evitar JS/CSS desnecessários, layout thrashing, prefetch de rotas sensíveis ou preloads genéricos; considerar os efeitos em INP, LCP, CLS, custo de consultas e consumo do Render.
5. **Segurança e privacidade:** dados não confiáveis inseridos como texto ou sanitizados; novos destinos externos/CSP justificados; coleta de telemetria minimizada e compatível com consentimento.
6. **Estados e fallback:** carregando, vazio, erro, sucesso e indisponibilidade; SSR continua funcionando e recursos experimentais degradam com segurança.
7. **Evidência:** testes de regressão, checks automatizados e validação manual de teclado/responsividade registrados na PR.

Referências de trabalho: [Chrome Modern Web Guidance](https://developer.chrome.com/docs/modern-web-guidance), [guia de design de cores](https://github.com/GoogleChrome/modern-web-guidance/blob/main/skills/modern-web-guidance/guides/visual-design/color.md), [prioridade de imagens](https://github.com/GoogleChrome/modern-web-guidance/blob/main/skills/modern-web-guidance/guides/performance/optimize-image-priority.md), [diagnóstico de INP](https://github.com/GoogleChrome/modern-web-guidance/blob/main/skills/modern-web-guidance/guides/performance/identify-inp-causes.md) e [sub-recursos externos seguros](https://github.com/GoogleChrome/modern-web-guidance/blob/main/skills/modern-web-guidance/guides/security/secure-external-subresources.md).

## Matriz de performance e acessibilidade por release visual

Executar e registrar a matriz a seguir antes de publicar mudanças visuais relevantes. Preservar o ambiente e os dados de teste; não comparar números obtidos em dispositivos/configurações diferentes sem identificar essa diferença.

| Tela/fluxo crítico | Evidência mínima |
| --- | --- |
| Login e dashboard | HTTP/renderização, erros de console, navegação por teclado, foco e labels |
| Cadastro/edição de produto | labels, validação e mensagens, teclado, imagens/uploads e console |
| Catálogo e detalhe de produto | mobile/desktop, imagens e CLS, LCP, galeria/controles de teclado e alt |
| Carrinho e checkout | estados do fluxo, labels/erros, foco, console e confirmação de que prefetch não dispara operações |
| Loja pública | LCP/CLS/INP quando disponíveis, responsividade, reduced motion, console e links externos |

Registrar para cada tela: status HTTP, navegador/viewport, erros de console, avaliação de teclado/foco, imagens com dimensões e resultado de acessibilidade automatizada disponível. Registrar LCP, CLS e INP quando houver medição válida; anotar “não disponível” em vez de inferir ou inventar um valor. Comparar com o baseline da release anterior e investigar regressões antes do deploy. A matriz é deliberadamente uma etapa de release e não substitui testes automatizados nem inventa thresholds Core Web Vitals sem coleta representativa.
