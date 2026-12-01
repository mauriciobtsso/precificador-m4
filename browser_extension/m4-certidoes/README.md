# Extensão M4 Certidões

## Instalação ou atualização

1. Abra `chrome://extensions` e ative o **Modo do desenvolvedor**.
2. Na extensão M4 Certidões, clique em **Recarregar**. Se ainda não estiver instalada, use **Carregar sem compactação** e selecione esta pasta.
3. Depois de atualizar a extensão, recarregue também a página do portal que estava aberta.
4. No M4, abra o cadastro do cliente e use os botões da central **Preenchimento assistido**.

A versão atual é **1.0.7**. A extensão guarda o cliente selecionado no armazenamento local por até 30 minutos. Após o preenchimento, confira visualmente os campos antes de continuar. No STM, os campos são localizados pelos rótulos do formulário, o fallback legado continua disponível para a versão antiga dividida em partes e o popup executa o preenchimento em todos os frames, inclusive iframe.

## Uso e segurança

- A extensão não preenche CAPTCHA, não assina declarações e não envia formulários.
- O envio deve ser feito manualmente no portal oficial, após revisar todos os campos.
- Se um portal mudar seus campos, atualize os seletores em `portal-fill.js`.

## Testes locais

Execute `node --test tests/browser_extension/portal-fill.test.js` na raiz do repositório.
