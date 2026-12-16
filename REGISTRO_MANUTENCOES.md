

## 16/12/2026 — Fase P4, primeira entrega: inventário inicial e remoção de CDN duplicado

Foi iniciado o inventário da Fase P4, cobrindo CDNs, versões de bibliotecas, recursos externos, correspondentes locais e a CSP atual. O levantamento identificou que a aplicação possui assets locais de Bootstrap, Bootstrap Icons, Font Awesome, CKEditor, Summernote e fontes, enquanto ainda existem dependências externas em templates ativos para jQuery, Bootstrap, Select2, Chart.js, Marked, IMask, imagens de bandeiras de pagamento, Google Tag Manager e APIs de CEP.

Também foram separados do inventário ativo os templates históricos, backups, arquivos vendor e URLs de conteúdo/documentação, evitando tratar referências arquivadas ou dados de usuário como dependências executáveis. A CSP atual permanece ampla, com origens HTTPS genéricas e `'unsafe-inline'`, e será refinada somente após mapear os scripts inline e origens efetivamente necessárias.

Como primeira correção segura, `app/templates/parcelamento_index.html` deixou de recarregar jQuery 3.6.4 e Select2 4.1.0 via cdnjs. A tela já herda `app/templates/base.html`, que carrega jQuery 3.6.0, Select2 4.1.0 e o tema Bootstrap 5 correspondente. O fluxo de seleção e o contrato JavaScript foram preservados, eliminando carregamentos redundantes e a divergência de versões.

Foi adicionado teste regressivo para garantir que a tela continue dependendo somente dos assets já fornecidos pelo template base.

### Validações

- `git diff --check` — aprovado.
- `pytest -q tests/test_pagespeed_regressions.py` — **45 testes aprovados**, com o aviso esperado do Flask-Limiter.
