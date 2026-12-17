# Extensão M4 Assistente — Certidões e SINARM

## Instalação ou atualização

1. Abra `chrome://extensions` e ative o **Modo do desenvolvedor**.
2. Na extensão M4 Certidões, clique em **Recarregar**. Se ainda não estiver instalada, use **Carregar sem compactação** e selecione esta pasta.
3. Depois de atualizar a extensão, recarregue também a página do portal que estava aberta.
4. No M4, abra o cadastro do cliente e use os botões da central **Preenchimento assistido**.

A versão atual é **1.2.0**. A extensão usa o ícone oficial da M4 Tática no navegador e no popup. Ela guarda o cliente selecionado no armazenamento local por até 30 minutos. Após o preenchimento, confira visualmente os campos antes de continuar. No STM, os campos são localizados pelos nomes reais do formulário (`txt_nome`, `txt_cpf1` a `txt_dv`, `txt_dia` a `txt_ano` e `txt_nome_mae`). O frame principal relaya o comando para o iframe do formulário sem tentar injetar código no iframe externo do reCAPTCHA.

## SINARM — Aquisição e Registro

Nas rotas oficiais de Aquisição e Registro em `servicos.pf.gov.br`, o popup encaminha ao content script SINARM um comando de preenchimento dos campos compatíveis disponíveis no cliente M4. Na Aquisição, são cobertos somente seletores de identificação e endereço residencial confirmados no DOM; na entrada do Registro, tipo PF/PJ e CPF/CNPJ confirmado. O tipo de pessoa é inferido pelo comprimento do documento. Campos previamente preenchidos são preservados.

O mapeamento interno do Registro permanece parcial: as telas posteriores foram identificadas visualmente no PPTX, mas seus IDs/names ainda precisam de confirmação no DOM quando houver acesso autorizado. Não são preenchidos dados de arma, procuração, autorização, justificativas ou termos que não existam no cadastro M4.

No SINARM, a extensão não preenche CAPTCHA, não marca declarações/aceites, não aciona pesquisa, não emite nem envia requerimentos. Revise todos os campos e conclua manualmente no portal oficial. Após atualizar a extensão, recarregue a aba SINARM já aberta para carregar o novo content script.

## Uso e segurança

- A extensão não preenche CAPTCHA, não assina declarações e não envia formulários.
- O envio deve ser feito manualmente no portal oficial, após revisar todos os campos.
- Se um portal mudar seus campos, atualize os seletores em `portal-fill.js` ou `sinarm-fill.js`, conforme o fluxo.

## Testes locais

Execute `node --test tests/browser_extension/*.test.js` na raiz do repositório.
