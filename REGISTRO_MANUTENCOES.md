

## 21/12/2026 — Redução do Bootstrap CSS exclusivo da loja

### Implementação

Foi criado `app/static/vendor/bootstrap/bootstrap-store.min.css`, gerado a partir do Bootstrap original com PurgeCSS **9.1.0**. O processo está reproduzível em `scripts/build_store_bootstrap_css.sh`; ele examina todos os templates Jinja da loja, carrinho/checkout e JavaScript estático do app, além de manter uma safelist explícita para estados dinâmicos de Jinja/Bootstrap, incluindo menu/collapse, dropdown, offcanvas, modal, alertas, validação de formulário, toasts, tooltips e transições do carrossel.

Somente `app/loja/templates/loja/base.html` passou a carregar o asset reduzido. `bootstrap.min.css` não foi editado e continua referenciado pelas bases administrativa, autenticação, admin da loja e impressão. Catálogo, assets de ícones, CSS customizado e JavaScript Bootstrap permaneceram inalterados.

### Resultado de tamanho

- Bootstrap completo: **232.914 bytes**; versão da loja: **80.042 bytes** — redução bruta de **65,63%**.
- Compressão comparativa local com `gzip -9`: **30.916 → 13.958 bytes**, redução de **54,85%**. É uma estimativa do arquivo comprimido; o ganho efetivo de transferência pública deve ser confirmado após deploy, considerando a compressão/caching do servidor.
- O CSS reduzido passou pelo parser `tinycss2` sem erros.

### Validação visual e funcional

A folha candidata foi substituída em runtime no Chromium, preservando a ordem original no `<head>`, e comparada por screenshots de página inteira em **mobile 390 × 844** e **desktop 1440 × 900**. Foram comparadas home, categoria, detalhe do produto, login, cadastro, carrinho vazio, FAQ, Links úteis e comparador: **18 pares de screenshots, todos com diff de pixels de 0,0%**. Estados interativos comparados também tiveram diff de 0,0%: menu mobile, filtros/offcanvas, lightbox, modal de parcelas e transição determinística do carrossel. Nenhum erro JavaScript foi observado nesses ensaios.

A primeira captura em página inteira do carrossel indicou diff de 3,506% enquanto o autoplay avançava entre capturas; o resultado não era repetível. O carrossel foi pausado, as classes transitórias foram aplicadas em estado controlado e a comparação repetida ficou em **0,0%**, confirmando variação temporal da captura, não diferença entre as folhas.

- `python3 -m pytest -q` — **223 aprovados**, com o aviso conhecido do Flask-Limiter sobre armazenamento de rate limit em memória nos testes.
- `npm run lint:frontend` — aprovado, sem novos achados sobre o baseline.
- `git diff --check` — aprovado.
- Testes novos verificam o isolamento da referência, preservação dos seletores de runtime, orçamento inferior a 50% do asset original e permanência do Bootstrap completo nos consumidores não relacionados à loja.

### Limites e publicação

A alteração é restrita às páginas que herdam a base da loja, incluindo cliente e carrinho; não altera os assets administrativos nem de impressão. A equivalência visual foi testada nas principais rotas públicas e estados selecionados, mas páginas de conta que exigem sessão real não foram homologadas visualmente. O código está preparado para commit/push em `main`; isso não publica a mudança no site. O comportamento público e a transferência real do novo arquivo dependem de deploy e smoke test posterior.
