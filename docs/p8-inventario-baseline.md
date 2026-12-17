# Inventário da baseline semântica — P8.0

## Estado e método de classificação

O workflow `Frontend governance` está ativo e a execução P7 no commit `eb3ca8d` foi confirmada como bem-sucedida no GitHub. A baseline contém **226 achados semânticos distribuídos por 59 templates**. As categorias se sobrepõem quando uma mesma tag viola mais de uma regra.

A classificação foi feita em 16/12/2026 com referências literais a caminhos completos relativos à raiz de templates. Foram examinadas chamadas estáticas a `render_template` e diretivas Jinja `extends`, `include`, `import` e `from`. Uma referência estática indica um caminho de uso encontrado no código; não é um teste de execução da rota.

| Classificação | Arquivos | Interpretação |
| --- | ---: | --- |
| Ativa por referência estática | 41 | Há uma chamada/diretiva com caminho correspondente; revisar como tela utilizável na P8. |
| Cópia histórica datada confirmada | 2 | Os nomes e commits `backup:` indicam snapshots antigos; sem referência atual no código e preservados como histórico. |
| Revisão manual pendente | 16 | Não foi localizada referência estática direta; pode haver referência dinâmica ou uso indireto. |

O auditor P7 analisa HTML/Jinja literal. HTML criado em JavaScript não aparece como arquivo/achado nesta baseline e exige teste de componente próprio. Nenhum template foi removido nem classificado como definitivamente órfão nesta triagem. A P8.4 também confirmou que `app/templates/dashboard.html` não tem referência de rota/include: `/dashboard` renderiza `dashboard_v2.html`; a referência em `app/loja/routes_auth.py:192` corresponde a outro arquivo, `loja/cliente/dashboard.html`.

## Contagem por regra

| Regra | Achados |
| --- | ---: |
| Recurso CDN sem crossorigin anônimo (`cdn-crossorigin`) | 7 |
| Recurso CDN sem política restritiva de referrer (`cdn-referrerpolicy`) | 19 |
| Recurso CDN sem SRI SHA-384 (`cdn-sri`) | 8 |
| Recurso CDN sem versão imutável (`cdn-version`) | 1 |
| Controles de formulário sem nome acessível (`form-control-label`) | 166 |
| Imagens sem dimensões/proporção reservada (`img-dimensions`) | 25 |

## Telas ativas por referência estática

Prioridade alta cobre fluxos públicos, checkout, formulários de maior risco, catálogo/produto e recursos CDN. Os demais itens ativos ficam em prioridade média. A coluna de evidência aponta o módulo/linha que renderiza ou inclui o template.

| Tela/template | Regra e contagem | Evidência de uso | Prioridade | Teste existente |
| --- | --- | --- | --- | --- |
| `app/admin/templates/admin/documento_form.html` | form-control-label=2 | `app/admin/documentos_routes.py:34` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/admin/templates/admin/nfe_conferencia.html` | form-control-label=2 | `app/admin/nfe_conferencia_routes.py:370`<br>`app/admin/nfe_conferencia_routes.py:380`<br>`app/admin/nfe_conferencia_routes.py:390`<br>`app/admin/nfe_conferencia_routes.py:396`<br>+1 referência(s) | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/alertas/templates/alertas.html` | form-control-label=5 | `app/alertas/routes.py:20` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/carrinho/templates/carrinho/checkout.html` | cdn-referrerpolicy=1 | `app/carrinho/routes.py:388` | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/carrinho/templates/carrinho/sucesso.html` | img-dimensions=1 | `app/carrinho/routes.py:445` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/catalogo/templates/catalogo/index.html` | img-dimensions=4 | `app/catalogo/routes.py:273`<br>`app/catalogo/routes.py:322` | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/catalogo/templates/catalogo/produto.html` | img-dimensions=3 | `app/catalogo/routes.py:388` | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/certidoes/templates/certidoes/index.html` | form-control-label=4 | `app/certidoes/routes/main.py:79` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/clientes/templates/clientes/abas/armas.html` | form-control-label=11 | `app/clientes/templates/clientes/detalhe.html:527` | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/clientes/templates/clientes/abas/armas_editar.html` | form-control-label=11 | `app/clientes/routes/armas.py:102` | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/clientes/templates/clientes/abas/comunicacoes.html` | form-control-label=2 | `app/clientes/routes/comunicacoes.py:12`<br>`app/clientes/templates/clientes/detalhe.html:531` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/clientes/templates/clientes/detalhe.html` | form-control-label=4 | `app/clientes/routes/base.py:307`<br>`app/routes_clientes.py:42` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/clientes/templates/clientes/editar_processo.html` | form-control-label=1 | `app/clientes/routes/processos.py:56` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/clientes/templates/clientes/form_cliente.html` | cdn-referrerpolicy=1, cdn-sri=1 | `app/clientes/templates/clientes/editar.html:9` | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/clientes/templates/clientes/index.html` | form-control-label=1 | `app/clientes/routes/base.py:144`<br>`app/clientes/routes/base.py:152` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/clientes/templates/clientes/novo_processo.html` | form-control-label=1 | `app/clientes/routes/processos.py:36` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/estoque/templates/estoque/municoes/inventario.html` | form-control-label=2 | `app/estoque/routes/inventario.py:80` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/importacoes/templates/importacoes/listar.html` | form-control-label=3 | `app/importacoes/routes.py:56` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/loja/templates/loja/cliente/documentos.html` | form-control-label=16 | `app/loja/routes_auth.py:300` | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/loja/templates/loja/cliente/enderecos.html` | form-control-label=7 | `app/loja/routes_auth.py:236` | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/loja/templates/loja/cliente/pedido_detalhe.html` | img-dimensions=1 | `app/loja/routes_auth.py:227` | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/loja/templates/loja/comparador.html` | cdn-referrerpolicy=1 | `app/loja/routes.py:746` | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/loja/templates/loja/index.html` | img-dimensions=1 | `app/loja/routes.py:402`<br>`app/loja/routes.py:456` | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/loja/templates/loja/produto_detalhe.html` | img-dimensions=1 | `app/loja/routes.py:508` | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/loja_admin/templates/loja_admin/banners/form.html` | form-control-label=4, img-dimensions=3 | `app/loja_admin/routes.py:105`<br>`app/loja_admin/routes.py:89` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/loja_admin/templates/loja_admin/banners/lista.html` | img-dimensions=1 | `app/loja_admin/routes.py:61` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/loja_admin/templates/loja_admin/base_admin.html` | cdn-referrerpolicy=1 | `app/loja_admin/templates/auditoria_loja.html:1`<br>`app/loja_admin/templates/loja_admin/auditoria_loja.html:1`<br>`app/loja_admin/templates/loja_admin/banners/form.html:1`<br>`app/loja_admin/templates/loja_admin/banners/lista.html:1`<br>+14 referência(s) | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/loja_admin/templates/loja_admin/configuracoes.html` | form-control-label=3 | `app/loja_admin/routes.py:444` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/loja_admin/templates/loja_admin/paginas/form.html` | form-control-label=1 | `app/loja_admin/routes.py:150`<br>`app/loja_admin/routes.py:164` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/produtos/configs/templates/produtos_configs/index.html` | img-dimensions=2 | `app/produtos/configs/routes.py:50` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/produtos/templates/produtos/form/produto_form.html` | cdn-crossorigin=1, cdn-referrerpolicy=1, cdn-sri=1 | `app/produtos/routes/main.py:269`<br>`app/produtos/routes/main.py:300`<br>`app/produtos/routes/main.py:326`<br>`app/produtos/routes/main.py:340`<br>+2 referência(s) | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/produtos/templates/produtos/importar.html` | form-control-label=1 | `app/produtos/routes/importar.py:294`<br>`app/produtos/routes/importar.py:300` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/produtos/templates/produtos/index.html` | form-control-label=7 | `app/produtos/routes/main.py:171` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/produtos/templates/produtos/modal_visualizar.html` | img-dimensions=1 | `app/produtos/templates/produtos/index.html:528` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/templates/base.html` | cdn-referrerpolicy=5, img-dimensions=2 | `app/admin/templates/admin/configuracao_form.html:1`<br>`app/admin/templates/admin/configuracoes.html:1`<br>`app/admin/templates/admin/documento_form.html:1`<br>`app/admin/templates/admin/documentos.html:1`<br>+89 referência(s) | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/templates/base_auth.html` | img-dimensions=1 | `app/templates/esqueci_senha.html:1`<br>`app/templates/login.html:1` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/templates/dashboard_v2.html` | cdn-referrerpolicy=1 | `app/main/routes.py:101` | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/templates/pedidos/novo.html` | cdn-referrerpolicy=1 | `app/pedidos/routes.py:150`<br>`app/pedidos/routes.py:97` | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/vendas/templates/vendas/detalhe.html` | form-control-label=1 | `app/vendas/routes.py:103`<br>`app/vendas/routes/sales_core.py:142` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/vendas/templates/vendas/form.html` | form-control-label=14 | `app/vendas/routes.py:115`<br>`app/vendas/routes.py:144`<br>`app/vendas/routes/sales_core.py:200` | Alta | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |
| `app/vendas/templates/vendas/index.html` | form-control-label=5 | `app/vendas/routes.py:84`<br>`app/vendas/routes/sales_core.py:115` | Média | `tests/test_frontend_governance.py` (auditoria semântica genérica); teste de renderização específico não vinculado nesta triagem |

## Arquivos pendentes de confirmação

A ausência de referência estática não comprova inatividade. Confirmar chamadas dinâmicas, `url_for`, seleção de template por variável e histórico antes de corrigir ou remover.

| Template | Classificação | Regra e contagem | Ação P8 |
| --- | --- | --- | --- |
| `app/templates/base - 13102025 0945.html` | cópia histórica datada confirmada | cdn-crossorigin=5, cdn-referrerpolicy=5, cdn-sri=5, img-dimensions=1 | Sem referências no código atual; o histórico inclui `d4ca6f0` (`backup: snapshot completo...`). Preservada sem alterações por ser cópia arquivística. |
| `app/templates/dashboard - 13102025 0945.html` | cópia histórica datada confirmada | cdn-crossorigin=1, cdn-referrerpolicy=1, cdn-sri=1, cdn-version=1 | Sem referências no código atual; aparece em commits `backup:` (`b47946c`, `d4ca6f0`). Preservada sem alterações por ser cópia arquivística. |
| `app/templates/dashboard.html` | revisão manual: variante legada sem referência direta | cdn-referrerpolicy=1 (baseline inicial) | `/dashboard` usa `dashboard_v2.html`; recurso antigo foi protegido, mas o template permanece até confirmação operacional e não é contado como rota ativa. |
| `app/compras/templates/compras/view.html` | revisão manual: sem referência estática direta | form-control-label=2 | Localizar rota/uso dinâmico ou confirmar se é legado; manter até fechar a revisão. |
| `app/estoque/templates/estoque/armas/form.html` | revisão manual: sem referência estática direta | form-control-label=9 | Localizar rota/uso dinâmico ou confirmar se é legado; manter até fechar a revisão. |
| `app/estoque/templates/estoque/armas/listar.html` | revisão manual: sem referência estática direta | form-control-label=2 | Localizar rota/uso dinâmico ou confirmar se é legado; manter até fechar a revisão. |
| `app/estoque/templates/estoque/armas/modal_detalhe.html` | revisão manual: sem referência estática direta | img-dimensions=1 | Localizar rota/uso dinâmico ou confirmar se é legado; manter até fechar a revisão. |
| `app/estoque/templates/estoque/municoes/form.html` | revisão manual: sem referência estática direta | form-control-label=7 | Localizar rota/uso dinâmico ou confirmar se é legado; manter até fechar a revisão. |
| `app/estoque/templates/estoque/municoes/gerenciar.html` | revisão manual: sem referência estática direta | form-control-label=3 | Localizar rota/uso dinâmico ou confirmar se é legado; manter até fechar a revisão. |
| `app/estoque/templates/estoque/municoes/modal_detalhe.html` | revisão manual: sem referência estática direta | img-dimensions=1 | Localizar rota/uso dinâmico ou confirmar se é legado; manter até fechar a revisão. |
| `app/estoque/templates/estoque/municoes/modal_fracionar.html` | revisão manual: sem referência estática direta | form-control-label=5 | Localizar rota/uso dinâmico ou confirmar se é legado; manter até fechar a revisão. |
| `app/estoque/templates/estoque/nao_controlados/form.html` | revisão manual: sem referência estática direta | form-control-label=6 | Localizar rota/uso dinâmico ou confirmar se é legado; manter até fechar a revisão. |
| `app/estoque/templates/estoque/pces/form.html` | revisão manual: sem referência estática direta | form-control-label=6 | Localizar rota/uso dinâmico ou confirmar se é legado; manter até fechar a revisão. |
| `app/templates/cliente_form.html` | revisão manual: sem referência estática direta | form-control-label=7 | Localizar rota/uso dinâmico ou confirmar se é legado; manter até fechar a revisão. |
| `app/templates/clientes.html` | revisão manual: sem referência estática direta | form-control-label=2 | Localizar rota/uso dinâmico ou confirmar se é legado; manter até fechar a revisão. |
| `app/templates/esqueci_senha.html` | revisão manual: sem referência estática direta | img-dimensions=1 | Localizar rota/uso dinâmico ou confirmar se é legado; manter até fechar a revisão. |
| `app/templates/notificacoes.html` | revisão manual: sem referência estática direta | form-control-label=4 | Localizar rota/uso dinâmico ou confirmar se é legado; manter até fechar a revisão. |
| `app/templates/vendas.html` | revisão manual: sem referência estática direta | form-control-label=5 | Localizar rota/uso dinâmico ou confirmar se é legado; manter até fechar a revisão. |

## Testes e prioridade de execução

`tests/test_frontend_governance.py` cobre as regras semânticas do auditor por fixtures e a comparação por arquivo/regra. A baseline não guarda vínculo entre cada template e um teste HTTP/renderizado. Para as telas ativas priorizadas, a entrega corretiva deve acrescentar ou apontar teste da rota/HTML renderizado; onde isso não existir, registrar explicitamente a cobertura estática apenas.

Sequência sugerida: documentos e endereços da conta da loja; formulário de vendas; formulários de armas; imagens do catálogo e detalhe; recursos CDN ativos; demais templates ativos por impacto. A prioridade não autoriza correção de cópias candidatas antes da confirmação de uso.

## Observação sobre ESLint

A triagem semântica acima não classifica os dois erros de parsing JavaScript. `app/static/js/alertas.js` e `app/vendas/static/vendas/pdv_script.js` permanecem para a P8.1, após confirmação das inclusões e rotas que os carregam.


## P8.4 — Recursos externos revisados (17/12/2026)

Os hashes abaixo foram calculados em SHA-384/base64 a partir dos bytes baixados das URLs imutáveis correspondentes; cada resposta foi HTTP 200 e os 11 usos verificados coincidiram com o conteúdo. Dez usos estão em templates com referência de rota/include e um uso está na variante legada `app/templates/dashboard.html`, mantida sem referência operacional conhecida e também protegida. A variante legada aparece separadamente para não ser confundida com o fluxo ativo.

| Recurso mantido | URL imutável | SRI SHA-384 base64 verificado | Uso/decisão |
| --- | --- | --- | --- |
| IMask 7.6.1 | `https://cdn.jsdelivr.net/npm/imask@7.6.1/dist/imask.min.js` | `sha384-UO8YwPv//GjwHj93ZlwXcDNjv3BSxdBFUB2jtiOuL3d/a0kS9E8sYvHjTBkQI8u8` | Checkout da loja e formulário de pedido; mantido. |
| Marked 12.0.2 | `https://cdn.jsdelivr.net/npm/marked@12.0.2/marked.min.js` | `sha384-/TQbtLCAerC3jgaim+N78RZSDYV7ryeoBCVqTuzRrFec2akfBkHS7ACQ3PQhvMVi` | Comparador técnico; mantido. |
| jQuery 3.6.0 | `https://code.jquery.com/jquery-3.6.0.min.js` | `sha384-vtXRMe3mGCbOeY7l30aIg8H9p3GdeSe4IFlP6G8JMa7o7lXvnz3GFKzPxzJdPfGK` | Base da aplicação e base administrativa da loja; mantido. |
| Select2 CSS 4.1.0-rc.0 | `https://cdn.jsdelivr.net/npm/select2@4.1.0-rc.0/dist/css/select2.min.css` | `sha384-OXVF05DQEe311p6ohU11NwlnX08FzMCsyoXzGOaL+83dKAb3qS17yZJxESl8YrJQ` | Base principal; mantido. |
| Select2 JavaScript 4.1.0-rc.0 | `https://cdn.jsdelivr.net/npm/select2@4.1.0-rc.0/dist/js/select2.min.js` | `sha384-d3UHjPdzJkZuk5H3qKYMLRyWLAQBJbby2yr2Q58hXXtAGF8RSNO9jpLDlKKPv5v3` | Base principal; mantido. |
| Select2 Bootstrap 5 Theme 1.3.0 | `https://cdn.jsdelivr.net/npm/select2-bootstrap-5-theme@1.3.0/dist/select2-bootstrap-5-theme.min.css` | `sha384-IrMr0LFnIMa9H6HhC5VVqVuWNEIwspnRLKQc0SUyPj4Cy4s02DiWDZEoJOo5WNK6` | Base principal; mantido. |
| jquery.mask 1.14.16 | `https://cdnjs.cloudflare.com/ajax/libs/jquery.mask/1.14.16/jquery.mask.min.js` | `sha384-6LwNpGeYDjlORU0Q5rfxEC8SQO6/FTh/VecUcvFvNx1gLMdX5dm8y1Y739D3lFSW` | Base principal; mantido junto ao jQuery compatível. |
| Chart.js 4.4.7 | `https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js` | `sha384-vsrfeLOOY6KuIYKDlmVH5UiBmgIdB1oEf7p01YgWHuqmOHfZr374+odEv96n9tNC` | Dashboard ativo `dashboard_v2.html` e variante legada mantida; versão fixada. |

Foram retiradas as inclusões adicionais de jQuery 3.6.4 em `clientes/form_cliente.html` e 3.6.0 em `produtos/form/produto_form.html`: a primeira só precedia código vanilla, e a segunda repetia a dependência já carregada por `base.html` antes do bloco `scripts`. As cópias históricas datadas `base - 13102025 0945.html` e `dashboard - 13102025 0945.html` não foram alteradas nem removidas. As origens ainda necessárias (`code.jquery.com`, `cdn.jsdelivr.net` e `cdnjs.cloudflare.com`) permanecem na CSP.
