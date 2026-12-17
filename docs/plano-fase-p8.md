# Plano detalhado — Fase P8: redução incremental da dívida de frontend

**Status:** P8.0 enviada em `c46c39b`; P8.1 enviada em `a0c34b1`; P8.2 enviada em `eeddc86`; P8.3 e P8.4 concluídas e validadas; P8.5 permanece planejada.
**Base:** governança P7 enviada no commit `eb3ca8d` e baseline registrada em `docs/frontend-governance-baseline.json`.

## Objetivo

Reduzir os problemas de acessibilidade, estabilidade de imagens e segurança de recursos externos encontrados pela P7, começando pelas telas ativas de maior impacto. Corrigir cada grupo em alterações pequenas, preservando rotas, contratos HTTP, regras comerciais, identidade visual e renderização Flask/Jinja.

A P8 também deve transformar cada correção em redução permanente da baseline. Os limites por arquivo e regra não podem voltar a subir.

## Ponto de partida

A primeira medição P7 encontrou 166 controles de formulário sem nome acessível, 25 imagens sem dimensões e verificações pendentes em recursos CDN: 1 sem versão, 8 sem SRI, 7 sem `crossorigin` e 19 sem política restritiva de `referrerpolicy`. Essas contagens são achados por regra e podem se sobrepor no mesmo recurso.

O ESLint registrou dois erros de parsing: `app/static/js/alertas.js` e `app/vendas/static/vendas/pdv_script.js`. A análise deve confirmar se os arquivos ainda são carregados antes de alterar ou remover código.

O maior volume de labels ausentes está em `app/loja/templates/loja/cliente/documentos.html` (16), `app/vendas/templates/vendas/form.html` (14), nas abas de armas de clientes (11 por arquivo) e em `app/estoque/templates/estoque/armas/form.html` (9). Para imagens, os maiores grupos estão no catálogo: quatro achados em `app/catalogo/templates/catalogo/index.html` e três em `app/catalogo/templates/catalogo/produto.html`.

Os relatórios também incluem cópias com data no nome, por exemplo `app/templates/base - 13102025 0945.html` e `app/templates/dashboard - 13102025 0945.html`. Esses arquivos devem ser classificados por uso antes de receber correções. A quantidade de achados do lint não equivale à quantidade de defeitos independentes.

## Princípios de execução

1. Trabalhar em PRs pequenas, idealmente uma área funcional ou categoria de achado por PR.
2. Confirmar o uso operacional de cada template ou script antes de corrigi-lo ou removê-lo. Buscar referências de rotas, `render_template`, `include`, `extends` e inclusão estática.
3. Preferir semântica HTML nativa. Associar labels a IDs únicos e manter mensagens de validação ligadas ao campo correspondente.
4. Usar as dimensões reais ou uma proporção visual correta. Não inventar dimensões nem aplicar `fetchpriority="high"` em massa.
5. Fixar a versão de cada recurso externo e calcular o SRI a partir do arquivo daquela versão. Não reutilizar hashes aproximados.
6. Preservar a baseline contra regressões e reduzi-la após cada correção validada. Nunca aumentar tolerâncias para fazer o CI passar.
7. Manter as alterações sem impacto em rotas, contratos, dados financeiros e regras comerciais.

## Entregas planejadas

### P8.0 — Confirmar o pipeline e fechar o inventário

**Ações:** confirmar a execução do workflow `Frontend governance` no GitHub e rodar os comandos P7 localmente. Classificar os templates com achados semânticos por referências estáticas, cópia datada ou revisão manual. Para cada item com referência estática, registrar template/tela, evidência de uso, regra, contagem, teste conhecido e prioridade. O inventário está em [`docs/p8-inventario-baseline.md`](p8-inventario-baseline.md).

Antes de corrigir a dívida, adicionar um modo de redução segura da baseline ou um procedimento verificável que só aceite limites iguais ou menores que os atuais. Cobrir esse comportamento com teste: qualquer tentativa de aumentar uma contagem deve falhar.

**Saída:** inventário inicial completo e modo de redução da baseline que só grava quando nenhum limite aumenta. A confirmação dos caminhos dinâmicos e o vínculo com testes HTTP/renderizados ficam registrados como pendências de revisão por tela antes da correção.

### P8.1 — Corrigir os erros de parsing JavaScript

**Alvos:** `app/static/js/alertas.js` e `app/vendas/static/vendas/pdv_script.js`.

**Ações:** localizar as inclusões dos dois arquivos; identificar a linha e causa do erro; verificar se a sintaxe é inválida ou incompatível com o parser configurado; aplicar a menor correção segura. Se um arquivo estiver sem uso, comprovar a ausência de referências antes de removê-lo. Não converter `var` nem refatorar os módulos como parte desta entrega.

**Implementação P8.1:** `alertas.js` carregado por `alertas.html` continha um bloco CSS final duplicado já presente em `app/static/css/alertas.css`; somente a cópia inválida foi removida. `pdv_script.js`, carregado por `pdv_form.html` na rota `sales_core.novo_pdv`, continha cercas Markdown e uma cópia integral do template após o código executável; essas partes foram retiradas. Duas violações ESLint expostas após recuperar o parsing foram corrigidas sem alterar os fluxos.

**Aceite:** zero erros de parsing nos scripts ativos, `node --check` e ESLint aprovados, além de teste de regressão do fluxo correspondente. Se um arquivo inativo for removido, a evidência de não uso deve constar na PR.

### P8.2 — Acessibilidade dos formulários prioritários

O baseline não aponta labels ausentes nos templates atuais de login, checkout nem no formulário principal de produtos. Eles continuam na matriz de smoke tests, mas a primeira correção deve focar os arquivos ativos com achados confirmados.

**Ordem sugerida:** documentos e endereços da conta da loja; formulário de vendas; formulários de armas de clientes; formulários de estoque; depois os demais templates ativos ordenados por risco e quantidade.

**Ações:** associar cada `input`, `select` e `textarea` a `<label for>`/`id` ou a um `<label>` aninhado; usar `aria-label` apenas quando um rótulo visível não couber; conferir IDs em loops; associar erros e instruções com `aria-describedby`; testar radio, checkbox, upload e componentes Bootstrap por teclado.

**Aceite:** zero controles sem nome acessível nas telas incluídas em cada PR; nomes acessíveis corretos no HTML renderizado; navegação por teclado, foco visível e mensagens de erro verificados. Atualizar a baseline somente para reduzir as contagens corrigidas.

**Implementação P8.2:** foram associados rótulos aos controles de documentos e endereços da conta da loja, do formulário de vendas e dos dois formulários ativos de edição de armas de clientes. A busca de cliente recebeu rótulo visualmente oculto. Os campos de número e complemento do endereço receberam IDs, e os controles em loop de edição de arma usam IDs derivados de `arma.id`; os nomes dos campos e os contratos foram mantidos. O formulário de armas do estoque ficou fora desta entrega porque seu uso operacional ainda não foi confirmado.

A baseline caiu em 59 achados `form-control-label`, de 226 para 167 achados semânticos totais. DjLint permaneceu em 307 e ESLint em 40. Os testes verificam os cinco templates, renderizam a aba de armas com dois registros e o formulário individual para validar unicidade de IDs, referências de labels e preservação dos nomes. Não houve ensaio manual de teclado/foco visual nesta entrega.

**Situação de entrega:** P8.2 commitada e enviada em `eeddc86`.

### P8.3 — Estabilizar imagens nas páginas de catálogo e produto

**Ordem sugerida:** catálogo (`catalogo/index.html`), detalhe do catálogo (`catalogo/produto.html`) e detalhe público da loja (`loja/produto_detalhe.html`); depois banners e imagens administrativas restantes.

**Ações:** declarar `width`/`height` ou `aspect-ratio` coerente para reservar espaço; respeitar a proporção original em `srcset`; manter lazy loading nas imagens fora da primeira dobra; não aplicar lazy loading à imagem LCP; usar prioridade alta apenas quando a medição da tela identificar a imagem como LCP.

**Aceite:** zero achados de dimensão nos templates ativos priorizados; sem distorção visual nem aumento de CLS; testes regressivos confirmam atributos e comportamento responsivo. Comparar LCP/CLS da tela antes e depois quando houver ambiente de medição disponível.

**Implementação P8.3:** os quatro cards SSR do índice do catálogo, o card de categoria produzido por JavaScript, a imagem principal e as miniaturas/relacionados do detalhe do catálogo e a imagem dinâmica do lightbox da loja passaram a usar `aspect-ratio: auto 1 / 1`. A proporção quadrada é apenas o fallback do slot; o navegador adota a proporção intrínseca depois que a imagem carrega. Os slots existentes já reservam espaço e usam `object-fit: contain`, sem crop ou distorção.

As imagens `t280` são geradas preservando a proporção original, então não receberam dimensões fixas inventadas. O `srcset` 800w/1200w, o comportamento atual de lazy/eager loading e as prioridades existentes foram mantidos. Nenhum `fetchpriority="high"` foi adicionado. A baseline retirou os oito achados desses três templates e caiu de 167 para 159 achados semânticos totais.

Os testes renderizam as tags Jinja e executam `renderCardGrid` em Node para verificar o HTML dinâmico. Também conferem os slots e regras responsivas existentes. Não houve ambiente de medição válido para comparar LCP/CLS nesta execução.

### P8.4 — Proteger e racionalizar recursos externos

**Ações:** revisar todos os scripts e estilos CDN nos templates ativos. Classificar primeiro as cópias datadas e duplicadas, pois parte dos achados está concentrada nesses arquivos. Para cada recurso mantido, fixar uma versão imutável, conferir SRI SHA-384 do conteúdo correspondente, declarar `crossorigin="anonymous"` e uma política permitida de `referrerpolicy`. Quando não houver versão estável ou SRI confiável, avaliar servir localmente ou remover após comprovar que não é usado.

**Aceite:** zero violações CDN nas tags ativas cobertas pela auditoria; versões e hashes validados; nenhuma origem necessária removida da CSP sem teste de uso. O inventário registra recursos removidos, locais ou mantidos com justificativa.

**Implementação P8.4:** foram revisados nove templates da área, com dez tags CDN ativas e uma tag em `app/templates/dashboard.html`, variante legada sem rota ou include de referência. Essa variante foi mantida e protegida, mas não classificada como fluxo ativo. Os dois templates datados foram confirmados como snapshots de backup sem referência atual e foram preservados intactos. O inventário agora documenta as versões, URLs e hashes de cada recurso mantido.

Os onze usos revisados apontam para oito URLs versionadas. Os bytes servidos por cada URL responderam HTTP 200; o SHA-384 recalculado em base64 coincidiu com a tag. A verificação encontrou os SRI antigos em hexadecimal, que não eram os valores base64 válidos do conteúdo; todos foram corrigidos. Cada tag mantida usa `crossorigin="anonymous"` e `referrerpolicy="strict-origin-when-cross-origin"`. Foram removidas duas inclusões jQuery redundantes: a cópia 3.6.4 no parcial de cliente (máscara em JavaScript nativo) e a cópia 3.6.0 do formulário de produto (já fornecida pela base antes do bloco de scripts). Nenhuma origem da CSP foi removida.

O teste de governança cobre a lista fechada de URLs e atributos, e a baseline semântica caiu de 159 para 143. Doze testes isolados passaram; `npm run lint:frontend` e o ratchet passaram com DjLint 307 e ESLint 40. A suíte PageSpeed não pôde ser coletada neste sandbox por `ModuleNotFoundError: No module named 'sqlalchemy'`; esse bloqueio está registrado, sem alegar validação de navegador.

### P8.5 — Repetir a matriz e encerrar a fase

Executar a matriz P7 nas telas afetadas: login/dashboard, cadastro de produto, catálogo/detalhe, carrinho/checkout e loja pública. Testar desktop e mobile; verificar status HTTP, console, teclado/foco, labels, texto alternativo, reduced motion e estados de carregamento/erro.

Registrar LCP, CLS e INP apenas quando houver medição válida. Comparar resultados no mesmo ambiente e viewport. Se uma métrica não estiver disponível, registrá-la como indisponível em vez de estimá-la.

## Validação por PR

Cada PR da P8 deve executar:

- `npm run lint:frontend`;
- `python3 -m pytest --noconftest -q tests/test_frontend_governance.py`;
- testes direcionados da tela ou módulo alterado;
- `node --check` para JavaScript alterado;
- `python3 -m py_compile` para módulos Python alterados, quando aplicável;
- `git diff --check`;
- smoke test no HTML renderizado e revisão manual aplicável de teclado/responsividade.

A suíte integral da aplicação deve ser executada quando o ambiente tiver suas dependências funcionais instaladas. Falhas preexistentes devem ser separadas das regressões da P8.

## Critérios de saída da P8

A fase pode ser encerrada quando os erros de parsing dos scripts ativos estiverem resolvidos; os labels das telas priorizadas estiverem completos; as imagens das páginas de catálogo e produto reservarem espaço corretamente; os recursos CDN ativos cumprirem os requisitos de versão/SRI/CORS/referrer; a baseline tiver sido reduzida sem aumento de nenhuma tolerância; o CI estiver verde; e a matriz de performance e acessibilidade estiver registrada para os fluxos alterados.

As demais violações de DjLint e ESLint que não fizerem parte do escopo ativo aprovado permanecem no baseline e podem ser endereçadas em entregas menores posteriores. A P8 não inclui reescrita de templates, migração de framework, redesign global ou mudanças comerciais.
