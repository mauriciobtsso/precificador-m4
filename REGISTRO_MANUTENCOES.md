

## 01/12/2026 — Correção do preenchimento assistido da certidão do STM

Foi investigada a falha relatada no preenchimento da certidão negativa do Superior Tribunal Militar. O histórico anterior mostrava que a extensão dependia de um formulário legado dentro de iframe, com nove inputs em posições fixas: nome, quatro partes do CPF, três partes da data e nome da mãe. Essa estratégia era frágil. Qualquer campo oculto, alteração de ordem, máscara ou mudança de markup fazia o preenchimento falhar ou contar campos incorretamente.

A página oficial consultada informa que a certidão exige somente nome completo, CPF, data de nascimento e nome completo da mãe. A mesma página informa que o CPF deve conter somente números e preservar zeros à esquerda, e que a data deve estar no formato `dd/mm/aaaa`. Fonte oficial: `https://www.stm.jus.br/servicos-ao-cidadao/atendimentoaocidadao/certidao-negativa?view=default`.

A extensão `browser_extension/m4-certidoes` foi atualizada para a versão **1.0.6**. O STM agora localiza os campos visíveis pelos rótulos e nomes relacionados a nome completo, CPF, data de nascimento e nome da mãe. O código mantém fallback para o formulário antigo dividido em partes, sem remover a compatibilidade anterior. O CAPTCHA e o envio continuam manuais.

### Validações

- `node --test tests/browser_extension/portal-fill.test.js` — **4 testes aprovados**, incluindo um teste novo com os campos do STM em ordem diferente.
- `node --check browser_extension/m4-certidoes/portal-fill.js` — aprovado.
- `node --check browser_extension/m4-certidoes/popup.js` — aprovado.
- `git diff --check` — aprovado.
- A inspeção direta no navegador deste ambiente recebeu `Request Rejected` do WAF do STM, antes da entrega do formulário, nos endereços novo e legado. Não foram informados dados reais, resolvido CAPTCHA ou enviado formulário. A validação final deve ser feita no navegador do usuário após recarregar a extensão e a página.

### Publicação e instrução operacional

A alteração foi commitada e enviada para a branch `main` do repositório `mauriciobtsso/precificador-m4`. Após atualizar os arquivos, abrir `chrome://extensions`, clicar em **Recarregar** na extensão M4 Certidões e recarregar a página da certidão do STM. No M4, selecionar o cliente e acionar o preenchimento assistido. Conferir os quatro campos, resolver o CAPTCHA e enviar manualmente somente depois da revisão.
