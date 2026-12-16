

## 16/12/2026 — Encerramento da Fase P3: carrinho, cadastro público e controles residuais

Foi concluída a última rodada do redesign de acessibilidade P3, abrangendo os itens 5, 6 e 7 do planejamento.

No carrinho (`app/carrinho/templates/carrinho/index.html`), o CEP recebeu `autocomplete="postal-code"` e referência ao estado de erro; os estados de carregamento e erro do frete passaram a ser anunciados por `role`, `aria-live` e `role="alert"`; e os ícones decorativos foram ocultados sem alterar os botões, endpoints ou handlers de quantidade, remoção e seleção de frete.

Na confirmação do pedido (`app/carrinho/templates/carrinho/sucesso.html`), o textarea do código PIX recebeu label associado, o botão de cópia recebeu nome acessível específico, alertas de pagamento passaram a expor `role="status"` e os ícones de estado/impressão foram marcados como decorativos.

No cadastro público (`app/loja/templates/loja/auth/cadastro.html`), o checkbox de aceite passou a referenciar uma orientação acessível por `aria-describedby`, preservando o ID e o comportamento de validação existentes.

Na auditoria dos controles administrativos residuais, os campos de valor da simulação rápida e de número de parcelas/juros receberam associações explícitas `label for`/`id`. Ícones decorativos dos controles de parcelamento e taxas também foram marcados com `aria-hidden="true"`. Os `name`, rotas, payloads e handlers permaneceram inalterados.

### Validações de encerramento

- Parsing Jinja dos templates alterados — aprovado.
- `node --check` dos scripts extraídos dos templates — aprovado.
- `git diff --check` — aprovado.
- `pytest -q tests/test_pagespeed_regressions.py` — **44 testes aprovados**, com o aviso esperado do Flask-Limiter.
- `pytest -q` — **179 testes aprovados**, com o mesmo aviso não bloqueante.

Com esta entrega, os itens 1 a 7 planejados para a Fase P3 estão concluídos. A Fase P4 — inventário de CDNs, versões duplicadas, URLs externas, SRI e revisão progressiva de CSP — permanece fora do escopo e não foi iniciada.
