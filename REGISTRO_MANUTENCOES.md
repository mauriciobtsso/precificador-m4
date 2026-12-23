# Registro de manutenções da aplicação M4 Tática

## Contexto

Foi corrigido o fluxo de promoções usado no cadastro de produtos, na listagem administrativa (`/produtos`) e na loja pública. O problema afetava tanto a persistência das datas informadas no formulário quanto a atualização do preço exibido depois do término da promoção.

## Causa raiz

A rota de criação/edição salvava o preço promocional e o indicador de ativação, mas não atribuía os campos `promo_data_inicio` e `promo_data_fim` recebidos pelo formulário. Consequentemente, as datas não eram persistidas quando o produto era salvo manualmente.

Além disso, o autosave recebia os valores do input HTML `datetime-local` como strings no formato `YYYY-MM-DDTHH:MM` e atribuía essas strings diretamente às colunas `DateTime`. Não havia conversão para um `datetime` com o fuso horário da aplicação.

Por fim, a listagem administrativa renderizava `produto.preco_a_vista`, que é um valor persistido e pode ter sido calculado enquanto a promoção estava ativa. Assim, mesmo quando a vigência já havia terminado, a tela podia continuar mostrando o valor antigo. A listagem também mantinha fragmentos em cache, o que prolongava a exibição do HTML anterior.

## Correção implementada

Foi criado `app/utils/parsing.py`, com conversões centralizadas para valores monetários brasileiros e para datas locais. O parser monetário aceita, por exemplo, `R$ 2.050,00`, e o parser de data interpreta os valores de `datetime-local` no fuso `America/Fortaleza`, armazenando-os com informação explícita de fuso.

A rota de produto agora persiste `promo_data_inicio` e `promo_data_fim`, inclui todos os campos de promoção na auditoria e usa o parser monetário compartilhado. O autosave passou a converter as datas antes de atribuí-las ao modelo, inclusive no autosave em lote.

O cálculo de preços agora normaliza valores de data vindos do banco antes da comparação com o horário atual. A promoção é considerada ativa somente quando o instante atual está entre início e fim, inclusive nos limites; após o instante final, o custo promocional deixa de ser aplicado.

A listagem administrativa recalcula o preço efetivo no momento da renderização, utiliza o resultado para o valor e para o badge da promoção e deixou de reutilizar fragmentos cacheados para evitar HTML promocional vencido. A loja pública já chamava `calcular_precos()` na renderização e passa a se beneficiar das datas persistidas e da comparação temporal normalizada.

## Validações executadas

Foram executados os seguintes comandos:

- `python3 -m py_compile app/utils/parsing.py app/produtos/models.py app/produtos/routes/main.py app/produtos/routes/autosave.py`
- `git diff --check`
- `pytest -q tests/test_promocoes.py` — **4 testes aprovados**
- `pytest -q` — **32 testes aprovados e 1 falha preexistente**, relacionada à folha reduzida de ícones da loja (`bi-google` e `bi-star-fill`), sem relação com a correção de promoções.

Os novos testes cobrem a conversão de `R$ 2.050,00`, a interpretação do horário local, a aplicação da promoção durante a janela e a desativação imediatamente após o término.

## Entrega

A alteração foi preparada para commit e envio na branch `main` do repositório `mauriciobtsso/precificador-m4`.

## Nova tarefa planejada — Links úteis

Será implementada uma área pública de **Links úteis** na loja, com acesso discreto pelo rodapé, e uma área administrativa para cadastrar, editar, excluir, ordenar e controlar a publicação desses links. Cada link poderá ter título, URL, resumo opcional e status de publicação. A página pública será responsiva, organizada e visualmente consistente com o design atual da loja; resumos vazios não serão renderizados nem exibidos como `None`.

## Links úteis — execução concluída

Foi criada a tabela `loja_links_uteis`, com migração Alembic `b7c4d91f2a10_criar_links_uteis_da_loja.py`. O modelo suporta título, URL, resumo opcional, ordem de exibição, status de publicação e timestamps.

Na administração da loja, foram adicionados o menu lateral, o indicador no dashboard e o CRUD completo em `/admin-loja/links-uteis`. É possível criar, editar, publicar, ocultar, ordenar e excluir links. URLs externas são validadas para aceitar somente `http://` e `https://`; caminhos internos iniciados por `/` também são aceitos. Resumos são normalizados para `NULL` quando vazios.

Na loja pública, foi criada a página `/loja/links-uteis`, que no modo de vitrine pública fica disponível em `/links-uteis`. A página exibe somente registros ativos, ordenados pelo campo configurado, abre links externos em nova aba e possui layout responsivo com cards alinhados ao visual escuro e dourado da M4 Tática. O acesso foi incluído discretamente no bloco “Conteúdo” do rodapé. A rota também foi adicionada ao sitemap público da loja. O template público condiciona a renderização do resumo ao seu preenchimento; portanto, resumos vazios não geram texto, `None` ou espaços reservados visíveis.

**Homologação de Segurança (CSRF):** Durante a fase de testes, os formulários `POST` de criação (`/admin-loja/links-uteis/novo`) e exclusão (`/admin-loja/links-uteis/excluir/<id>`) apresentaram erro `400 Bad Request`. A correção foi aplicada cirurgicamente injetando a tag invisível `csrf_token()` nos respectivos templates HTML, garantindo a validação antifraude imposta pela camada global do Flask-WTF sem alterar a lógica de controle.

### Validação da funcionalidade de links úteis

- `pytest -q tests/test_links_uteis.py` — **2 testes aprovados**.
- `python3 -m py_compile app/loja/models_admin.py app/loja/routes.py app/loja_admin/routes.py migrations/versions/b7c4d91f2a10_criar_links_uteis_da_loja.py` — aprovado.
- `git diff --check` — aprovado.
- Verificação do grafo de migrações — `b7c4d91f2a10` identificado como head único.


## 24/09/2026 — Correção do detalhe e impressão de pedidos da loja

### Solicitação
Ajustar `/admin-loja/pedidos` e o detalhe do pedido para exibir código do produto, item e quantidade; disponibilizar impressão do pedido e da etiqueta de envio; e reduzir a tipografia do painel para evitar scroll horizontal.

### Alterações realizadas
- Corrigida a iteração dos produtos no detalhe: o modelo `Pedido` expõe a relação `items`, enquanto o template utilizava `itens`; por isso a tabela aparecia sem os itens e mostrava somente os totais.
- Mantidos e destacados na tabela o nome do produto, código, quantidade, preço unitário e subtotal.
- Adicionados os botões **Imprimir pedido** e **Imprimir etiqueta** no detalhe, abrindo as versões próprias em nova aba.
- Criada a rota protegida `/admin-loja/pedidos/<id>/imprimir` e seu template com cliente, endereço, pagamento, itens, códigos, quantidades e totais.
- Criada a rota protegida `/admin-loja/pedidos/<id>/etiqueta` e seu template em formato de etiqueta 100 × 150 mm, com destinatário, endereço, CEP e número do pedido.
- Reduzida a fonte base do painel, da navegação, tabelas e cabeçalhos; adicionados `min-width: 0` e controle de overflow horizontal no layout administrativo, preservando a rolagem interna de tabelas quando necessário em telas estreitas.
- Adicionados testes de regressão para a relação correta dos itens, dados exibidos, rotas/templates de impressão e regras de layout.

### Validações
- `python3 -m py_compile app/loja_admin/routes.py` — aprovado.
- `pytest -q tests/test_loja_admin_pedidos.py` — executado após a implementação.
- `git diff --check` — executado antes do commit.

### Entrega
Alterações commitadas e enviadas para a branch `main` do repositório `mauriciobtsso/precificador-m4`.


## 24/09/2026 — Formatação brasileira dos valores dos pedidos

A lista, o detalhe e a impressão dos pedidos deixavam os valores com ponto decimal e sem separador de milhares, como `R$ 143.71` e `R$ 13288.55`. Os templates administrativos passaram a utilizar o filtro global `currency`, que apresenta os valores no padrão brasileiro, como `R$ 143,71` e `R$ 13.288,55`, incluindo preços unitários, subtotais, frete e totais.

A persistência foi mantida corretamente como dado monetário numérico nas colunas `Numeric(12, 2)` do modelo `Pedido`. O fluxo de criação agora converte os totais para `Decimal`, arredonda para duas casas com `ROUND_HALF_UP` e só então grava `total_produtos`, `total_frete` e `total_pedido`. Assim, o banco não recebe o texto formatado `R$ ...`; a formatação brasileira é aplicada na apresentação, preservando cálculos, filtros e integrações.

Foram adicionados testes para assegurar o uso do filtro BRL nas telas de pedidos e a quantização Decimal antes da persistência. Os testes específicos passaram com 6 aprovações; também foram executados compilação Python e `git diff --check` com sucesso.


## 29/09/2026 — Correção do valor parcelado nos cards da loja

No card de produtos de `/loja`, o texto de 12x era calculado simplesmente dividindo o preço à vista por 12. Essa regra ignorava a taxa de juros cadastrada para parcelamento e podia exibir um valor menor do que o apresentado no detalhe do produto, no modal “Ver todas as formas de parcelamento”.

Foi adicionado um helper compartilhado ao contexto da loja que carrega as taxas cadastradas e reutiliza `gerar_linhas_parcelas`, exatamente como o detalhe do produto. O card principal e o card alternativo agora exibem a parcela da linha `12x` calculada com a taxa vigente no banco. O fallback antigo `precos.preco_a_vista / 12` foi removido.

Foram adicionados testes para confirmar que a taxa de 12x é aplicada e que ambos os cards reutilizam o mesmo cálculo do detalhe.


## 29/09/2026 — Taxas exclusivas para o parcelamento da loja

### Solicitação e escopo
Separar as taxas exibidas pela vitrine pública dos parâmetros usados pelos fluxos internos, disponibilizar gerenciamento em `/admin-loja/taxas-link` e atualizar cards, detalhe e modal da `/loja` sem alterar o módulo interno `/taxas`.

### Alterações realizadas
- Criado o modelo `TaxaLojaLink`, mapeado para `taxas_loja_link`, com unicidade por quantidade de parcelas e juros independentes.
- Adicionada a migração Alembic `20260929_taxas_link`, descendente da revisão `b7c4d91f2a10`. Na implantação, a tabela é inicializada com uma cópia das taxas existentes; em caso de duplicidade legada por quantidade de parcelas, é preservado deterministicamente o registro de menor ID. A tabela `taxas` e as taxas internas não são alteradas.
- Criado o CRUD administrativo protegido por autenticação em `/admin-loja/taxas-link`, com inclusão, edição e exclusão via POST, validação de parcelas (0 a 36, sendo 0 débito), juros (0% a 100%) e duplicidade. Adicionado o acesso no menu lateral e no dashboard de `/admin-loja`.
- Cards da loja e cálculo de parcelamento do detalhe/modal passaram a consultar somente `TaxaLojaLink`. O cálculo compartilhado de linhas de parcelamento foi mantido; nenhum fluxo administrativo/interno de taxas foi redirecionado para a nova tabela.
- Adicionada invalidação versionada e persistida em configuração própria para as respostas cacheadas da home, categorias e detalhe, além das opções de parcelamento por produto. Criar, editar ou excluir uma taxa atualiza a versão na mesma transação, evitando exibição de parcelas antigas inclusive entre workers da aplicação.
- Adicionados testes para isolamento em relação à tabela interna, cálculo independente, rotas/cache versionado e presença de CSRF nos formulários.

### Validações
- `python3 -m py_compile` nos módulos, migração e testes alterados — aprovado.
- `pytest -q` — **48 testes aprovados**; permaneceu apenas o aviso de configuração em memória do Flask-Limiter.
- Ensaio da migração em SQLite com uma tabela `taxas` contendo uma faixa duplicada — aprovado; a nova tabela recebeu uma única taxa por faixa, preservando o registro de menor ID, e a tabela original permaneceu intacta.
- Grafo Alembic — `20260929_taxas_link` confirmado como head único, descendente de `b7c4d91f2a10`.
- `git diff --check` — aprovado.


## 29/09/2026 — Etapa 2: snapshot financeiro do checkout público e PIX

### Implementação

- Adicionada a revisão Alembic `20260929_pix_snapshot`, dependente de `20260929_taxas_link`, com os campos nullable de snapshot (`total_cobrado`, `taxa_aplicada`, `desconto_aplicado` e `valor_parcela`), chave única `checkout_key` e dados do QR Code PIX. Pedidos antigos preservam os valores e exibem fallback para `total_pedido`.
- O checkout público agora calcula os valores em `Decimal` com arredondamento monetário `ROUND_HALF_UP`, registra no pedido o total-base (`total_pedido`), o desconto e o valor final efetivamente enviado ao Pagar.me. A oferta PIX existente foi implementada como **5% de desconto sobre os produtos; o frete permanece sem desconto**. Para PIX, `parcelas=1`, `taxa_aplicada=0` e `valor_parcela=total_cobrado`.
- A integração cria pedidos no Pagar.me Core v5 em modo PIX, usa a chave secreta já configurada em Admin Loja → Integrações e persiste o identificador, código copia-e-cola, URL do QR e vencimento retornados pelo gateway. O payload não contém dados de cartão.
- O endpoint `POST /carrinho/webhook/pagarme` consulta o pedido diretamente na API autenticada do Pagar.me antes de atualizar status; também confere ID, código público e valor contra o snapshot local. Assim, o conteúdo do POST de webhook não é tratado como prova suficiente de pagamento.
- A chave única do checkout evita cobranças repetidas em reenvios e respostas ambíguas. A submissão do pagamento passou a exigir CSRF. A seleção de frete recebe assinatura HMAC com validade de 15 minutos e vinculada à composição do carrinho, impedindo reduzir o preço pelo navegador; limpar frete é uma operação separada.
- Cartão permanece bloqueado tanto na interface quanto no servidor até confirmar se a conta Pagar.me é Gateway ou PSP. E-mails, listagens, detalhes e impressão do pedido distinguem valor-base, desconto e total cobrado; a tela de sucesso mostra o QR real e código copia-e-cola.

### Configuração operacional

O checkout PIX requer a chave `integ_pagarme_secret_key` em **Admin Loja → Integrações**. Para atualizar os status e recuperar QR Code quando uma resposta da criação for ambígua, configure no painel do Pagar.me o endpoint público `POST /carrinho/webhook/pagarme` e os eventos de pedido suportados (`order.created`, `order.paid`, `order.payment_failed` e `order.canceled`). A implementação valida cada evento consultando a API autenticada. Não foi feita chamada de cobrança real durante os testes; estes usam respostas simuladas. Pagamento por cartão segue indisponível até confirmar o tipo da conta e o fluxo seguro apropriado.

### Validações

- `pytest -q`: **59 testes passaram** (1 aviso do Flask-Limiter sobre armazenamento de rate limit em memória no teste).
- `py_compile` nos módulos Python e `git diff --check`: concluídos sem erro.
- Grafo Alembic: head único `20260929_pix_snapshot`, encadeado à revisão `20260929_taxas_link`.
- Migração testada isoladamente em SQLite: `upgrade` e `downgrade` aprovados, incluindo o índice único da chave de checkout.


## 30/09/2026–01/10/2026 — Galeria de fotos dos produtos na loja pública

### Solicitação e escopo

Permitir o cadastro de mais de uma foto por produto, possibilitar a definição de uma foto principal e exibir todas as fotos no detalhe público da loja. O escopo incluiu o formulário administrativo de produtos e a página pública de detalhe.

### Implementação persistente

- Criado o modelo `ProdutoFoto` em `app/produtos/models.py`, relacionado a `Produto` pela relação `fotos`, com URL, ordem, indicador de principal, timestamp e exclusão em cascata.
- Mantido o campo legado `Produto.foto_url` como espelho da foto principal para preservar integrações, templates e registros antigos.
- Criada a migração Alembic `20260930_produto_fotos.py`, descendente de `20260929_pix_snapshot`, criando a tabela `produto_fotos`, índices de produto/principal/ordem e migrando automaticamente a foto existente de `produtos.foto_url` para a nova galeria.
- Atualizado o cadastro administrativo para aceitar múltiplos arquivos, mostrar miniaturas, remover fotos e selecionar exatamente uma foto principal.
- O fluxo de salvamento manual sincroniza a galeria, mantém a ordem, move imagens temporárias para a pasta definitiva do produto no R2 e atualiza `foto_url` com a principal.
- O detalhe público passou a carregar `Produto.fotos` com `subqueryload`, renderizar a imagem principal, exibir miniaturas e trocar a imagem via JavaScript sem recarregar a página.
- O JSON-LD do produto passou a listar todas as imagens disponíveis.

### Erros e conflitos encontrados

1. **Galeria não persistia ao trocar de aba ou sair do cadastro**

   O JavaScript enviava o campo `fotos_produto`, mas o endpoint de autosave em `app/produtos/routes/autosave.py` ignorava esse campo porque ele não era uma coluna direta de `Produto`. A tela mostrava as fotos, porém o autosave descartava a alteração.

   **Solução implantada:** o autosave passou a interpretar o JSON da galeria, comparar o estado atual com o recebido, recriar a relação `ProdutoFoto`, atualizar a foto principal e registrar a alteração no histórico.

2. **Rota pública usada no diagnóstico estava com prefixo incorreto**

   O blueprint possui o prefixo `/loja` no ambiente interno, mas o domínio público `loja.m4tatica.com.br` publica a loja na raiz. Portanto, o endereço canônico do detalhe é `/produto/<slug>`. A tentativa em `/loja/produto/<slug>` retornou `404` no domínio público, enquanto o endereço sem `/loja` retornou `200`.

   **Solução/registro operacional:** validar o detalhe público sempre pelo endereço canônico:
   `https://loja.m4tatica.com.br/produto/<slug>`.

3. **Miniaturas presentes no HTML, mas visualmente cobertas durante a rolagem**

   A imagem principal usava `position: sticky` e permanecia sobreposta ao conteúdo durante a rolagem e em capturas de página inteira. O print enviado mostrou a imagem principal cobrindo a região onde deveriam aparecer as miniaturas, apesar de o HTML conter as fotos.

   **Solução implantada:** removido o comportamento `sticky`, definida posição normal/relativa para o contêiner da imagem e adicionada altura mínima/padding à faixa `.produto-galeria-thumbs`, mantendo as miniaturas claramente visíveis abaixo da imagem principal.

4. **Cache e atualização do código público**

   O detalhe utilizava cache de 300 segundos e a chave anterior não distinguia explicitamente a nova versão visual. Após a correção, o domínio ainda entregou temporariamente o CSS antigo com `position: sticky`, mesmo com o commit já publicado no GitHub.

   **Solução implantada:** incrementado o namespace da chave de cache do detalhe de `v4` para `v5`, incluindo também o timestamp de atualização do produto. Foi identificado que o repositório não possui workflow GitHub Actions de deploy; por isso, o push na `main` e o redeploy do provedor são etapas distintas. Após o redeploy, a correção passou a funcionar na página pública.

5. **Compatibilidade com produtos antigos**

   Produtos sem registros em `produto_fotos` poderiam ficar sem imagem se o template dependesse somente da nova relação.

   **Solução implantada:** o template usa fallback para `produto.foto_url` quando a galeria ainda está vazia, e a migração também popula a nova tabela a partir das fotos legadas.

### Commits entregues

- `52030b5` — `feat: adicionar galeria de fotos aos produtos`
- `7ea0f9a` — `fix: persistir galeria de fotos no autosave`
- `4e9f658` — `fix: manter miniaturas visiveis no detalhe da loja`
- `38bf1c6` — `fix: exibir galeria sem sobreposicao no detalhe publico`

Todos os commits foram enviados para a branch `main` do repositório `mauriciobtsso/precificador-m4`.

### Validações executadas

- `python3 -m py_compile` nos modelos, rotas de produtos, autosave, rota da loja e migração — aprovado.
- `node --check app/static/js/produtos_form.js` — aprovado.
- Parsing dos templates Jinja do cadastro e do detalhe — aprovado.
- `git diff --check` — aprovado.
- Verificação pública do produto Taurus GX2 — HTML contendo duas miniaturas e duas URLs de fotos.
- Inspeção com navegador automatizado — galeria visível, duas miniaturas presentes e clicáveis.
- Verificação pós-deploy — miniaturas renderizadas abaixo da imagem principal após a atualização do serviço público.

### Resultado final

O cadastro permite adicionar várias fotos e escolher a principal. A loja pública exibe a imagem principal e miniaturas navegáveis no detalhe do produto. A foto principal continua sincronizada com o campo legado, produtos antigos permanecem compatíveis e o cache do detalhe é invalidado quando a galeria é atualizada.


## 01/10/2026 — Mensagem pública do PIX e desconto configurável

### Solicitação e problema identificado

No checkout público da loja, quando a chave secreta do Pagar.me não estava configurada, o cliente via a mensagem interna:

> O PIX está indisponível até configurar a chave secreta do Pagar.me em Admin Loja → Integrações.

Além disso, o checkout aplicava automaticamente um desconto fixo de 5% no PIX. Essa regra não dava autonomia à loja para decidir se o desconto deveria existir nem qual percentual deveria ser aplicado.

### Alterações implantadas

- Removida do checkout público a exposição de detalhes técnicos sobre chave secreta, Pagar.me e caminho administrativo.
- Substituída a mensagem por uma orientação apropriada ao cliente:
  > O pagamento via PIX está temporariamente indisponível. Tente novamente mais tarde ou fale com nossa equipe.
- O desconto PIX deixou de ser fixo em 5% e passou a ter padrão **desativado, com 0%**.
- Adicionada a função `obter_desconto_pix_percentual()` em `app/carrinho/payment.py`, que:
  - só aplica desconto quando a configuração está explicitamente ativa;
  - aceita percentuais de 0% a 100%;
  - retorna 0% para configuração ausente, inválida ou fora do limite;
  - mantém o frete fora da base de desconto.
- `calcular_snapshot_pix()` passou a receber o percentual como parâmetro e a guardar no snapshot o campo `desconto_percentual`, além do valor monetário efetivamente abatido.
- A prévia do checkout e o processamento efetivo do pedido passaram a usar a mesma configuração persistida, evitando que o total apresentado ao cliente seja diferente do total enviado ao gateway.
- Quando o desconto está desativado, o checkout não exibe linha de desconto nem afirma que existe uma promoção. Quando está ativo, exibe o percentual configurado.
- A linha de JavaScript que atualiza o frete foi protegida para funcionar também quando a linha de desconto não é renderizada.

### Autonomia no painel administrativo

Na tela **Admin Loja → Integrações → Pagamento**, foi criado o bloco **Desconto para pagamento via PIX**, com:

- chave de ativação/desativação `loja_pix_desconto_ativo`;
- percentual configurável `loja_pix_desconto_percentual`;
- validação administrativa entre 0% e 100%;
- aceitação de vírgula ou ponto na entrada decimal;
- armazenamento normalizado com duas casas decimais.

As duas chaves também foram adicionadas aos defaults de `Configuracao`, com os valores seguros `0` e `0.00`. Não foi necessária nova migração, pois o projeto já utiliza a tabela genérica `configuracoes`.

### Erros, conflitos e soluções

1. **Desconto fixo hardcoded em vários pontos**

   O percentual de 5% estava definido em `payment.py`, refletido no template do checkout e coberto por testes que assumiam o valor fixo.

   **Solução:** centralizado o percentual no banco de configurações, com padrão zero, parâmetro explícito no cálculo e testes separados para o comportamento padrão e para uma configuração ativa.

2. **Risco de divergência entre prévia e pedido final**

   A tela calculava o snapshot no endpoint de visualização e o serviço recalculava o snapshot no POST de processamento.

   **Solução:** ambos os fluxos consultam `obter_desconto_pix_percentual()` no momento do cálculo. O pedido persiste o desconto monetário efetivamente usado no snapshot.

3. **Linha de desconto ausente causando erro no JavaScript**

   Ao desativar o desconto, a linha `desconto_pix_display` deixa de existir no HTML, mas o JavaScript ainda tentava atualizar o elemento ao selecionar um frete.

   **Solução:** atualização protegida por verificação de existência do elemento.

4. **Suíte de testes inicialmente indisponível no sandbox**

   O comando `pytest` não estava instalado e, na tentativa seguinte, faltava `SQLAlchemy`. As dependências declaradas em `requirements.txt` foram instaladas somente no ambiente de validação do sandbox, sem alteração de dependências do projeto.

5. **Falha não relacionada na suíte completa**

   Os testes específicos do PIX passaram integralmente: **13 testes aprovados**. A suíte completa terminou com **60 testes aprovados e 1 falha** em `tests/test_pagespeed_regressions.py::test_detail_page_uses_responsive_image_delivery`, que ainda espera o texto `imagem_otimizada(url_detalhe_original, 1200)` no detalhe público. Essa expectativa pertence à validação anterior de entrega responsiva da galeria e não foi causada pelas alterações de checkout/desconto desta manutenção.

### Validações

- `python3 -m py_compile` nos módulos Python alterados — aprovado.
- `git diff --check` — aprovado.
- Parsing Jinja de `checkout.html` e `integracoes.html` — aprovado.
- `python3 -m pytest -q tests/test_checkout_pix.py` — **13 aprovados**, com apenas o aviso já conhecido do Flask-Limiter sobre armazenamento em memória nos testes.
- `python3 -m pytest -q` — **60 aprovados e 1 falha não relacionada**, descrita acima.
- Busca de textos antigos — nenhuma mensagem técnica sobre chave secreta/Admin Loja permaneceu no checkout público e nenhuma descrição fixa de 5% permaneceu na aplicação pública.

### Resultado final

O cliente não vê mais detalhes internos de configuração quando o PIX está indisponível. O desconto PIX não é mais aplicado automaticamente. A loja pode ativá-lo ou desativá-lo e definir o percentual diretamente em **Admin Loja → Integrações**, com o padrão seguro de desconto desativado.




## 01/10/2026 — Fase 1 da galeria aprimorada no detalhe público da loja

### Objetivo

Evoluir a galeria de fotos em `/loja/produto/<slug>` para oferecer uma experiência mais completa no desktop e no celular, sem alterar o modelo de dados da galeria já implantada.

### Funcionalidades implantadas

- **Imagem principal responsiva** com `srcset` de 800px e 1200px e `sizes` adequado para desktop/mobile.
- Correção da expectativa de entrega responsiva que ainda faltava no detalhe: a versão de 1200px agora é efetivamente utilizada.
- **Contador de fotos** na imagem principal e no visualizador ampliado, no formato `1 / N`.
- **Setas anterior/próxima** na imagem principal quando o produto possui mais de uma foto.
- **Miniaturas aprimoradas**, com:
  - destaque visual mais claro para a foto ativa;
  - foco acessível via teclado;
  - rolagem horizontal no mobile;
  - `aria-current` e rótulos com posição e total de fotos.
- **Lightbox em tela cheia** ao clicar na imagem principal, com:
  - fundo escuro;
  - imagem em alta resolução;
  - botão de fechar;
  - fechamento ao clicar fora da imagem;
  - contador;
  - setas de navegação.
- **Zoom no lightbox** ao clicar na imagem ampliada, com alternância entre escala normal e 1.8x.
- **Navegação por teclado** no lightbox:
  - `Esc` fecha;
  - `ArrowLeft` exibe a foto anterior;
  - `ArrowRight` exibe a próxima foto.
- **Navegação por swipe** na área principal da galeria, com suporte a arrastar horizontalmente no celular.
- Preservação do **fallback para `foto_url` legado** quando o produto não possui registros na nova galeria.
- Preservação do carregamento prioritário da primeira imagem e carregamento lazy das miniaturas.
- Suporte a `prefers-reduced-motion` para reduzir transições quando essa preferência estiver ativa.
- Adicionados ao subconjunto de ícones público os codepoints de `chevron-left`, `chevron-right`, `x-lg` e `zoom-in`, evitando controles visualmente quebrados.

### Erros, conflitos e soluções

1. **O detalhe tinha apenas troca básica por miniatura**

   A implementação anterior trocava apenas o `src` da imagem ao clicar na miniatura. Não havia modal, zoom, setas, contador ou swipe.

   **Solução:** criada uma camada de estado no JavaScript com índice ativo, navegação circular, sincronização entre imagem principal, miniaturas e lightbox.

2. **A imagem principal usava somente a versão de 800px**

   O teste de Pagespeed já esperava a versão de 1200px, mas o template não a utilizava no detalhe.

   **Solução:** adicionados `srcset` com 800w/1200w, `sizes="(max-width: 991px) 100vw, 58vw"` e carregamento da versão grande no lightbox.

3. **Ícones novos ausentes no CSS reduzido da loja**

   A folha `bootstrap-icons-loja.css` é um subconjunto e não continha os quatro ícones necessários para as setas, fechamento e indicação de zoom. O teste de cobertura de ícones detectou o conflito.

   **Solução:** consultados os codepoints do CSS completo local e adicionados somente os quatro ícones ao subconjunto público.

4. **Compatibilidade com produto sem fotos ou com foto legada**

   O lightbox e os controles poderiam aparecer sem imagem ou quebrar em produtos antigos.

   **Solução:** o markup do lightbox só é renderizado quando há foto; a lista continua usando `produto.fotos` com fallback para `produto.foto_url`.

5. **Interação mobile sem dependência de biblioteca adicional**

   Não foi adicionada dependência externa para carrossel ou zoom.

   **Solução:** implementada navegação com Pointer Events, teclado e JavaScript nativo, mantendo o bundle da loja enxuto.

### Testes e validações

- `python3 -m py_compile tests/test_pagespeed_regressions.py` — aprovado.
- Parsing Jinja do template do detalhe — aprovado.
- `node --check` do JavaScript extraído do template — aprovado.
- `git diff --check` — aprovado.
- `python3 -m pytest -q tests/test_pagespeed_regressions.py tests/test_taxas_loja_link.py` — **18 aprovados**.
- `python3 -m pytest -q` — **62 aprovados**, com apenas o aviso já conhecido do Flask-Limiter sobre armazenamento em memória nos testes.
- Cobertura de ícones da loja — aprovada após incluir os quatro codepoints necessários.

### Resultado final

O detalhe público do produto agora permite ampliar a foto, navegar pelas imagens usando miniaturas, setas, teclado e swipe, visualizar a imagem em alta resolução com zoom e acompanhar a posição atual na galeria. A implementação permanece compatível com produtos antigos e mantém a entrega responsiva otimizada para desktop e celular.

### Situação de publicação após o commit

O commit `33c78e2` foi enviado com sucesso para `origin/main`. Na verificação imediatamente posterior e após três novas consultas com intervalo de 10 segundos, a URL pública respondeu HTTP 200, porém ainda entregou o HTML anterior sem `produtoLightbox`, `produtoGaleriaContador` e URLs `w=1200`. Isso indica que o provedor de hospedagem ainda não havia concluído o redeploy/propagação do commit, e não uma falha nos testes ou no código versionado. A funcionalidade está pronta na branch `main` e deve aparecer no domínio assim que o serviço concluir a atualização.

## 01/10/2026 — Fase 2 da galeria: zoom avançado e vídeos dos produtos

### Objetivo

Ampliar a experiência da galeria pública em `/loja/produto/<slug>` com zoom avançado nas fotos e suporte a vídeos cadastrados por produto, mantendo o fallback de produtos antigos e a compatibilidade com a galeria de fotos já existente.

### Implementações realizadas

A estrutura de dados ganhou a entidade `ProdutoVideo`, relacionada a `Produto`, com URL, título opcional, ordem e data de criação. Foi criada a migração reversível `20261001_produto_videos.py`, encadeada após `20260930_produto_fotos`, com índice por produto e ordem.

O cadastro administrativo agora possui uma seção de vídeos separada da seção de fotos. O usuário pode selecionar múltiplos arquivos, acompanhar o upload, visualizar cada vídeo com controles nativos, informar um título opcional, remover itens e salvar a ordem atual. São aceitos MP4, WebM e MOV, com limite de 100 MB por arquivo.

O upload usa o mesmo bucket público R2/CDN da galeria. Vídeos enviados durante o cadastro de um produto novo ficam inicialmente em `produtos/videos/temp/` e são movidos para `produtos/videos/<produto_id>/` após o produto receber seu ID. O autosave e o salvamento tradicional sincronizam títulos e ordem dos vídeos com o banco.

No detalhe público, os vídeos aparecem abaixo das miniaturas, em cartões responsivos com `controls`, `playsinline`, `preload="metadata"` e legenda opcional. A CSP da loja recebeu `media-src` restrito a origens HTTPS, `self` e `blob`, permitindo a reprodução do CDN sem liberar mídia insegura.

O zoom da Fase 1 foi evoluído para aceitar níveis de 1x a 3.5x, roda do mouse, botões de aumentar/reduzir/resetar, duplo clique, atalhos de teclado (`+`, `-` e `0`) e arraste da imagem ampliada para panorâmica. O zoom é redefinido ao trocar de foto ou navegar no lightbox.

### Erros, conflitos e soluções

1. **O modelo anterior contemplava somente fotos.** Foi criada uma relação independente `ProdutoVideo`, evitando misturar URLs de vídeo com `ProdutoFoto` e preservando a foto principal legada em `Produto.foto_url`.

2. **O cadastro tradicional e o autosave tinham fluxos separados.** O payload `videos_produto` foi integrado aos dois caminhos, com normalização de títulos, ordem estável e sincronização transacional.

3. **Produtos novos ainda não têm ID no momento do upload.** O upload utiliza uma pasta temporária e o salvamento move os objetos para a pasta definitiva após o `flush()` do produto, atualizando as URLs persistidas para o CDN.

4. **Browsers podem enviar `application/octet-stream` para arquivos MOV.** A validação aceita somente extensões de vídeo permitidas e normaliza o MIME para `video/quicktime`, evitando que o objeto seja armazenado com Content-Type inadequado.

5. **A política CSP não declarava `media-src`.** Sem a diretiva, a reprodução externa poderia depender de `default-src` e ser bloqueada ou ficar ambígua. Foi adicionada uma diretiva explícita para HTTPS, `self` e `blob`.

6. **O CSS reduzido de ícones não continha os controles da Fase 2.** Foram adicionados os codepoints de câmera de vídeo, menos, tela cheia e os demais controles usados pela nova interface, mantendo o subconjunto público enxuto.

### Testes e validações

- Compilação Python dos modelos, rotas, migração, CSP e testes — aprovada.
- Parsing Jinja dos templates administrativo e público — aprovado.
- `node --check` do JavaScript administrativo e do JavaScript embutido do detalhe — aprovado.
- `git diff --check` — aprovado.
- Testes direcionados de Pagespeed, produtos e loja — **22 aprovados**.
- Suíte completa — **64 aprovados**, com apenas o aviso já conhecido do Flask-Limiter sobre armazenamento em memória nos testes.
- Validação específica de MIME e modelo `ProdutoVideo` — aprovada.

### Resultado final

A Fase 2 permite administrar vídeos junto às fotos do produto, persistir essa mídia com segurança no R2/CDN e exibi-la no detalhe público. As fotos passaram a oferecer zoom avançado com panorâmica, múltiplos níveis de ampliação e controles acessíveis, sem alterar o comportamento de produtos legados.


## 01/10/2026 — Fase 3 da galeria: tour 360 e acessórios relacionados

### Objetivo

Ampliar o detalhe público de `/loja/produto/<slug>` com uma visualização interativa de produto em 360 graus e permitir que a administração selecione acessórios compatíveis para exibição dedicada na loja.

### Implementações realizadas

- Criada a entidade `ProdutoTour360`, com:
  - um tour por produto;
  - título opcional;
  - lista ordenada de frames em JSON;
  - controle de ativação;
  - timestamps de criação e atualização.
- Criada a tabela de associação `produto_acessorios`, permitindo vincular vários produtos como acessórios de outro produto sem duplicar dados.
- Criada a migração reversível `20261001_tour360_acessorios.py`, encadeada após `20261001_produto_videos`, com chaves estrangeiras, índices e unicidade de um tour por produto.
- Adicionado upload administrativo de frames JPG, PNG e WebP, com limite de 15 MB por frame.
- Frames enviados para produto novo são armazenados temporariamente em `produtos/tours360/temp/` e migrados para `produtos/tours360/<produto_id>/` após o produto receber seu ID.
- O cadastro administrativo agora permite:
  - adicionar múltiplos frames;
  - visualizar miniaturas;
  - remover frames;
  - reordenar frames com controles anterior/próximo;
  - selecionar acessórios em uma lista múltipla.
- O autosave e o salvamento tradicional sincronizam o tour 360 e os acessórios selecionados.
- O detalhe público exibe o tour 360 somente quando há pelo menos dois frames e o tour está ativo.
- O tour público permite:
  - arrastar horizontalmente para girar;
  - usar setas de navegação;
  - usar `ArrowLeft` e `ArrowRight` quando o controle estiver focado;
  - acompanhar o contador de frames atual.
- A seção **Acessórios compatíveis** aparece antes das recomendações automáticas e exibe somente acessórios que também estejam visíveis na loja.
- Foram adicionados ao CSS reduzido da loja os ícones necessários para o tour e a seção de acessórios.

### Erros, conflitos e soluções

1. **A aplicação possuía fotos e vídeos, mas nenhum conceito de tour 360.**

   Reutilizar `ProdutoFoto` ou `ProdutoVideo` misturaria mídias com finalidades diferentes e dificultaria a ordenação dos frames.

   **Solução:** criada a entidade independente `ProdutoTour360`, com frames ordenados e relação um-para-um com o produto.

2. **Ainda não existia vínculo manual entre um produto e seus acessórios.**

   As recomendações existentes eram automáticas por categoria e não permitiam controlar compatibilidade comercial.

   **Solução:** criada a associação many-to-many `produto_acessorios`, com seleção administrativa e filtragem pública por `visivel_loja`.

3. **Produtos novos não possuem ID no momento do upload.**

   Assim como ocorreu com as mídias anteriores, o destino definitivo não poderia ser montado antes do primeiro salvamento.

   **Solução:** frames novos utilizam a pasta temporária e são copiados para a pasta definitiva após o `flush()` do produto, antes do commit.

4. **A ordem dos frames é essencial para a sensação de giro contínuo.**

   Apenas armazenar várias URLs sem controles de ordem permitiria que o tour fosse exibido fora de sequência.

   **Solução:** o cadastro mostra miniaturas numeradas e controles para mover cada frame para frente ou para trás; a ordem é enviada no JSON persistido.

5. **A consulta pública poderia gerar consultas extras e mostrar acessórios ocultos.**

   Tour, vídeos, fotos e acessórios são relações diferentes, e nem todo produto relacionado deve aparecer na vitrine.

   **Solução:** a rota usa carregamento antecipado das relações da galeria e filtra os acessórios por `visivel_loja` antes de renderizar.

6. **O cache do detalhe precisava reconhecer mudanças na nova configuração.**

   A página pública já usa a chave baseada em `Produto.atualizado_em`.

   **Solução:** toda alteração de tour ou acessórios atualiza `Produto.atualizado_em`, invalidando a resposta cacheada sem criar uma segunda estratégia de cache.

7. **O comando de inspeção de heads do Alembic não funcionou neste sandbox.**

   O ambiente de execução não tinha `SQLALCHEMY_DATABASE_URI` definida.

   **Solução:** a migração foi validada por compilação Python, encadeamento textual com a revisão anterior e suíte automatizada; a aplicação de banco deve ser executada no ambiente que possui a configuração de banco real.

### Testes e validações

- Compilação Python de modelos, rotas, migração e testes — aprovada.
- Parsing Jinja do detalhe público — aprovado.
- `node --check` do JavaScript administrativo — aprovado.
- `git diff --check` — aprovado.
- Cobertura de ícones da loja — aprovada, sem ícones ausentes.
- Verificação dos modelos no metadata SQLAlchemy — aprovada.
- Testes direcionados de galeria, loja e produtos — **23 aprovados**.
- Suíte completa — **65 aprovados**, com apenas o aviso já conhecido do Flask-Limiter sobre armazenamento em memória nos testes.

### Resultado final

A Fase 3 permite cadastrar e administrar um tour 360 por produto e exibi-lo no detalhe público com navegação natural por arraste, teclado e setas. Também permite definir acessórios compatíveis manualmente, apresentando-os em uma seção própria da loja, sem perder as recomendações automáticas existentes ou a compatibilidade com produtos antigos.


## 01/10/2026 — Correção do upload do tour 360 bloqueado por CSRF

### Problema observado

Ao editar o produto `426` e selecionar frames para o tour 360, o navegador registrava `POST /produtos/api/upload_tour360_frame 400`. Em seguida, o JavaScript apresentava `Unexpected token '<', "<!doctype ..." is not valid JSON`. Também foi observado `POST /produtos/autosave/426 400`.

### Diagnóstico

A aplicação utiliza proteção CSRF global. O formulário administrativo já possuía o campo `csrf_token`, mas os `fetch()` usados pelo upload do tour, pelos uploads de fotos e vídeos e pelo autosave não enviavam o valor no cabeçalho `X-CSRFToken`. O servidor devolvia a página HTML de erro da proteção CSRF, e o código tentava executar `response.json()` sobre esse HTML.

O `404` da imagem antiga registrada no log é independente do erro do tour: trata-se de uma referência de foto legada inexistente no armazenamento público e não é a causa do `400` do upload.

### Soluções implantadas

- Adicionado o envio de `X-CSRFToken` nos uploads de fotos, vídeos e frames do tour 360.
- Adicionado o envio de `X-CSRFToken` no endpoint de autosave.
- Criado leitor de resposta segura no JavaScript do formulário:
  - interpreta JSON quando o servidor retorna JSON;
  - identifica redirecionamento ou HTML de erro;
  - exibe mensagem orientando recarregar a página quando a sessão ou o token expirarem;
  - evita o erro técnico `Unexpected token '<'` no navegador.
- Mantida a proteção CSRF ativa; não foi necessário isentar o novo endpoint.

### Validações

- `node --check app/static/js/produtos_form.js` — aprovado.
- `node --check app/static/js/produtos_autosave.js` — aprovado.
- Verificação de `X-CSRFToken` nos três uploads e no autosave — aprovada.
- `git diff --check` — aprovado.


## 02/10/2026 — Galeria de fotos no detalhe do catálogo legado

### Problema

O detalhe em `/catalogo/produto/<slug>` carregava somente `Produto.foto_url`, embora o cadastro já permitisse várias fotos relacionadas em `Produto.fotos`. Em dispositivos antigos, como o iPad Mini 1 com WebKit/iOS antigo, o cliente não conseguia visualizar as demais imagens do produto.

### Solução implantada

A rota do catálogo passou a carregar `Produto.fotos` com `subqueryload`, respeitando a ordenação existente da relação, que prioriza a foto principal. O template agora monta uma galeria com a foto principal, miniaturas, contador e setas anterior/próxima. Produtos legados sem registros em `Produto.fotos` continuam usando `Produto.foto_url` como fallback.

A implementação visual foi feita com técnicas compatíveis com o navegador antigo: `float`, `inline-block`, botões HTML simples, `var`, `addEventListener`, `classList`, `getAttribute` e navegação por códigos de tecla. Não foi introduzida dependência de CSS Grid, `const`, `let` ou APIs modernas obrigatórias no fluxo da galeria. O cliente pode tocar em uma miniatura, usar as setas, deslizar para aplicar o zoom já existente e usar as setas esquerda/direita do teclado.

As miniaturas utilizam o proxy de imagem com tamanho reduzido (`t160`) para preservar desempenho no iPad, enquanto a imagem principal utiliza a URL otimizada do catálogo. A funcionalidade foi mantida separada do detalhe moderno em `/loja`, sem alterar seus controles avançados.

### Validações

- Parsing Jinja do template — aprovado.
- JavaScript renderizado com expressões Jinja substituídas — aprovado com `node --check`.
- Teste específico da galeria legada — aprovado.
- Suíte completa — **66 testes aprovados**, com apenas o aviso já conhecido do Flask-Limiter sobre armazenamento em memória nos testes.
- `git diff --check` — aprovado.

Uma checagem inicial de compatibilidade acusou falso positivo porque o comentário explicativo continha a expressão `aspect-ratio`; a implementação da galeria não depende dessa propriedade. A validação foi corrigida para verificar o JavaScript efetivo e passou.


## 02/10/2026 — Navegação e ajuste visual da home do catálogo no iPad

### Problemas observados

Na área `/catalogo`, o clique na logo levava para a home da loja virtual (`/loja`) em vez de retornar à home do catálogo. Também foi observado no iPad Mini que o cabeçalho ficava carregado, as categorias formavam uma faixa horizontal cortada e a home tinha espaçamento excessivo entre busca, filtros e produtos.

### Soluções implantadas

O link da logo foi corrigido para apontar para `catalogo.index`, com rótulo acessível indicando o início do Catálogo. Para manter o acesso à loja virtual, foi incluído um botão separado “Loja virtual” no cabeçalho, apontando explicitamente para `loja.index`.

O layout da home foi reorganizado para reduzir o espaço vertical do hero, ampliar a busca principal e alinhar o conteúdo à esquerda em telas de tablet. Os filtros de categoria passam a quebrar em múltiplas linhas a partir de 720px, evitando a sensação de conteúdo cortado no iPad. As imagens dos cards receberam altura definida, além do `aspect-ratio`, para manter dimensões consistentes em navegadores antigos que não suportam essa propriedade. Também foram reduzidos os espaçamentos entre seções.

As alterações preservam as técnicas de compatibilidade com iOS antigo: flexbox com prefixos WebKit, margens reais em vez de `gap`, controles com tamanho mínimo para toque e sem dependência de APIs modernas obrigatórias.

### Validações

- Parsing Jinja dos templates base e índice — aprovado.
- JavaScript dos templates após substituição das expressões Jinja — aprovado com `node --check`.
- Testes estáticos de navegação e layout — aprovados.
- Suíte direcionada de regressões — **18 testes aprovados**.
- `git diff --check` — aprovado.


## 02/10/2026 — Desempenho do catálogo no iPad Mini 1 e navegação por toque

### Contexto e auditoria

O `/catalogo` é usado presencialmente para consultar rapidamente produtos com o cliente. A auditoria identificou que já existiam algumas medidas positivas: proxy local de imagens com conversão automática para JPEG quando o navegador não aceita WebP, cache público das imagens por 30 dias, redimensionamento sob demanda por largura, thumbnails na busca, CSS com prefixos WebKit, layout por `float` no detalhe e navegação básica por miniaturas.

O principal gargalo era compatibilidade: o iPad Mini 1/iOS 9 não entende `loading="lazy"` como lazy loading real. Assim, mesmo com o atributo presente, a home podia iniciar o download das imagens dos três blocos SSR — destaques, lançamentos e promoções — totalizando até 24 imagens. Além disso, os cards usavam thumbnails fixas `t280`, que podiam cair em fallback mais pesado, e o catálogo carregava a folha completa de Bootstrap Icons, aproximadamente 92 KB, embora utilizasse poucos ícones.

No detalhe, a foto principal era requisitada sem largura redimensionada e as miniaturas seguintes também ficavam sujeitas a fallback de imagem grande. A galeria tinha toque para zoom, mas ainda não possuía swipe horizontal confiável para trocar fotos.

### Medidas implantadas

#### Home `/catalogo`

- Implementado lazy loading próprio compatível com iOS 9 usando `data-src`, cálculo de proximidade da viewport e eventos de scroll/resize com agendamento; não depende de `IntersectionObserver` nem do suporte nativo a `loading="lazy"`.
- Somente as três primeiras imagens de destaques são carregadas imediatamente; lançamentos, promoções e demais cards entram progressivamente quando se aproximam da viewport.
- Cards passaram a utilizar `convert_resized_url(..., 220)`, entregando uma imagem dimensionada ao uso real em vez de depender apenas do sufixo de thumbnail.
- Resultados carregados por filtro de categoria também usam o lazy loading próprio.
- Fallback de erro da home foi simplificado para o placeholder local, evitando uma segunda tentativa pesada com a imagem original.
- O context processor deixou de consultar configurações `loja_%` sem uso no catálogo e só carrega categorias quando o endpoint é a home `catalogo.index`. Isso evita consultas repetidas no detalhe do produto.
- O catálogo passou a usar `bootstrap-icons-loja.css`, o subconjunto reduzido já existente, com os cinco codepoints adicionais necessários (`bag`, `grid-fill`, `heart-fill`, `share` e `tag-fill`). O asset CSS caiu de aproximadamente 92 KB para 4 KB.

#### Detalhe do produto no catálogo

- A foto principal passou a ser servida por `convert_resized_url(..., 760)`, reduzindo a transferência sem perder qualidade útil para a coluna de apresentação.
- Miniaturas passaram a usar largura 96 e carregamento sob demanda; apenas a primeira miniatura é solicitada no carregamento inicial.
- A faixa de miniaturas agora é horizontal, sem quebra, com `overflow-x: auto`, `-webkit-overflow-scrolling: touch` e alvos de toque maiores de 72–76 px.
- Ao trocar a foto, a miniatura ativa é automaticamente mantida visível no carrossel horizontal, inclusive quando o cliente navega pelas setas.
- Implementado swipe horizontal na imagem principal: arrastar para a esquerda avança, arrastar para a direita volta; movimentos verticais continuam permitindo a rolagem normal da página.
- Mantidos o duplo toque para zoom, setas e teclado, com listeners sem a opção `passive`, preservando compatibilidade com WebKit antigo.
- Foi definida altura explícita para a área principal da galeria, mantendo o layout estável em navegadores que não suportam `aspect-ratio`.

### Conflitos e ajustes durante a implementação

- A primeira validação do JavaScript encontrou um arquivo temporário antigo de inspeção em `/tmp`, que ainda continha Jinja não renderizado (`{{ produto.id }}`). O arquivo foi removido e a validação passou a gerar nomes temporários limpos a cada execução.
- O teste inicial do swipe procurava o texto `deltaX >= 45`, mas a implementação usa corretamente `Math.abs(deltaX) >= 45` para aceitar arrastes nos dois sentidos. O teste foi corrigido para validar a condição real.
- O editor encontrou três blocos idênticos de fallback de imagem na home e recusou um patch ambíguo. A alteração foi aplicada em lote com assertiva de que exatamente três ocorrências seriam substituídas, evitando mudanças acidentais.
- O teste de ícones confirmou que o subconjunto reduzido não tinha todos os ícones do catálogo; os cinco codepoints ausentes foram adicionados antes da troca do asset.

### Validações

- Parsing Jinja dos templates base, índice e detalhe — aprovado.
- `py_compile` das rotas e testes — aprovado.
- `node --check` dos três scripts extraídos dos templates — aprovado.
- Auditoria dos ícones usados contra o subconjunto reduzido — nenhum ícone ausente.
- Testes direcionados — **21 aprovados**.
- Suíte completa — **68 aprovados**, com apenas o aviso já conhecido do Flask-Limiter sobre armazenamento em memória nos testes.
- `git diff --check` — aprovado.

## 02/10/2026 — Cache offline do catálogo para navegação rápida no iPad Mini 1

### Contexto e limitação encontrada

Foi solicitado suporte a Service Worker para permitir navegação instantânea e offline no `/catalogo`. Durante a implementação foi considerada a compatibilidade do equipamento informado: o iPad Mini 1, normalmente limitado ao iOS 9.3.x, não possui suporte a Service Workers. Portanto, somente adicionar `navigator.serviceWorker.register()` não resolveria o problema nesse aparelho.

### Solução implantada

Foi implementado o Service Worker `m4-catalogo-v1`, servido pela própria aplicação em `/catalogo/service-worker.js`, com escopo restrito a `/catalogo/`. O worker pré-carrega o shell do catálogo, a folha reduzida de ícones, fonte, logo, favicon e placeholder. As páginas HTML e assets visitados são armazenados em cache para abertura rápida nas visitas seguintes. APIs de busca e demais endpoints dinâmicos não são interceptados como cache-first, evitando resultados antigos de pesquisa. Em caso de falha de rede, o worker retorna o catálogo em cache para navegação e o placeholder para imagens não disponíveis.

O registro do worker só ocorre quando o navegador oferece `navigator.serviceWorker`, com tratamento silencioso de erro para não prejudicar o funcionamento normal do catálogo. O endpoint envia `Service-Worker-Allowed: /catalogo/` e `Cache-Control: no-cache`, permitindo que novas versões do worker sejam detectadas corretamente.

Para atender especificamente o iPad Mini 1/iOS 9, foi adicionado um fallback AppCache legado. O HTML do catálogo inclui o manifesto somente quando o User-Agent é iPad ou iPhone, evitando ativar AppCache desnecessariamente em navegadores modernos. O manifesto `/catalogo/offline.manifest` mantém em cache o shell e assets leves, permite rede para APIs e proxy de imagens e define fallback para `/catalogo/`.

### Conflitos e decisões

O conflito principal foi entre o requisito de Service Worker e a capacidade real do dispositivo legado. A decisão foi não fingir compatibilidade: navegadores modernos usam Service Worker, enquanto o iPad Mini 1 usa AppCache, que é a alternativa disponível no iOS 9. O escopo foi limitado ao catálogo para não interferir na loja virtual, checkout, APIs de busca ou administração.

Também foi adotada sintaxe ES5 no worker para reduzir riscos em navegadores antigos que eventualmente suportem partes da API, e foram configurados cabeçalhos de atualização para impedir que o próprio arquivo do worker fique preso em cache antigo.

### Validações

A rota do Service Worker, o manifesto e seus cabeçalhos foram testados. O JavaScript do worker passou no `node --check`, o template Jinja foi validado, o manifesto foi validado por estrutura e a suíte completa passou com **70 testes aprovados**. Permaneceu apenas o aviso conhecido do Flask-Limiter sobre armazenamento em memória durante os testes.

## 05/10/2026 — Correção das fotos dos cards na home do `/catalogo` no iPad Mini 1
### Sintoma observado
Na home do catálogo, as fotos dos cards não carregavam ou permaneciam no placeholder. Ao abrir uma categoria, as imagens carregavam em quantidade significativamente maior. O comportamento foi reportado especificamente no iPad Mini 1/iOS 9.

### Diagnóstico
A comparação do HTML e das rotas encontrou uma regressão introduzida na otimização anterior: a home SSR usava `convert_resized_url(..., 220)`, que faz redimensionamento sob demanda no proxy Flask (`/catalogo/image-proxy/...?...w=220`). Já a API das categorias usava `convert_thumb_url(..., 't280')`, apontando para thumbnails pré-geradas. Assim, a home disparava várias conversões/downloads simultâneos pelo backend, enquanto as categorias usavam o caminho leve já validado.

Além disso, o fallback da home havia sido reduzido diretamente ao placeholder, sem uma segunda tentativa pela imagem original. Se uma thumbnail não existisse ou falhasse, o card ficava definitivamente sem a foto.

### Solução implantada
- Os três blocos SSR da home — Destaques, Últimos Cadastrados e Promoções — passaram a usar `convert_thumb_url(p.foto_url, 't280')`, alinhando o fluxo com as categorias.
- Foi adicionado fallback progressivo: em erro da thumbnail, o navegador tenta `convert_image_url(p.foto_url)` e somente depois usa o placeholder local.
- O lazy loading legado por `data-src`, eventos de scroll/resize e carga inicial das imagens próximas foi preservado, mantendo compatibilidade com iOS 9.
- O comportamento de imagens da API de categorias não foi alterado.

### Conflitos e solução
O editor encontrou três blocos SSR com linhas idênticas e recusou patches sem contexto exclusivo. A alteração foi aplicada bloco a bloco, com contexto das seções Destaques, Últimos Cadastrados e Promoções. O fallback restante foi substituído em lote com assertiva de exatamente duas ocorrências, evitando alterações fora da home.

### Validações
- Template Jinja da home — compilado com sucesso.
- A home não contém mais `convert_resized_url(p.foto_url, 220)`.
- Os três blocos usam thumbnail `t280` e fallback da imagem original.
- `pytest -q tests/test_pagespeed_regressions.py` — **21 testes aprovados**.
- `git diff --check` — aprovado.

## 05/10/2026 — Correção das fotos no detalhe do produto do `/catalogo`
### Sintoma observado
O detalhe do produto apresentava o mesmo comportamento da home: a foto principal ou as miniaturas podiam permanecer no placeholder, especialmente no iPad Mini 1/iOS 9, embora a navegação por categorias carregasse imagens normalmente.

### Diagnóstico
A galeria do detalhe ainda usava `convert_resized_url` com redimensionamento sob demanda para a foto principal (`w=760`) e para as miniaturas (`w=96`). Esse caminho exigia novas conversões pelo proxy Flask. Além disso, o fallback JavaScript da troca de foto usava `data-original`, que pode ser uma URL WebP do CDN e não é exibível nativamente pelo iOS 9.

### Solução implantada
- A foto principal passou a ser carregada pelo `convert_image_url`, que mantém o proxy de compatibilidade e entrega JPEG para navegadores sem suporte a WebP.
- As miniaturas passaram a usar o thumbnail pré-gerado `t280`, o mesmo caminho validado na home e nas categorias.
- Cada miniatura passou a guardar uma URL compatível em `data-fallback`.
- O fallback da troca de fotos agora tenta `data-fallback` antes de considerar a URL original, evitando depender diretamente do WebP no iPad Mini 1.
- Zoom, swipe, setas, teclado e a navegação horizontal das miniaturas foram preservados.

### Validações
- Template Jinja do detalhe compilado com sucesso.
- Removidas da galeria as URLs `convert_resized_url(..., 760)` e `convert_resized_url(..., 96)`.
- `pytest -q tests/test_pagespeed_regressions.py` — **21 testes aprovados**.
- `git diff --check` — aprovado.

## 05/10/2026 — Vídeos do produto via YouTube na `/loja`
### Objetivo
Reduzir o consumo de banda e o armazenamento no R2 para vídeos demonstrativos, permitindo que o cliente assista ao vídeo sem sair da página pública do produto.

### Implementação
- Criado `app/utils/youtube.py` com validação de hosts e extração de IDs para links `youtube.com`, `youtu.be`, Shorts, Embed e Live.
- Links válidos são normalizados para `https://www.youtube.com/watch?v=ID`.
- O player público usa `youtube-nocookie.com` e somente é criado após o cliente clicar na prévia (`loading=lazy`), evitando carregar o player do YouTube na abertura da página.
- A prévia usa a thumbnail pública do vídeo e mantém o vídeo dentro do detalhe da `/loja`.
- Vídeos antigos hospedados no R2 continuam funcionando com o elemento HTML `<video>`.
- O cadastro administrativo ganhou campo para adicionar link do YouTube, título opcional e prévia; o upload de MP4/WebM/MOV foi preservado como alternativa legada.
- O salvamento normal e o autosave aplicam a mesma normalização e bloqueiam URLs externas arbitrárias.
- O ícone `bi-youtube` foi incluído na folha reduzida de Bootstrap Icons da loja.

### Segurança e compatibilidade
- Não é aceito domínio externo como vídeo legado, mesmo que tente imitar o caminho `produtos/videos/`.
- O embed utiliza `rel=0` e `modestbranding=1`.
- Não há autoplay automático; a reprodução começa somente por ação do cliente.
- Títulos e múltiplos vídeos continuam suportados.

### Validações
- `pytest -q tests/test_pagespeed_regressions.py` — **23 testes aprovados**.
- `node --check app/static/js/produtos_form.js` — aprovado.
- Templates Jinja da loja e do formulário administrativo — compilados com sucesso.
- `git diff --check` — aprovado.

## 05/10/2026 — Refinamento visual dos vídeos YouTube
### Ajustes solicitados
O bloco de vídeos do formulário administrativo ocupava espaço excessivo e provocava rolagem horizontal. Na loja pública, a prévia exibia o texto “Reproduzir no YouTube”, quando a experiência desejada era um botão de play mais limpo.

### Soluções
- Reorganizado o cabeçalho do bloco administrativo com layout flexível e quebra responsiva.
- Removida a largura mínima fixa de 260px do campo de URL.
- Em telas estreitas, o campo ocupa uma linha e os botões se distribuem na linha seguinte.
- O container passou a usar `min-width: 0` e `overflow: hidden` para impedir vazamento horizontal.
- A prévia pública agora exibe somente um botão visual de play sobre a thumbnail.
- O texto foi removido visualmente, mas o `aria-label` permanece para acessibilidade.
- Removido o ícone Bootstrap `bi-youtube` que deixou de ser utilizado pela loja.

### Validações
- `pytest -q tests/test_pagespeed_regressions.py` — **24 testes aprovados**.
- `node --check app/static/js/produtos_form.js` — aprovado.
- Templates Jinja alterados — compilados com sucesso.
- `git diff --check` — aprovado.

## 05/10/2026 — Salvamento do produto permanece na edição
### Comportamento anterior
Ao salvar um produto, o sistema sempre redirecionava para a lista principal de `/produtos`, obrigando a reabrir o cadastro para continuar trabalhando em outras abas.

### Comportamento implantado
- O botão principal agora é **Salvar e permanecer**.
- Após salvar, o sistema retorna para a página de edição do mesmo produto.
- Um toast informa **Produto salvo com sucesso**.
- A aba ativa antes do envio é preservada, inclusive após editar preços, dados técnicos ou conteúdo de e-commerce.
- Foi adicionado o botão secundário **Salvar e voltar para a lista**, mantendo o fluxo antigo como opção explícita.
- Para novos produtos, o redirecionamento após o primeiro salvamento passa a usar automaticamente a URL de edição do produto recém-criado.
- Em caso de erro de validação, o formulário continua sendo exibido na própria página.

### Validações
- `pytest -q tests/test_produtos.py` — **3 testes aprovados**.
- `node --check app/static/js/produtos_form.js` — aprovado.
- Templates Jinja do formulário — compilados com sucesso.
- `git diff --check` — aprovado.


## 06/10/2026 — Conferência física e exportação do inventário de munições

### Solicitação e escopo
Foi solicitada uma planilha para envio ao Exército contendo os dados da loja e o inventário atual de munições por código, descrição, lote, identificação da embalagem, quantidade da embalagem e quantidade total, com data da conferência. O fluxo precisava aceitar leitor de código de barras e câmera do celular, considerando embalagens de 10, 30 e 50 unidades, além de permitir PDF e Excel.

### Implementação
- Criadas as tabelas `estoque_conferencias_municao` e `estoque_conferencia_municao_itens`, com migração Alembic `20261006_inventario_municoes.py`.
- Adicionado o menu **Estoque → Conferência de munições**, com abertura de conferência por data e observação.
- A identificação da embalagem pode ser informada por leitor USB ou pela câmera do celular usando `html5-qrcode`. Quando o código já existe no estoque disponível, produto, lote e quantidade são preenchidos a partir do registro; quando não existe, a tela permite selecionar a munição e informar lote e quantidade.
- Cada embalagem é registrada apenas uma vez por conferência, mantendo snapshot dos dados necessários para auditoria e exportação. A conferência pode ser finalizada e passa a ser somente para consulta.
- Criadas exportações `.xlsx` e `.pdf`, ambas com CNPJ, nome, endereço, CR, data da conferência e as colunas do inventário. Os dados da loja são capturados no momento da abertura a partir das configurações institucionais `loja_*`.

### Validações
- `python3 -m py_compile` dos modelos, rotas e migração — aprovado.
- `git diff --check` — aprovado.

## 06/10/2026 — Melhorias no fluxo de conferência de munições

A tela de conferência foi aprimorada para uso em celular: o campo de munição agora utiliza pesquisa digitável por código ou nome, mantendo a lista filtrável em vez de exigir rolagem manual. Conferências abertas continuam persistidas e podem ser acessadas pela ação **Continuar**, permitindo fechar a tela e retomar a sessão posteriormente com todas as embalagens já salvas.

O fluxo de leitura foi alterado para não salvar imediatamente após o bip. Depois que o leitor físico ou a câmera recebem a identificação da embalagem, o foco passa automaticamente para o campo **Lote**; o lote é convertido para maiúsculas enquanto é digitado e também é normalizado no servidor. Enter no lote avança para a quantidade, e Enter na quantidade registra a embalagem.

Os relatórios PDF e Excel passaram a consolidar as embalagens por código, descrição, calibre e lote. Cada linha mostra as identificações lidas, a quantidade de embalagens e a quantidade total de munições. Assim, três embalagens de 10 unidades do código 10029935 aparecem como 3 embalagens e 30 munições, sem perder as identificações individuais para rastreabilidade.

Validações desta rodada: compilação dos módulos alterados e `git diff --check` após a implementação.


## 06/10/2026 — Modo legado para iPad mini 1 e layout compacto do inventário

O módulo completo de conferência de munições passou a detectar o iPad mini 1 e versões antigas do iOS pelo navegador. Nessa situação, o botão de câmera é ocultado e a interface informa o uso de leitor Bluetooth configurado no modo teclado (HID). O leitor envia o código para o campo de identificação e a rotina compatível com Safari antigo usa `XMLHttpRequest`, eventos tradicionais e JavaScript ES5, sem `fetch`, `async/await`, arrow functions, optional chaining ou template literals.

Em navegadores modernos, a câmera continua disponível e a biblioteca de leitura é carregada somente quando necessária. O foco após o bip permanece no lote, com avanço por Enter para quantidade e registro. A pesquisa por código ou nome continua disponível no campo de munição.

A tela de histórico e a tela operacional receberam tipografia e espaçamentos menores, tabela responsiva e contenção de overflow horizontal. O bloco global de notificações também foi convertido de `async/fetch` para `XMLHttpRequest` e o menu passou a usar laço compatível com navegadores antigos, evitando erro de parsing do Safari iOS 9.

Validações: compilação Python, verificação de ausência de sintaxe moderna no JavaScript do modo legado, `git diff --check` e suíte existente com 74 testes aprovados.


## 06/10/2026 — Correção do botão de registro após múltiplas leituras

Corrigido um erro no callback assíncrono da tela de conferência. Quando a tabela já possuía itens, a rotina tentava remover novamente a linha vazia `emptyRow`, gerava uma exceção JavaScript depois que o servidor já havia salvo o registro e deixava o botão com aparência desabilitada. A remoção agora verifica se a linha ainda existe antes de removê-la, permitindo que o novo item seja inserido imediatamente na lista sem atualizar a página.


## 06/10/2026 — Logo e quebra de linha no PDF do inventário

O cabeçalho do PDF de inventário passou a utilizar a logo institucional `app/static/img/logo_docs.png`, posicionada ao lado do título e dos dados da loja. A tabela agora renderiza as células com `Paragraph` do ReportLab, mantendo largura fixa para quantidade de embalagens e quantidade total. As identificações das embalagens são quebradas dentro da própria célula, uma por linha quando necessário, evitando que listas com mais de 4, 10 ou 20 códigos invadam as colunas seguintes. A altura da linha cresce automaticamente e o cabeçalho continua sendo repetido em novas páginas.

Validações: PDF sintético com 22 identificações na mesma linha gerado com sucesso, logo localizada, compilação Python aprovada, `git diff --check` aprovado e suíte existente com 74 testes aprovados.


## 06/10/2026 — Otimização do espaço no PDF do inventário

O PDF foi reorganizado para exibir a logo e as informações da loja no topo, com o título **INVENTÁRIO FÍSICO DE MUNIÇÕES** centralizado logo abaixo e imediatamente antes da tabela. A coluna de identificações deixou de inserir uma quebra forçada após cada embalagem; os códigos agora permanecem na mesma linha enquanto houver espaço e quebram naturalmente dentro da própria célula quando necessário. Isso reduz a altura das linhas e conserva as colunas de quantidade de embalagens e quantidade total alinhadas.


## 06/10/2026 — Lista de conferências responsiva no celular

Corrigida a visualização da lista de conferências de munições em telas pequenas. A tabela continua disponível no PC, enquanto celulares passam a usar cartões empilhados com data, status, quantidade de embalagens, quantidade de munições, observação e botão **Continuar/Consultar** em largura total. Também foram ajustados os campos de abertura da conferência para ocuparem a largura disponível no celular, evitando que a lista fique escondida ou ultrapasse a viewport.

Validações: compilação Python, `git diff --check` e suíte existente com 74 testes aprovados.


## 06/10/2026 — Detalhes e embalagens lidas responsivos no celular

Corrigida a tela de visualização e lançamento do inventário em celulares. A tabela horizontal de embalagens lidas agora é substituída por cartões verticais em telas pequenas, exibindo código, descrição, calibre, lote, identificação da embalagem, quantidade e total sem exigir rolagem lateral. Novas leituras inseridas pelo celular também são adicionadas ao conjunto de cartões sem atualizar a página. O endereço da loja deixou de ocupar o cabeçalho da lista e passou para uma linha própria no mobile, evitando sobreposição com o título **Embalagens lidas**.

Validações: template Jinja compilado diretamente, compilação Python, `git diff --check` e suíte existente com 74 testes aprovados.


## 07/10/2026 — Compatibilidade da importação de clientes TD

### Solicitação e escopo
Foi revisado o fluxo de importação em `/importacoes` para a planilha de clientes exportada do Tiro Digital (TD). A central `/importacoes` direciona o usuário autenticado para `/importar?tipo=clientes`; o processamento é realizado por `app/services/importacao.py`. A revisão e os testes foram executados no clone do repositório, sem conexão ou gravação no banco de dados da loja.

### Diagnóstico da exportação
A planilha examinada tem 985 linhas de dados e 67 colunas. Além dos campos básicos, contém campos de documentos e registros, parentes, datas, contatos secundários, três endereços e níveis de atirador. O fluxo anterior reconhecia alguns campos pelo cabeçalho, mas não mapeava corretamente os cabeçalhos `End1/End2/End3`, `CR Validade` e campos TD adicionais; também atribuía células vazias sobre dados existentes, não importava os contatos/endereço como relações e executava uma consulta por linha ao procurar o cliente.

### Alterações implementadas
- A leitura da planilha de clientes passou a usar modo `read_only` e a carregar clientes, contatos e endereços existentes em lote, com índice em memória por CPF/CNPJ sem máscara, evitando consultas individuais por linha.
- A criação e atualização continuam identificadas por CPF/CNPJ; a formatação do documento existente é preservada. Os dados preenchidos da planilha atualizam o cadastro e células vazias não apagam informações existentes.
- Foram adicionados mapeamentos para os campos TD de razão social, sexo, profissão, RG/emissor, matrícula, CR/emissor/validade, nacionalidade, nascimento, estado civil, inscrições estadual/municipal, nomes dos pais, naturalidade, SIGMA/SINARM, indicadores e níveis de atirador.
- Telefones e e-mails secundários são armazenados em `ContatoCliente`; os endereços TD são armazenados em `EnderecoCliente`, com atualização não destrutiva e suporte aos três grupos de endereço.
- A gravação é feita em uma transação única, com rollback em caso de erro. A interface informa contagens agregadas de clientes criados e atualizados.
- Foram adicionados testes automatizados com dados sintéticos para criação, atualização, preservação de células vazias, datas, flags, contatos, endereço e rejeição de planilha sem CPF/CNPJ.

### Validações
- `python3 -m pip install -r requirements.txt` — executado porque SQLAlchemy e pytest não estavam disponíveis no ambiente. A instalação concluiu; o resolvedor reportou incompatibilidades de versão com alguns pacotes globais preexistentes do sandbox (boto3/botocore/urllib3, idna, cryptography e lxml), sem impedir os testes do projeto.
- `pytest -q tests/test_importacao_clientes_td.py` — **2 testes aprovados**.
- Prova de importação da planilha anexada em aplicação Flask com banco SQLite em memória: **985 linhas processadas, 985 clientes criados, 1.018 endereços e 1.857 contatos**. Nenhum banco externo foi acessado; os totais são agregados e nenhum dado pessoal foi registrado aqui.
- `python3 -m py_compile app/services/importacao.py` e `git diff --check` — aprovados.

### Limitação identificada
O modelo `Cliente` não possui coluna persistida para classificar Pessoa Física/Jurídica. O documento é aceito como CPF/CNPJ, mas a categoria de pessoa não pode ser armazenada pelo importador sem alteração de esquema e migração de banco. Essa alteração não foi presumida nem aplicada; exige decisão/modelagem e migração separadas antes de afirmar que a categoria fica persistida.

Também não há campos correspondentes no modelo para os códigos numéricos auxiliares de UF/cidade de nascimento, estado civil e UF/cidade dos endereços. A importação usa os nomes legíveis dessas localidades; os códigos auxiliares não são persistidos. Portanto, o arquivo é reconhecido e seus dados cadastrais mapeáveis são importados, mas não se deve dizer que os 67 valores de coluna são reproduzidos integralmente no banco atual.

### Segurança e implantação
O endpoint segue protegido por `login_required`. As alterações foram feitas somente no clone local da branch `main`; **não houve importação na loja em produção, commit, push ou migração do banco**. Antes da carga real, recomenda-se backup do banco e execução por operador autorizado no ambiente da loja.


## 07/10/2026 — Diagnóstico do HTTP 500 em `/importacoes`

### Diagnóstico somente leitura
Com autorização do usuário, foi consultado o PostgreSQL em transação somente leitura, com limite de conexão e de execução. O banco informa `alembic_version = 20261006_inventario_municoes`, que era o head do repositório antes desta correção. As tabelas `clientes`, `clientes_contatos`, `clientes_enderecos` e `importacoes_log` existem. `importacoes_log` está vazia no momento da consulta e **não contém a coluna `tipo`**, embora `ImportacaoLog` declare esse campo e a rota `/importacoes/` faça uma consulta ORM que seleciona todas as colunas do modelo. Isso causa erro de coluna inexistente no PostgreSQL e explica o HTTP 500.

A migração antiga `447f399d6bc1_adicionar_coluna_tipo_em_importacoes_log.py`, cujo título promete adicionar `tipo`, não chama `op.add_column`; ela cria índices de vendas. A migração seguinte também não adiciona o campo. A rota local, com o esquema completo gerado pelo modelo em SQLite, responde HTTP 200.

### Correção preparada (não aplicada)
- Criada a migração aditiva `20261007_importacoes_tipo`, filha do head `20261006_inventario_municoes`, adicionando `importacoes_log.tipo VARCHAR(50) NOT NULL DEFAULT 'produtos'`.
- O default atende registros/insertes anteriores sem fornecer `tipo`; como a tabela estava vazia na inspeção, não há linhas existentes a reclassificar.
- O modelo `ImportacaoLog` foi alinhado ao default server-side e foi adicionado teste de regressão para abrir a central de importações.
- Validações: `pytest -q` — **77 testes aprovados**; compilação Python, validação de grafo Alembic e `git diff --check` aprovados.

**No momento deste diagnóstico, a migração ainda não havia sido aplicada**: a autorização inicial era somente para verificar o banco, então a alteração de esquema aguardava confirmação explícita. A aplicação aprovada posteriormente está registrada abaixo. Até a confirmação, nenhum registro ou esquema foi alterado.


### Aplicação autorizada — 07/10/2026
Após confirmação explícita do usuário, a migração `20261007_importacoes_tipo` foi aplicada ao PostgreSQL. A pré-condição foi revalidada imediatamente antes da execução: revisão `20261006_inventario_municoes`, coluna ausente e zero linhas em `importacoes_log`. A pós-validação confirmou revisão `20261007_importacoes_tipo`, coluna `tipo` presente e zero linhas preservadas/alteradas na tabela de log. A aplicação Flask conectada ao mesmo banco executou `GET /importacoes/` e recebeu **HTTP 200**. A migração foi aplicada via Alembic com limite de espera para lock e timeout de instrução; nenhum outro upgrade foi solicitado e nenhuma tabela de clientes foi alterada.


## 07/10/2026 — Teste prático do upload TD pelo fluxo HTTP

Foi realizado teste de ponta a ponta pelo `POST /importar` com `tipo=clientes` e o arquivo TD anexado, em aplicação Flask de teste usando exclusivamente SQLite em memória (sem conexão ou escrita no PostgreSQL de produção). O POST foi seguido pelo GET da página de retorno.

- Primeira passagem: POST redirecionou normalmente, página final HTTP 200; mensagem agregada **985 criados / 0 atualizados**. Banco temporário ao final: 985 clientes, 1.018 endereços, 1.857 contatos.
- Segunda passagem do mesmo arquivo: POST e página final HTTP 200; **0 criados / 985 atualizados**. As contagens permaneceram idênticas, sem duplicar clientes, endereços ou contatos.
- Resultado: fluxo de upload → validação → importação → commit → retorno da interface aprovado para criação e reimportação. Nenhuma linha da planilha foi aplicada à base de produção nesta prova.


## 07/10/2026 — Importação definitiva de clientes TD em produção

Após solicitação explícita, foi executada uma pré-verificação somente leitura contra a base de produção. A planilha tinha 985 documentos únicos, sem linhas sem nome/documento e sem duplicatas; 902 documentos correspondiam a clientes existentes e 83 eram novos. A transação foi revalidada imediatamente antes da execução e bloqueou temporariamente os registros de clientes, contatos e endereços existentes para evitar sobrescrita concorrente durante a carga.

A importação foi concluída pelo serviço `importar_clientes`, que faz um commit único: **83 clientes criados, 902 atualizados, 985 linhas processadas**. As contagens de tabelas antes/depois foram: clientes 906 → 989; endereços 1.204 → 1.331; contatos 2.252 → 2.413. Na reconciliação posterior, os 985 documentos da planilha estavam presentes e não havia documento ausente nem duplicidade por chave normalizada. Nenhum valor pessoal foi impresso nos relatórios da operação.

Foi também criado e conferido um único registro agregado em `importacoes_log` (`tipo=clientes`, 83 novos, 902 atualizados, total 985), visível no histórico da central. Nenhuma migração adicional foi executada nesta carga.


## 07/10/2026 — Migração aditiva de tipo de pessoa e códigos de localidade

Após pedido explícito, foi aplicada via Alembic a revisão `20261007_pf_pj_localidade`, sucessora de `20261007_importacoes_tipo`. Em `clientes`, foram adicionadas as colunas anuláveis `tipo_pessoa`, `codigo_uf_nascimento`, `codigo_cidade_nascimento` e `codigo_estado_civil`. Em `clientes_enderecos`, foram adicionadas `codigo_estado` e `codigo_cidade`. Os códigos usam texto (`VARCHAR(20)`) para preservar zeros à esquerda; a migração não inclui defaults, restrições novas ou backfill.

A validação pós-migração confirmou a revisão Alembic, a presença dos seis campos, as contagens inalteradas (989 clientes, 1.331 endereços, 2.413 contatos) e `GET /importacoes/` com HTTP 200. Antes da aplicação, o código do modelo/importador foi alinhado para inferir Pessoa Física/Jurídica pela quantidade de dígitos do documento e ler os códigos TD sem apagar valores quando a célula está vazia. A suíte local passou: **78 testes**.

**Importante:** esta execução alterou somente o esquema. Os campos recém-adicionados dos registros existentes permanecem nulos; não foram preenchidos códigos nem reimportados dados. O código atualizado está no workspace do repositório e ainda precisa ser publicado/deployado para a aplicação produtiva começar a preencher os novos campos automaticamente.


## 07/10/2026 — Publicação e deploy da atualização TD

- O código de classificação automática PF/PJ e mapeamento dos códigos auxiliares TD foi publicado na branch `main` no commit `d1d3f9c` ([commit](https://github.com/mauriciobtsso/precificador-m4/commit/d1d3f9c9e3ec75c547f61ff338aaec9da2129ada)).
- O serviço `Loja-M4` no Render concluiu o deploy manual desse mesmo commit com estado **Deploy succeeded | Live**. O build foi concluído com sucesso; o processo iniciou o Gunicorn e o Render reconheceu a porta de serviço.
- Após o deploy, as sondagens HTTP públicas para `/` e `/importacoes/` (seguindo redirecionamentos) terminaram em **HTTP 200**.
- A suíte local foi repetida antes da publicação: **78 testes aprovados**; permaneceu apenas o aviso já conhecido do Flask-Limiter sobre armazenamento de limites em memória durante testes.
- Nenhuma reimportação de clientes nem alteração adicional de esquema foi executada durante este deploy. A migração `20261007_pf_pj_localidade`, descrita acima, já havia sido aplicada antes da publicação do código.


## 07/10/2026 — Responsividade da lista `/clientes`

A listagem desktop agora usa tabela de largura fixa com colunas proporcionais (28% nome, 18% documento, 16% telefone, 26% e-mail e 12% ações), permitindo quebra de nomes, telefones e e-mails longos sem ampliar a página. Em telas menores, foram mantidos os cartões mobile, com controles de ação acessíveis; busca e paginação também podem se acomodar em larguras reduzidas.

A contenção de largura e a quebra do cabeçalho flex foram escopadas à rota `clientes.index`. Foi identificada e contornada, somente nessa listagem, uma regra global antiga que ocultava todas as tabelas até 768 px: os cartões são mostrados abaixo de 768 px e a tabela volta a aparecer a partir desse breakpoint. Nenhuma outra página foi alterada visualmente por essa exceção.

Validação: `pytest -q` — **79 testes aprovados**; `py_compile` nos módulos/teste alterados e `git diff --check` — aprovados. Um ensaio com Chromium, aplicação de teste e dados sintéticos isolados em SQLite mediu `scrollWidth` do documento igual à largura do viewport em **320, 360, 390, 767, 768, 1024 e 1440 px**; confirmou também cartões abaixo de 768 px e tabela a partir de 768 px. Não houve acesso ou alteração ao banco de produção.

**Deploy em produção concluído:** as alterações foram publicadas na branch `main` no commit `64822c7` ([commit](https://github.com/mauriciobtsso/precificador-m4/commit/64822c7a9d1040838a79900cf37d047ce309891b)). O Render iniciou o Auto-Deploy após o push e confirmou o serviço `Loja-M4` como **Live** nesse commit, em 2m28s. Uma sondagem HTTP sem corpo em `https://loja.m4tatica.com.br/clientes/` respondeu **HTTP 200**. Nenhuma migração, importação ou alteração de dados de produção foi executada.

**Diretriz permanente solicitada pelo usuário:** após cada alteração de aplicação neste projeto, executar os testes, publicar na `main`, aguardar e confirmar o deploy de produção como **Live** e verificar por HTTP a rota impactada. Se surgir falha ou bloqueio, informar e pausar sem declarar a implantação concluída.


## 07/10/2026 — Conferência interna de dados de NF-e a partir de XML

### Solicitação e análise
Foi avaliada a solicitação de importar um XML de NF-e, permitir revisar valores e gerar um PDF semelhante à DANFE de referência. Os arquivos recebidos correspondem a uma NF-e autorizada e assinada digitalmente. Alterar valores/chave e reproduzir o layout da DANFE poderia apresentar dados modificados como se fossem a nota oficial. Por isso, o escopo implementado é uma **conferência interna**, e não a alteração do documento fiscal.

### Alterações implementadas
- Adicionada a rota autenticada `/admin/nfe/conferencia`, acessível no menu **Compras → Conferência XML (rascunho)**.
- Criado parser restrito para XML de NF-e, com limite de 2 MB, rejeição de `DOCTYPE`/entidades e máximo de 100 itens. Os bytes do XML são processados em memória e não são persistidos por esta funcionalidade.
- A tela preenche emitente, destinatário, número/série, chave de referência, totais, pagamento e itens. O usuário pode registrar valores e forma de pagamento **sugeridos** para comparação; a chave sugerida é apenas anotação interna e não é validada, assinada ou convertida em código de barras.
- O botão gera somente um relatório interno em PDF, de layout genérico, com marca d’água em todas as páginas **“RASCUNHO — SEM VALOR FISCAL”** e avisos **“NÃO É DANFE”** e **“NÃO É NF-e”**. Não inclui o logo/layout de DANFE, não altera XML, assinatura, protocolo ou autorização, e não cria barcode/QR Code fiscal.
- As respostas que exibem os dados do XML e o PDF usam `Cache-Control: no-store`. Nenhuma migração ou alteração de banco de dados foi necessária.
- Os testes usam exclusivamente dados sintéticos; nenhum conteúdo pessoal/comercial dos arquivos anexados foi copiado para o código ou fixtures.

### Validações
- `pytest -q tests/test_nfe_conferencia.py` — **4 testes aprovados**, incluindo limite e rejeição de XML com DTD/entidade, extração dos campos, fluxo de upload, PDF e validação de chave sugerida.
- `pytest -q` — **83 testes aprovados**; permaneceu somente o aviso já conhecido do Flask-Limiter sobre armazenamento em memória nos testes.
- `py_compile` nos módulos/testes alterados e `git diff --check` — aprovados.

### Limite fiscal e orientação de uso
O relatório é apenas material de conferência e não deve substituir, acompanhar ou ser apresentado como DANFE/NF-e. Para corrigir uma NF-e autorizada, a empresa deve verificar com o responsável fiscal o procedimento oficial cabível no emissor/SEFAZ. O fluxo mantém o XML original intocado.

### Publicação
A alteração foi preparada no clone local da branch `main`. A publicação e a verificação de deploy/rota serão registradas após a etapa operacional, seguindo a diretriz permanente do projeto.


### Resultado da publicação — 07/10/2026

- Código publicado na branch `main` no commit `ed58ed3` ([commit no GitHub](https://github.com/mauriciobtsso/precificador-m4/commit/ed58ed3)).
- Durante a compilação/deploy, a rota respondeu inicialmente HTTP 404; após a conclusão do deploy, a verificação pública final em `https://loja.m4tatica.com.br/admin/nfe/conferencia` respondeu **HTTP 302** para `/sistema-interno/login?next=%2Fadmin%2Fnfe%2Fconferencia`. O redirecionamento confirma que a rota está registrada e protegida por autenticação; nenhum acesso autenticado nem dado de produção foi submetido durante a sondagem.


## 08/10/2026 — Pré-validação do relatório de vendas de carrinho

### Solicitação e diagnóstico
Foi analisado o arquivo `08-10-26-Vendasdecarrinho-08_10_2026,09_45_58.csv` para verificar compatibilidade com **Importações → Vendas**, sem enviar registros ao banco de dados. O arquivo está em CSV UTF-8 e contém 45 cabeçalhos. A rota `/importar` aceita vendas somente em arquivo `.xlsx`; para vendas, chama `importar_vendas`, que usa `openpyxl` e espera o layout de relatório Excel já suportado, com campos como `Abertura`, `Fechamento`, `NF - nº`, `Produto`, `Valor` e `Itens - Qtd`. O CSV apresenta outro layout, com campos como `Data da Venda`, `Arma`, `Valor Total`, `Valor Final` e dados de aquisição, autorização, retirada e contrato.

A estrutura também não pôde ser reconstruída com segurança por leitores CSV comuns: a maior parte das linhas aparece como um único campo entre aspas e uma tentativa exploratória de desembrulhar encontrou linhas com 32 ou 45 campos, em vez de uma estrutura uniforme de 45 colunas. Portanto, não foi possível confirmar limites de registros nem mapear todos os valores sem risco de deslocar campos.

### Decisão de segurança e dados
**Nenhuma importação foi executada:** não houve conexão de leitura/escrita com o banco de produção, `importar_vendas` não foi chamado e nenhum registro de venda ou de histórico de importação foi criado. Nenhum nome, documento, número de série ou outro dado por linha foi copiado para este registro.

O importador atual não representa de forma estruturada todos os campos operacionais deste relatório (por exemplo, dados de arma, autorizações, guias e contrato). Não se deve convertê-lo automaticamente para o formato antigo sem definir como esses campos devem ser preservados e qual regra identifica uma venda para evitar duplicatas.

### Próxima etapa pendente
Aguardando o usuário escolher entre (1) enviar o relatório `.xlsx` no layout de vendas já aceito pela aplicação; ou (2) confirmar o escopo para criar um importador dedicado para este CSV, incluindo as regras de agrupamento/identificação das vendas e o tratamento dos campos extras. Até essa definição, o arquivo permanece apenas pré-validado e não importado.


## 08/10/2026 — Diretriz de linguagem para respostas de IA

A pedido do usuário, as respostas de inteligência artificial neste projeto devem seguir a técnica **ASD-STE100**. Em português, usar os princípios aplicáveis: frases curtas, palavras simples, voz ativa e termos consistentes. Não afirmar conformidade formal com regras de inglês técnico quando a resposta estiver em português.


## 08/10/2026 — Pré-validação de VENDAS.xlsx

### Estrutura e compatibilidade
O arquivo contém duas abas. **GERAL** tem 32 colunas e 476 linhas de dados; seus cabeçalhos correspondem ao importador de vendas atual. O perfil encontrou 215 linhas de resumo de venda e 261 linhas de item. Os 215 identificadores de agrupamento usados pela rotina atual são distintos. A soma de `Valor Total` das vendas é **R$ 92.831,53**, igual à soma dos itens que a rotina reconstruiria. Dez vendas sem itens são canceladas ou abertas (7 canceladas e 3 abertas); seus totais de origem não diferem do total calculado pelos itens.

A aba **ARMAS** tem 36 linhas de dados e 45 colunas. Ela não segue o esquema de itens aceito por `importar_vendas`. A rotina usa a aba ativa da pasta de trabalho, e a aba ativa deste arquivo é **ARMAS**. Portanto, enviar o arquivo original sem preparar a seleção da aba não é seguro; a rotina não escolheria `GERAL` automaticamente. Os dados específicos de ARMAS não foram incluídos na simulação de importação de `GERAL`.

### Valores que exigem tratamento
Em 119 das 215 vendas, `Descontos (%)` contém o símbolo `%`. O conversor atual `to_float` não aceita esse símbolo e gravaria **0** nesses percentuais. Os valores monetários de desconto em reais são lidos separadamente. Antes da carga, o percentual deve ser normalizado ou o conversor deve ser corrigido e testado.

### Limites da pré-validação
A simulação local da lógica atual, limitada à aba `GERAL`, estimou 215 vendas e 261 itens, sem duplicatas internas e sem diferença entre os totais por item e os totais de origem. A rotina de vendas não oferece proteção contra reimportação e não grava `ImportacaoLog`; uma segunda carga poderia duplicar vendas.

Ainda não foi possível consultar vendas existentes em produção: a central `/importacoes/` redirecionou para a tela de login e não há credencial de banco configurada neste ambiente. **Nenhuma consulta autenticada, importação ou gravação em produção foi feita.** Nenhum dado individual do arquivo foi copiado para este registro.

Antes da execução, é necessário confirmar que o escopo será a aba `GERAL` e verificar, com acesso autenticado, se há vendas duplicadas em produção. A aba `ARMAS` permanece fora do escopo aceito pelo importador atual.


## 08/10/2026 — Conferência de vendas existentes em produção

### Consulta de leitura
Com a sessão autenticada do usuário, a lista de vendas mostrou **20 registros** entre 08/10/2025 e 31/10/2025, com total agregado de **R$ 9.205,15**. A consulta de 01/11/2025 a 07/10/2026 retornou **zero registros**. O histórico de importações filtrado por vendas não mostrou importações anteriores; portanto, ele não serve como prova de que a tabela de vendas está vazia. A lista geral já continha 592 vendas.

A comparação das colunas visíveis (nome normalizado, data/hora e total bruto) encontrou 20 vendas da aba `GERAL` com o mesmo cliente e horário dos 20 registros existentes. Dezenove também têm o mesmo total bruto. Uma tem total bruto diferente. A planilha contém 22 vendas no intervalo de 08/10/2025 a 31/10/2025; duas não coincidem com registros existentes por cliente e horário.

A lista de vendas não exibe o número da NF. A abertura do detalhe de uma venda retornou erro HTTP 500. Assim, não foi possível comparar o número da NF nem confirmar a chave completa de duplicidade.

### Lote candidato e limites
Como opção conservadora, excluir as 20 vendas com cliente e horário coincidentes deixaria um lote de **195 vendas**, **236 itens** e total bruto de **R$ 82.726,38**. O lote inclui 177 vendas finalizadas, 14 canceladas e 4 abertas. Ele excluiria as 19 coincidências exatas de total e também a linha ambígua com total diferente. A aba `ARMAS` (36 linhas) continuaria fora do escopo do importador atual.

Nesse lote candidato, 108 percentuais ainda contêm `%`; o arquivo de trabalho precisaria converter esses textos em números antes da importação, pois `to_float` os transforma em zero. A pasta de trabalho original tem `ARMAS` como aba ativa; qualquer arquivo de trabalho também precisa selecionar `GERAL` como aba ativa.

**Nenhum arquivo foi enviado e nenhuma venda foi gravada em produção.** O lote candidato aguarda autorização explícita do usuário. A comparação por nome/horário é conservadora, mas não substitui a conferência do número da NF, que a tela de detalhes não permitiu fazer.

## 08/10/2026 — Tentativas autorizadas de importação de vendas não concluídas

### Arquivo preparado
Após autorização explícita do usuário, foi criada uma cópia temporária apenas com a aba `GERAL`, excluindo as 20 vendas com coincidência conservadora de cliente e horário. O lote tinha 195 vendas, 236 itens e total bruto de R$ 82.726,38; incluía 177 finalizadas, 14 canceladas e 4 abertas. Os 108 descontos textuais do lote foram convertidos em números. O arquivo original permaneceu inalterado.

A validação local com as mesmas regras de data e número do importador confirmou 195 vendas, 236 itens, datas legíveis e igualdade entre os totais das vendas e a soma dos itens. Isso valida a estrutura do lote, mas não substitui a resposta do ambiente de produção.

### Resultado em produção
A primeira submissão do formulário terminou em uma página `Internal Server Error` (HTTP 500). Uma única nova tentativa com o mesmo lote aprovado não produziu uma confirmação legível no navegador; após ela, a sessão deixou de estar autenticada. Não foi feita nova tentativa depois disso.

Após renovar o login, consultas somente de leitura confirmaram que a base continuava inalterada: total geral **592 vendas** e R$ 260.893,80; intervalo 08/10/2025–31/10/2025 com **20 vendas** e R$ 9.205,15; intervalo 01/11/2025–07/10/2026 com **zero vendas**. Portanto, nenhuma das 195 vendas do lote foi gravada.

A tela de login aberta posteriormente após demora exibiu `400 Bad Request — The CSRF token has expired`. Foi aberta uma página de login nova e o usuário autenticou-se; a mensagem CSRF referia-se à página de login expirada e não foi possível confirmar que tenha sido a causa do HTTP 500 da importação.

**Estado final:** importação pendente. Não reenviar o arquivo até que a causa do erro de produção seja investigada. Não houve alteração de aplicação ou de dados de produção nesta etapa. A cópia temporária de trabalho foi removida após as verificações; o arquivo original do usuário foi preservado.

## 09/10/2026 — Correção da busca e filtro por calibre em /catalogo
### Diagnóstico
No campo principal da página, o JavaScript copiava o texto para a busca do cabeçalho e chamava o foco desse outro campo. Isso provocava o salto observado no iPad Mini. O cabeçalho não era um formulário de busca e seu tratamento de teclado cuidava apenas de Escape; por isso, Enter podia deixar o usuário apenas no fluxo de sugestões, sem abrir resultados completos. O catálogo também não tinha filtro direto por calibre.
### Alterações
- Removida a transferência de foco e sincronização entre a busca principal e a busca do cabeçalho. O foco permanece no campo que o usuário tocou.
- Busca principal e cabeçalho agora enviam um formulário GET ao catálogo. Enter envia a busca diretamente, inclusive no Safari antigo do iPad Mini, sem depender de `requestSubmit`.
- A busca completa exige todos os termos, mas permite que cada um corresponda a campos diferentes, como nome/categoria e calibre. Inclui produto, código, descrição, marca, categoria e calibre, com variações como `9mm`, `9 mm` e `9-mm`.
- Adicionado seletor com os calibres que possuem produtos visíveis. Ele pode ser combinado com o termo da busca, preserva a consulta ao filtrar e mostra resultados completos paginados.
- As sugestões rápidas do campo de cabeçalho continuam disponíveis; Enter nesse campo agora abre os resultados completos.
### Validação e limites
Foram adicionados cinco testes de regressão para envio por formulário sem troca de foco, busca de termos em campos distintos, filtro isolado por calibre, combinação de busca e calibre e API de sugestões. A suíte completa passou: **88 testes aprovados**. Também passaram a compilação Python e `git diff --check`. O teste emitiu um aviso do Flask-Limiter sobre armazenamento em memória no ambiente de teste; não houve falha.
Nenhuma alteração de esquema ou de dados de produção foi feita. A publicação e a verificação do catálogo público ficam para a etapa seguinte.

### Publicação e verificação — 09/10/2026
O commit `b7e2110` foi enviado à branch `main`. Após a publicação, uma requisição GET sem cache para `/catalogo/` respondeu **HTTP 200**. A página de resultados apresentou o formulário principal, o seletor de calibre, o estado de nenhum resultado para um termo de teste e não continha mais a transferência de foco para `headInput`. A primeira checagem por método HEAD retornou 502 transitório; a verificação final pelo GET, que é o método usado pela tela, passou. Nenhum dado de produção foi alterado.


## 09/10/2026 — Geração de ficha compacta de documentos para o TD
### Implementação
- Adicionada à aba Documentos do cadastro uma ficha de seleção de CNH, CR e CRAF associado à arma escolhida, disponível apenas para usuário administrativo autenticado.
- A ação oferece pré-visualização em nova aba e download de uma composição A4 de uma página, com confirmação manual de titularidade, validade e vínculo do CRAF antes de gerar.
- Os arquivos PDF/JPG/PNG são lidos do armazenamento privado do cliente e compostos localmente, sem OCR, sem chamada a provedores externos, sem gravar uma cópia no storage e sem modificar/substituir os originais. O arquivo gerado não é enviado automaticamente ao Tiro Digital.
- A rota exige login e CSRF, confere que cada documento pertence ao cliente e que o CRAF está vinculado à arma selecionada, limita cada arquivo a 15 MB e cada PDF-fonte a duas páginas, rejeitando arquivos que seriam truncados. A resposta não pode ser armazenada em cache e não contém nome/CPF no nome do arquivo.
- Removidos dos logs do upload OCR os payloads extraídos e o caminho/nome do objeto. Os fluxos OCR preexistentes continuam usando os provedores já configurados; a nova ficha não os invoca.
### Validação
- Criados cinco testes sintéticos para saída A4 de uma página, limite de páginas, download/preview, associação ao cliente e exigência de login. Nenhum arquivo pessoal do anexo foi usado nos testes.
- Suíte completa: **93 testes aprovados**. Também passaram compilação Python e `git diff --check`. Permaneceu apenas o aviso já conhecido do Flask-Limiter sobre armazenamento de limites em memória no ambiente de teste.
- Não houve alteração de esquema, gravação no banco, persistência do PDF derivado ou mudança dos documentos originais.

### Publicação e verificação — 09/10/2026
O commit `5003cab` foi enviado à branch `main`. Após o deploy automático, uma requisição GET à rota POST-only com ID inexistente respondeu **HTTP 405**, confirmando que a rota foi registrada; não foi acessado cadastro nem arquivo de cliente. O repositório permaneceu sincronizado com `origin/main` após a publicação.


## 09/10/2026 — Correções da ficha de documentos e do fluxo OCR
### Diagnóstico
A ficha de uma página reduzia imagens de documentos digitalizados em página inteira a uma fração pequena da folha, mesmo com orientação horizontal. Na tela de documentos, o envio assíncrono por `fetch` não encaminhava o token CSRF exigido pela aplicação. Além disso, respostas sem texto OCR podiam ser tratadas como sucesso pelo navegador; em uma falha do pipeline, o arquivo já enviado ao armazenamento privado não era devolvido ao formulário manual, e a rota podia expor detalhes técnicos/stack trace na resposta.

### Alterações
A geração oferece agora dois formatos: o padrão **Legível** cria um único PDF combinado, com cada página-fonte em sua própria página A4 e orientação ajustada; a opção **Compacta** preserva a composição em uma página A4 horizontal, com aviso de redução. Os documentos originais continuam inalterados, a seleção permanece vinculada ao cliente e ao CRAF da arma, e o PDF continua sendo gerado sob demanda, sem persistência adicional.

O envio OCR passa o token CSRF no corpo e no cabeçalho `X-CSRFToken`. Quando o OCR falha, não retorna texto ou não produz dados confiáveis, o sistema preserva o arquivo já anexado no storage privado, abre o modal para preenchimento manual e orienta a conferência contra o original. Stack traces e conteúdo da resposta do provedor não são enviados ao navegador; logs do JavaScript deixam de expor payloads e caminhos. O pipeline local passa a aplicar `TESSERACT_CMD` da configuração Flask ou do ambiente.

### Validação e requisito de infraestrutura
Foram usados somente documentos sintéticos. Os testes cobrem os dois formatos e a escolha pela rota, upload OCR com sucesso e sem leitura, preservação do caminho armazenado, envio de CSRF, configuração do Tesseract e exigência de autenticação já existente. Resultado: **99 testes aprovados**; compilação Python, `node --check` e `git diff --check` também passaram. Permaneceu apenas o aviso já conhecido do Flask-Limiter sobre storage de limites em memória nos testes. Nenhum documento real foi processado e nenhum dado de produção foi alterado.

O `render-build.sh` atual instala dependências Python e executa migrações, mas não instala Tesseract, dados de idioma português ou Poppler. O ambiente local desta validação também não tinha Tesseract nem chave `OCR_SPACE_API_KEY`; isso não confirma a configuração do serviço de produção. A documentação do runtime nativo do Render não lista esses binários e recomenda Docker para ferramentas de sistema ausentes ([runtimes nativos](https://render.com/docs/native-runtimes), [Docker](https://render.com/docs/docker)). Não foi alterado o runtime de produção nem adicionado `apt-get` especulativo ao build. Portanto, o novo fluxo agora encaminha corretamente a leitura disponível e oferece cadastro manual seguro, mas o OCR local em produção depende de provisionar Tesseract/Poppler (incluindo o idioma `por`) ou de a contingência externa existente estar configurada. Essa dependência deve ser confirmada antes de declarar o OCR automático integralmente operacional.


### Publicação e verificação — 09/10/2026
O commit `7bff562` foi enviado à branch `main`. A leitura pública do ativo `/static/js/documentos.js?deploy=7bff562` retornou o JavaScript novo, incluindo o cabeçalho CSRF e o tratamento de `ocr_warning`. As requisições HTTP diretas originadas do sandbox ao ativo e à rota protegida receberam **403 Cloudflare error code 1010**; essa proteção impede usar tais requisições para afirmar o estado da interface autenticada. Nenhum cadastro foi aberto e nenhum documento real foi enviado para teste. O resultado do deploy da tela protegida e uma execução real de OCR permanecem sem confirmação direta.


## 09/10/2026 — Preparação da migração do Render para Docker com OCR
### Serviço e configuração confirmados
Foi identificado o serviço Web `precificador-m4`, conectado ao repositório `mauriciobtsso/precificador-m4`, branch `main`, região Oregon, plano Free, uma instância e deploy automático a cada commit. Antes da alteração, o runtime era Python nativo. O Build Command informado pelo Render é `pip install --cache-dir $PYTHON_CACHE_DIR -r requirements.txt` e o Start Command é `gunicorn run:app`. O arquivo `render-build.sh` não é o Build Command ativo deste serviço; por isso a migração não adiciona execução de migrações do banco nem altera o comando WSGI.
### Arquivos preparados
Foi criado `Dockerfile` baseado em `python:3.12-slim-bookworm`, instalando `tesseract-ocr`, dados `eng` e `por`, `poppler-utils` e certificados. A imagem define `TESSERACT_CMD=/usr/bin/tesseract` e `POPPLER_PATH=/usr/bin`, valida durante o build os idiomas/binários e executa o Gunicorn como usuário não privilegiado, mantendo `gunicorn run:app`. O `.dockerignore` impede que `.env`, bancos, dumps, backups, logs, uploads locais, PDFs e planilhas pessoais do checkout sejam enviados no contexto da imagem; a regra de uploads foi limitada à pasta local da raiz para preservar o código Python em `app/uploads`.
### Validação e estado
No Sandbox, foram instalados os binários equivalentes e confirmados Tesseract 5.3.4, idiomas `eng`/`por`, `pdfinfo` e `pdftoppm`. Um PDF sintético em português foi convertido via Poppler e reconhecido via Tesseract (`DOCUMENTO`, `TITULAR`, `CALIBRE`, `9 MM`), sem usar documentos reais nem chamar provedores externos. As verificações estáticas do Dockerfile/contexto e `git diff --check` passaram. O Sandbox não dispõe de Docker daemon; portanto a compilação efetiva da imagem será validada pelo build do Render. Nesta etapa, o runtime de produção ainda não foi alterado; a troca ocorrerá após publicar estes arquivos e confirmar o deploy Docker.


## 09/10/2026 — Migração Docker do Render concluída

### Resultado
- O serviço `precificador-m4` agora usa Docker com `./Dockerfile` e contexto `.`. A branch `main`, a região Oregon, o plano Free, uma instância e o deploy automático por commit foram mantidos.
- O commit `4b7aec0` concluiu o build e o deploy. O deploy `dep-db4kugnlot8c73begulg` terminou como **live** em `2026-10-09T20:33:27Z`.
- O build concluiu sem falhas. As verificações da imagem confirmaram Tesseract em `/usr/bin/tesseract`, os idiomas `eng` e `por`, `pdfinfo` e `pdftoppm`.
- Uma requisição GET ao endereço público `https://precificador-m4.onrender.com/` retornou **HTTP 200** e terminou na tela de login. Nenhuma conta foi acessada e nenhum dado de produção foi alterado.
- Nenhum documento real foi enviado. Não foi feito upload de teste OCR em produção. O teste com PDF sintético descrito acima foi executado no Sandbox. Portanto, o build e a presença dos binários OCR estão confirmados, mas o fluxo completo de upload OCR em produção ainda não foi testado.


## 09/10/2026 — Correção do modelo Groq usado no OCR

### Causa
O upload retornou `model_not_found` para `llama-3.1-8b-instant`. A documentação da Groq informa que esse modelo foi encerrado em 16/08/2026 e recomenda `openai/gpt-oss-20b` como substituto. Fontes: [descontinuações](https://console.groq.com/docs/deprecations) e [modelos suportados](https://console.groq.com/docs/models).

### Correção
O OCR agora usa `openai/gpt-oss-20b` como padrão. Se `GROQ_MODEL` ainda contiver o ID antigo, o código seleciona o substituto. O campo de motor da resposta e a documentação interna também foram atualizados. No Render, foi alterada somente a variável `GROQ_MODEL`; as outras variáveis foram preservadas. Nenhuma chave foi consultada ou alterada.

A tabela oficial do plano Free lista `openai/gpt-oss-20b` com limites de referência de 30 requisições por minuto, 1.000 por dia, 8.000 tokens por minuto e 200.000 tokens por dia. Os limites exatos dependem da organização. Não foi ativado o plano Developer, cobrança ou método de pagamento. Fonte: [limites da Groq](https://console.groq.com/docs/rate-limits).

### Validação e publicação
A suíte completa passou: **101 testes aprovados**. Os testes novos simulam a resposta da Groq. Não fizeram chamada externa. `py_compile` e `git diff --check` também passaram. Permaneceu o aviso de teste já conhecido sobre o armazenamento em memória do Flask-Limiter.

A atualização de `GROQ_MODEL` concluiu no deploy `dep-db4l5m0m7kps73c8igeg`. O commit `0c88659` foi enviado a `main` e concluiu o deploy `dep-db4l6a0ae00c73eig5l0` como **live** em `2026-10-09T20:49:24Z`. Depois do deploy, o endereço público respondeu **HTTP 200** e redirecionou para a tela de login.

Nenhum documento de cliente foi usado nos testes e nenhum upload de teste foi feito em produção. A tentativa que falhou não é repetida automaticamente. Para preencher os campos, o OCR precisa ser executado de novo após esta correção; confira os dados no documento original.


## 09/10/2026 — Correção do timeout 502 no upload OCR

### Diagnóstico
Os logs do Render mostram o arquivo chegando ao storage privado antes da etapa OCR. Em seguida, o worker do Gunicorn excedeu o timeout durante `pytesseract.image_to_string`, foi encerrado e reiniciado. O evento se repetiu nos registros entre 20:53Z e 20:58Z. Isso explica o 502 e a falta da janela de dados: o navegador recebeu a confirmação de envio ao storage, mas não recebeu a resposta final da rota. O Gunicorn usa timeout padrão de 30 segundos. A mensagem posterior “Perhaps out of memory?” não confirma falta de memória; o registro explícito foi `WORKER TIMEOUT`, sem evento Render de falha do serviço nesse intervalo. Fontes: [timeout do Gunicorn](https://docs.gunicorn.org/en/stable/settings.html#timeout), [background workers do Render](https://render.com/docs/background-workers) e [tarefas longas no Render](https://render.com/articles/how-to-trigger-a-long-running-task-from-a-web-service-on-render).

### Correções
- O pipeline OCR processa PDFs a 200 DPI e no máximo três páginas. A extração de texto embutido também respeita esse limite. PDFs maiores recebem um aviso visível de leitura parcial para que o usuário confira as páginas restantes.
- O OCR local reduz imagens acima de 3.200 px no lado maior. O Tesseract recebe limites de 5 segundos para orientação e 15 segundos para OCR. A rasterização Poppler tem limite de 15 segundos. Se a leitura exceder os limites, o fluxo segue para contingência e pode abrir o preenchimento manual, em vez de deixar o worker sem resposta.
- O fallback OCR externo tem limite de 20 segundos; a chamada Groq, 30 segundos. O Gunicorn no Docker aceita até 120 segundos para concluir a requisição com essa carga limitada.
- A arquitetura atual continua síncrona. O Render recomenda um worker separado para tarefas longas; essa alternativa não foi implantada nesta correção. O aviso de páginas parciais e a revisão manual continuam importantes.

### Validação e publicação
A suíte completa passou: **106 testes aprovados**. Os novos testes cobrem os limites de página, os timeouts, a continuação manual e o aviso de documento parcial. Também passaram `py_compile` e `git diff --check`. Os testes não chamam Groq nem OCR externo e não usam documentos de clientes. Permaneceu o aviso conhecido do Flask-Limiter sobre armazenamento em memória no ambiente de teste.

O commit `5f5ee61` foi enviado à branch `main`. O deploy Docker `dep-db4lfnmk1f9s7386gl5g` concluiu como **live** em `2026-10-09T21:09:32Z`. Os logs confirmaram o Gunicorn ouvindo na porta 10000 e iniciando o worker. Depois do deploy, o endereço público respondeu **HTTP 200** e redirecionou para a tela de login.

Nenhum documento real foi reprocessado e nenhum objeto foi removido do R2. O log confirma que ao menos uma tentativa relatada foi armazenada antes do timeout; como a conexão terminou sem resposta, o formulário pode não ter recebido o caminho desse objeto. Uma nova tentativa poderá gravar outra cópia privada.


## 10/10/2026 — Correção da resposta JSON da Groq no OCR

### Diagnóstico
A observação `Falha ao decodificar JSON:` sem texto resulta do parser antigo: se a resposta não continha `{` e `}`, o recorte produzia uma string vazia. O código então mostrava o erro técnico na observação do cliente. Os logs filtrados do horário do relato não continham a resposta bruta da Groq, então não foi possível determinar se o provedor retornou conteúdo vazio ou texto fora do formato esperado. A falha no parser, porém, explica a mensagem exibida.

### Correção
- A chamada da Groq agora solicita `response_format` com `json_schema` e `strict: true`. O schema exige os campos usados pelo cadastro e impede propriedades adicionais. A documentação oficial lista `openai/gpt-oss-20b` entre os modelos compatíveis com o modo estrito: [Structured Outputs](https://console.groq.com/docs/structured-outputs) e [página do modelo](https://console.groq.com/docs/model/openai/gpt-oss-20b).
- O parser aceita JSON válido mesmo quando cercado por bloco Markdown ou texto auxiliar. Respostas vazias, malformadas ou com raiz que não seja objeto seguem para o fallback manual.
- A observação não inclui mais a resposta bruta nem a exceção do provedor. O log registra somente a classe do erro, sem copiar dados extraídos do documento. A contingência interna continua reconhecendo o prefixo de falha Groq para tentar a extração local por expressões existentes.

### Validação e publicação
A suíte completa passou: **108 testes aprovados**. Os testes simulam respostas válidas, cercadas em Markdown e malformadas; verificam o schema estrito e confirmam que conteúdo sintético não aparece na observação nem nos logs. Também passaram `py_compile` e `git diff --check`. Nenhum teste chamou a API Groq.

O commit `9426098` foi enviado à branch `main`. O deploy Docker `dep-db50keivcj2c73e6ncu0` concluiu como **live** em `2026-10-10T09:50:29Z`. Os logs confirmaram que o Gunicorn iniciou o worker. A página pública respondeu **HTTP 200** e redirecionou para o login.

O PDF anexado não foi lido nem enviado à Groq. Nenhum documento ou dado de cliente foi processado no teste de produção; a resposta estruturada real da Groq deverá ser confirmada no próximo envio pelo formulário.


## 14/10/2026 — Auditoria e correções técnicas SEO da /loja

### Diagnóstico
- A home pública respondia HTTP 200, mas não tinha um H1 semântico visível acima da dobra.
- `robots.txt` listava o sitemap XML correto e também `llms.txt` como sitemap. A rota inexistente respondia HTTP 404, mas não mostrava uma página personalizada.
- A busca pública não oferecia paginação HTML rastreável. Canonicals e dados estruturados podiam usar URLs do host interno ou com o prefixo `/loja`.
- O template tinha JSON-LD de produto com uma avaliação 5/5 e alegações de estoque, frete, devolução e entrega que não eram confirmadas por dados do produto. O detalhe também não tinha CTA fixo para telas móveis.
- Não foram encontradas páginas públicas de cases, FAQ ou prazo de resposta. A página de pedido concluído não enviava um evento `purchase` pelo código da aplicação.
- O formulário de contato envia POST para `#`, não contém nomes de campos e a rota aceita apenas GET. A página também apresenta canais diretos. A implementação do formulário foi deixada para decisão do responsável.

### Correções
- Criada página 404 personalizada com status 404, `noindex`, link para a loja e busca funcional. A resposta 404 continua em JSON quando o cliente pede JSON.
- Adicionados H1 e CTA do catálogo à home. A busca agora tem links de paginação.
- Unificado o uso do domínio canônico `https://loja.m4tatica.com.br` em canonicals, metadados sociais e dados estruturados. Breadcrumbs agora só são emitidos para hierarquias reais.
- Atualizado o sitemap para listar produtos visíveis, categorias que contêm produtos visíveis e páginas institucionais públicas. Categorias vazias e páginas ocultas ficam fora. O `lastmod` reflete alterações da categoria, do produto ou da página.
- Removida a declaração de `llms.txt` como sitemap. `robots.txt` mantém uma única declaração para o sitemap XML.
- Títulos, descrições e metadados sociais passaram a usar conteúdo de produto, categoria ou página institucional.
- Removidas do JSON-LD de produto avaliação fictícia, disponibilidade permanente, frete e política de devolução não validados, prazos fixos de entrega e data de validade fixa do preço.
- Adicionada barra fixa de compra com preço e botão de carrinho em larguras até 992 px, incluindo viewport de tablet de 768 px.
- A página de confirmação recebe meta `noindex` e cabeçalho `X-Robots-Tag`. A regra `Disallow: /carrinho/` permanece para evitar o rastreio do checkout. Ela impede o Google de ler a meta tag enquanto a página estiver bloqueada; qualquer exceção requer decisão sobre privacidade.

### Validação e publicação
- A suíte completa passou: **119 testes aprovados**. Também passaram `py_compile` e `git diff --check`. Permaneceu o aviso conhecido do Flask-Limiter sobre armazenamento em memória no ambiente de teste.
- O commit `9c9b6b1` foi enviado a `main`. O deploy Docker `dep-db7l3m142hec739at9p0` terminou como **live** em `2026-10-14T09:57:25Z`.
- A verificação pública após o deploy confirmou home, `robots.txt`, sitemap XML e página 404. Uma categoria e um produto responderam HTTP 200, cada um com uma canonical para o domínio oficial. O JSON-LD do produto foi válido, sem a avaliação não comprovada, e a barra móvel estava presente.
- Não acessei pedidos, contas de clientes nem as configurações internas do GTM. Não enviei formulários e não inventei cases, FAQs, prazos ou avaliações.
- O relatório detalhado está em `docs/auditoria-seo-loja-2026-10.md`. As fontes oficiais do Google e do GA4 estão citadas no relatório.

### Pendências
- Escolher como o formulário de contato deve funcionar.
- Confirmar política de consentimento e payload permitido antes de enviar o evento `purchase` ao GA4/GTM.
- Fornecer respostas comerciais aprovadas para cinco FAQs, um prazo de resposta cumprível e resultados reais com autorização de publicação.


## 14/10/2026 — FAQ, contato por WhatsApp e medição de compra

### Implementações
- Criada a página pública `/perguntas-frequentes`, com as respostas enviadas pelo usuário, metadados próprios, canonical, `BreadcrumbList` e HTML renderizado no servidor.
- Adicionados links para a FAQ na home e no rodapé. A página também entrou no sitemap.
- O conteúdo legal foi comparado com fontes oficiais da Polícia Federal e com a Portaria Conjunta C Ex/DG-PF nº 4/2025. A lista de calibres do anexo não foi publicada como regra vigente. A norma oficial de 2025 alterou a classificação.
- Publicado o preço indicado pelo usuário: R$ 1.600,00 à vista ou 10 parcelas de R$ 184,33.
- Corrigida a página de contato. O formulário monta a mensagem no navegador e abre o WhatsApp. O visitante revê e envia a mensagem. Nenhum dado do formulário é enviado ao servidor da loja.
- Adicionado fallback de validação para Safari antigo. Isso inclui o Safari usado no iPad mini 1.
- Adicionado o evento `purchase` ao `dataLayer`. O evento só é emitido para pedidos pagos. Inclui identificador da transação, valor, moeda e um item genérico. Não envia dados pessoais nem produtos reais. Há uma proteção contra repetição na mesma sessão.
- O script público do GTM respondeu HTTP 200 e contém referência a uma configuração GA4. Não foi possível confirmar se existe uma tag que encaminha `purchase` ao GA4. O painel do GTM não foi acessado e nenhuma tag foi alterada. A coleta também depende do consentimento aplicável.
- Mantida a regra `Disallow: /carrinho/`. Ela impede o Google de ler o `noindex` da página de confirmação. Não alterei essa regra porque ela permite acesso do robô às rotas do checkout.

### Validação e publicação
- A suíte completa passou: **123 testes**. Também passaram `py_compile` e `git diff --check`. Permaneceu o aviso conhecido do Flask-Limiter sobre armazenamento em memória no ambiente de teste.
- O commit `2428f4f` foi enviado à branch `main`. O deploy Docker `dep-db7po5ijnfac73dke9q0` terminou como **live** em `2026-10-14T15:14:27Z`.
- A correção de compatibilidade Safari foi publicada no commit `ff749d8`. O deploy Docker `dep-db7pqiss728c73dg1pk0` terminou como **live** em `2026-10-14T15:20:03Z`.
- A verificação final no domínio oficial confirmou HTTP 200 na home, FAQ, contato, `sitemap.xml` e `robots.txt`. A home linka para a FAQ. A FAQ está no sitemap e exibe `BreadcrumbList`. O contato contém o formulário WhatsApp e o fallback Safari.
- Não criei pedidos nem pagamentos. Não enviei mensagens pelo WhatsApp. Os testes de conversão usam dados sintéticos. Não usei documentos nem dados reais de clientes.
- O relatório atualizado está em `docs/auditoria-seo-loja-2026-10.md`.

### Pendências atuais
- Confirmar no Preview do GTM e no relatório em tempo real do GA4 se a tag recebe `purchase` e se respeita o consentimento configurado.
- Decidir se o Google pode rastrear `/carrinho/` para ler o `noindex` da confirmação.
- Confirmar se a equipe pode responder em até 24 horas. Definir dias, horários e exceções antes de publicar esse prazo.
- Fornecer cases reais, com período, métricas verificáveis e autorização de publicação.
- Acompanhar o resultado no Google Search Console. Nenhuma alteração garante posição específica.


## 14/10/2026 — Contraste do cabeçalho da página de FAQ

- A causa era uma regra CSS global `header { ... }` no template base. Ela aplicava fundo preto e estilo de navegação também ao `<header>` interno da FAQ. O texto herdava cores secundárias e ficava difícil de ler.
- O estilo foi restrito à classe `.store-header`, usada somente no cabeçalho principal da loja. O ajuste mobile também foi restrito a essa classe. O título e o texto da FAQ voltam ao fundo claro e às cores normais do conteúdo.
- Adicionado teste de regressão para impedir que o seletor global volte a afetar cabeçalhos internos.
- A suíte completa passou: **124 testes**. Também passaram a compilação do teste e `git diff --check`.
- O commit `0b5f551` foi publicado na branch `main`. O deploy automático `dep-db7qtu2jnfac73dmd7d0` terminou como **live** em `2026-10-14T16:34:47Z`.
- Após a propagação, quatro verificações consecutivas de `https://loja.m4tatica.com.br/perguntas-frequentes` retornaram HTTP 200, com `.store-header` e sem a regra global antiga. O HTML também foi confirmado no host direto do Render.

## 14/10/2026 — Painel administrativo para FAQs editáveis
### Implementações
- Criado o modelo `PerguntaFrequente` e a migração Alembic `20261014_editable_faq`, com criação da tabela e seed das nove perguntas e respostas já exibidas na página pública. Os links de apoio foram separados em campos próprios.
- A rota `/loja/perguntas-frequentes` agora consulta apenas os registros publicados, ordena pelo campo definido no painel e continua renderizando o conteúdo no servidor. Canonical, título, descrição, Open Graph, breadcrumb, fontes oficiais e layout claro permanecem preservados.
- Implementado CRUD protegido por login em `/admin-loja/perguntas-frequentes`: listar, criar, editar, ordenar, publicar/ocultar e excluir com confirmação e POST. O formulário aceita resposta em texto simples, quebras de linha e um link opcional. URLs são validadas e respostas são escapadas pelo Jinja; HTML ou esquemas executáveis não são aceitos como conteúdo/link.
- Adicionado o acesso ao gerenciamento no menu lateral e no dashboard administrativo. A página pública mantém os CTAs de WhatsApp e a área de fontes oficiais.
- O `Dockerfile` executa `flask --app run:app db upgrade` antes de iniciar o Gunicorn, para atualizar o esquema no boot do serviço. A aplicação continua com uma instância Render e sem comando de inicialização personalizado.
- Nenhum código do evento `purchase` foi alterado. Os fluxos de WhatsApp e o ajuste de contraste da FAQ foram mantidos.
### Validação
- A suíte completa passou: **130 testes aprovados**. Os novos testes verificam autenticação, listagem/dashboard, criação, edição, publicação/ocultação, exclusão, rejeição de URL executável, escape de HTML e seed/downgrade da migração em SQLite isolado.
- A revisão Alembic reconheceu `20261014_editable_faq` como único head. Também passaram `compileall` e `git diff --check`. Permaneceu o aviso conhecido do Flask-Limiter sobre armazenamento em memória nos testes.
- O commit `03d2973` foi enviado à branch `main`; o deploy Docker `dep-db7rgcegekts73ear6p0` foi acionado automaticamente. O status final do deploy e as verificações públicas serão registrados após a conclusão.
### Resultado final do deploy e verificação pública
- O deploy `dep-db7rgcegekts73ear6p0`, associado ao commit `03d2973ed78628323b21a79e7bd9214f0c57001c`, terminou como **live** em `2026-10-14T17:14:48Z`.
- Os logs confirmaram que o container executou `flask --app run:app db upgrade`, aplicou a revisão `20261007_pf_pj_localidade -> 20261014_editable_faq` no PostgreSQL e iniciou o Gunicorn na porta 10000.
- `https://loja.m4tatica.com.br/perguntas-frequentes` respondeu HTTP 200. O HTML inicial contém as nove perguntas sem depender de JavaScript, canonical do domínio oficial, `BreadcrumbList`, CTA do WhatsApp e seção de fontes oficiais.
- O painel está disponível em `https://app.m4tatica.com.br/admin-loja/perguntas-frequentes`. Sem sessão, a rota redireciona para o login; a gestão segue protegida por autenticação. O domínio `loja.m4tatica.com.br` é o endereço público da vitrine.


## 16/10/2026 — Extensão de preenchimento assistido de certidões

### Solicitações recebidas

- Continuar a implementação do adaptador TJPI.
- Testar o formulário real do TJPI com um CEP válido.
- Capturar o comportamento do portal após a saída do campo CEP.
- Atualizar o `.gitignore` para ignorar arquivos compilados, ambientes locais, PDFs, bancos, backups e logs.
- Testar a extensão M4 Certidões nos portais oficiais.
- Corrigir o preenchimento do TJPI, STM, Polícia Civil do Piauí e TSE.
- Registrar neste arquivo as solicitações, ações, erros e soluções.
- Definir uma regra global de linguagem baseada na ASD-STE100.

### Adaptador TJPI

O adaptador foi revisado em `app/certidoes/robots/tjpi.py`.

Alterações realizadas:

- Captura do PDF após a submissão manual do formulário.
- Monitoramento de download, popup, navegação para PDF, elemento `embed`, `object`, `iframe` e respostas `application/pdf`.
- Validação do conteúdo para aceitar somente bytes que começam com `%PDF`.
- Fallback para baixar uma URL de resultado usando o mesmo contexto autenticado.
- Seletores por `formcontrolname`, com fallback por rótulo visível.
- Normalização do CPF e do CEP. A pontuação é removida antes da digitação.
- Saída do campo CEP com `Tab` para disparar a busca do portal.
- Espera condicional de até 15 segundos pelos campos de endereço e bairro.
- Remoção da espera fixa de 2,5 segundos.
- Mensagem de erro quando o TJPI não carrega o endereço após o CEP.
- CAPTCHA e clique em **Emitir** continuam manuais.

### Simulação real do TJPI

Foi feita uma simulação no formulário oficial:

`https://europa.tjpi.jus.br/certidao/unificada`

O formulário aceitou os seguintes dados de teste:

- Nome: `MAURICIO BATISTA DE SOUSA`.
- CPF: `026.502.333-54`.
- RG: `02650233354`.
- Órgão expedidor: `SSP/PI`.
- Pai: `MESSIAS BATISTA DE SOUSA`.
- Mãe: `MARIA VALDEGLACIA DE SOUSA`.
- CEP: `64067-210`.
- Endereço carregado: `Avenida Gurupá`.
- Bairro carregado: `Tabajaras`.
- UF carregada: `PI`.
- Município carregado: `Teresina`.

A simulação não resolveu CAPTCHA e não clicou em **Emitir**.

O teste confirmou que o portal carrega o endereço depois que o usuário digita um CEP válido e passa para o campo seguinte.

### Git e publicação do adaptador TJPI

- Os arquivos compilados `.pyc` foram removidos do índice sem apagar as cópias locais.
- O `.gitignore` foi ampliado para ignorar `__pycache__`, ambientes virtuais, artefatos de build, PDFs, bancos, dumps, backups, logs e arquivos auxiliares locais.
- Foi criado o commit `348bc6d`, com a mensagem `fix: aguardar preenchimento do CEP no TJPI`.
- As primeiras tentativas de `git push` falharam com `getaddrinfo() thread failed to start`.
- O usuário executou o push manualmente depois que a conexão foi restabelecida.
- O push terminou com sucesso: `def30db..348bc6d main -> main`.
- O commit TJPI está publicado em `origin/main`.

### Extensão M4 Certidões — diagnóstico inicial

A extensão usava seletores genéricos, como `#cpf` e `[name="cpf"]`. O TJPI usa campos Angular Material com `formcontrolname`. Por isso o popup mostrava que o preenchimento havia sido solicitado, mas nenhum campo mudava.

A extensão também podia permanecer carregada em uma versão antiga. A mensagem antiga era:

> Preenchimento solicitado. Revise os campos da página.

Essa mensagem confirmou que o Chrome ainda executava um `popup.js` antigo.

### Extensão M4 Certidões — alterações executadas

Arquivos principais:

- `browser_extension/m4-certidoes/manifest.json`.
- `browser_extension/m4-certidoes/popup.js`.
- `browser_extension/m4-certidoes/portal-fill.js`.

Alterações:

- Seletores TJPI por `formcontrolname`.
- Fallback por rótulo visível.
- Mapeamento de `rg_emissor` para órgão expedidor.
- Mapeamento de `logradouro` para endereço.
- Mapeamento de `nome_pai` e `nome_mae` para os campos de filiação.
- Retorno da quantidade de campos preenchidos.
- Mensagem de erro quando nenhum campo compatível é encontrado.
- Injeção do `portal-fill.js` quando a página já estava aberta antes da extensão.
- Versão `1.0.1` para identificar a primeira correção.
- Suporte a `all_frames` para formulários em iframe.
- Versão `1.0.2` para o suporte ao STM.
- Remoção da dependência de `chrome.webNavigation.getAllFrames()` após novo erro no popup.
- Versão `1.0.3` sem a permissão `webNavigation`.
- Uso de `chrome.scripting.executeScript` com `allFrames: true`.

### Erros encontrados na extensão

#### Formulário STM em iframe

O formulário do STM está dentro de um iframe chamado **Emitir Certidão Negativa**. O content script era executado somente no documento principal. Por isso não encontrava os campos.

Solução aplicada:

- Adicionado `all_frames: true` ao script dos portais.
- Criado preenchimento específico para o formulário legado do STM.
- O preenchimento considera nome, quatro partes do CPF, três partes da data e nome da mãe.
- O iframe do reCAPTCHA não é automatizado.

#### TJPI sem seleção dos `mat-select`

O primeiro código preenchia apenas inputs. O TJPI usa `mat-select` para tipo de pessoa, grau de jurisdição e tipo de certidão.

Solução aplicada:

- Seleção automática de `PESSOA FÍSICA`.
- Seleção automática de `AMBAS`.
- Seleção automática de `Negativa Criminal e Auditoria Militar`.
- Busca da opção no overlay `mat-option`.

#### Erro relacionado a `webNavigation`

A tentativa de usar `chrome.webNavigation.getAllFrames()` gerou erro em algumas cargas da extensão. A dependência foi removida.

Solução aplicada:

- Removida a permissão `webNavigation`.
- Removido o uso de `getAllFrames()`.
- Mantida a injeção com `allFrames: true`.
- Mantido fallback para a página principal.

#### Logs HTTP 400 no servidor local

Foram observadas linhas com bytes TLS, como `\x16\x03\x01`, no log do Flask em `127.0.0.1:5000`.

Essas linhas não eram erros do TJPI nem da extensão. Elas indicavam uma tentativa de abrir HTTPS contra um servidor Flask configurado para HTTP.

- URL correta para o servidor local: `http://localhost:5000`.
- URL incorreta para esse servidor: `https://localhost:5000`.
- As respostas `GET /clientes/2 HTTP/1.1 200` confirmaram que o acesso HTTP normal funcionava.

#### Erros do navegador durante o teste do CEP

Foram observados `STALE_REF`, `ACTION_IN_DOUBT`, `STALE_PAGE` e `REF_NOT_INTERACTABLE`.

Esses erros ocorreram quando o portal atualizou o DOM depois de uma ação, em especial após o CEP. A ação não foi repetida às cegas. O estado da página foi inspecionado antes de continuar.

### Polícia Civil do Piauí e TSE

A extensão usava somente seletores genéricos. O print mostrou que os dois portais usam estruturas próprias.

#### Polícia Civil do Piauí

Página analisada:

`https://portal.pi.gov.br/pc/formulario-solicitacao-certidao/`

O formulário possui:

- Tipo de certidão.
- Nome completo.
- E-mail.
- Filiação 01.
- Filiação 02.
- Nacionalidade.
- Naturalidade.
- Documento de identificação.
- Órgão emissor.
- Data de nascimento.
- CPF.
- CAPTCHA.
- Envio de documento.

Foi criado preenchimento por rótulo para os campos observados. O tipo de certidão procura uma opção que contenha `negativa`. A nacionalidade usa `Brasileiro` quando o campo existe. O CAPTCHA, o upload e o botão **Enviar** continuam manuais.

#### TSE — crimes eleitorais

O print mostrou os campos:

- Nome do eleitor.
- Número do título eleitoral ou CPF.
- Data de nascimento.
- Opção de filiação.
- Nome da mãe.
- Nome do pai.

O problema anterior era que os seletores genéricos encontravam apenas os campos de filiação. Foi criado um fallback específico para preencher os cinco campos visíveis na ordem do formulário. A data é convertida para `DD/MM/AAAA`.

### Versão atual da extensão

A versão atual registrada no manifesto é **1.0.4**.

A versão `1.0.4` inclui:

- Correção de aliases de pai e mãe.
- Preenchimento por rótulo no PC-PI.
- Seleção do tipo de certidão no PC-PI.
- Preenchimento de nome, CPF, data e filiação no TSE.
- Formatação da data do TSE.
- Filtro para não usar o campo global de busca do TSE.

### Validações da extensão

- `node --check browser_extension/m4-certidoes/portal-fill.js` — aprovado.
- `node --check browser_extension/m4-certidoes/popup.js` — aprovado.
- Validação do manifesto — aprovada.
- `git diff --check` — aprovado.
- Versão `1.0.4` confirmada.

Os testes de preenchimento dos portais STM, PC-PI e TSE ainda precisam ser repetidos no navegador após o recarregamento da extensão `1.0.4`.

As alterações da extensão `1.0.4` ainda não foram commitadas nem enviadas ao GitHub nesta etapa.

### Regra global de linguagem — ASD-STE100

A partir desta manutenção, todas as respostas dadas neste projeto devem seguir os princípios aplicáveis da especificação **ASD-STE100**:

- Usar frases curtas.
- Usar palavras simples.
- Usar voz ativa.
- Usar termos consistentes.
- Apresentar uma instrução por vez quando houver risco de erro.
- Evitar frases ambíguas.
- Evitar jargão sem explicação.
- Evitar abreviações não definidas.
- Separar fato, ação, erro e próximo passo.
- Informar limites e pendências de forma direta.
- Não declarar que uma tarefa foi concluída sem validação.
- Não afirmar conformidade formal com regras de inglês técnico quando a resposta estiver em português.

Esta regra orienta as respostas do projeto. Ela não altera o código dos portais nem declara certificação formal do texto em português.


## 16/10/2026 — Correção da extensão PCPI e TSE

### Diagnóstico

- A pasta da extensão foi localizada em `browser_extension/m4-certidoes` na branch `main` do repositório `mauriciobtsso/precificador-m4`.
- Na PCPI, `rotuloDoCampo` incluía o texto do elemento pai. Nesse formulário, os campos ocultos do Quform aparecem antes dos campos visíveis e têm o formulário inteiro como elemento pai. O script encontrava esses metadados, alterava campos invisíveis e contava a ação como preenchimento.
- No formulário público atual da PCPI, o tipo correto disponível para antecedentes é **Antecedentes Criminais**. A busca anterior por uma opção chamada “negativa” não selecionava nenhuma opção.
- No TSE, o tratamento específico formatava a data ISO em `DD/MM/AAAA`. Depois, o preenchimento genérico escrevia novamente a data ISO no campo mascarado. Com a máscara `DD/MM/AAAA`, os dígitos `19781030` resultavam em `19/78/1030`.

### Correções executadas

- A extensão agora considera apenas campos visíveis, habilitados e editáveis. O texto do formulário pai deixou de ser usado como rótulo.
- A confirmação de preenchimento depende do valor real do campo após os eventos `input` e `change`. Campos ocultos não contam como sucesso.
- A PCPI seleciona **Antecedentes Criminais** e usa o formato ISO apenas no campo cujo placeholder solicita `YYYY-MM-DD`.
- O TSE converte datas ISO, brasileiras ou compactas para o formato adequado ao campo. O preenchimento genérico não sobrescreve os campos dos portais PCPI, TSE e STM.
- O popup agora informa quantos campos foram efetivamente preenchidos e conferidos. Se não encontrar campos visíveis, informa que o formulário pode não ter carregado.
- A extensão foi identificada como versão **1.0.5**. O README explica como recarregar a extensão e a página do portal.
- Foram adicionados três testes Node para os metadados ocultos da PCPI, a ausência de falsos sucessos e a data mascarada do TSE.

### Validação

- A estrutura e os rótulos atuais do formulário público da PCPI foram inspecionados. Nenhum dado real foi inserido e nenhum formulário foi enviado.
- `node --test tests/browser_extension/portal-fill.test.js` — **3 testes aprovados**.
- `node --check` nos scripts `portal-fill.js` e `popup.js` — aprovado.
- Validação do `manifest.json` na versão `1.0.5` — aprovada.
- `python3 -m pytest -q` — **133 testes aprovados**; permaneceu um aviso preexistente do Flask-Limiter sobre armazenamento de limite em memória na configuração de teste.
- `git diff --check` — aprovado.

### Próximo passo de uso

Como a extensão foi carregada sem compactação, depois de atualizar o repositório é necessário abrir `chrome://extensions`, clicar em **Recarregar** na M4 Certidões e recarregar a página da PCPI ou do TSE. O usuário deve revisar todos os campos antes de resolver o CAPTCHA ou enviar qualquer formulário. A extensão não envia solicitações.


## 16/10/2026 — Textos editáveis e dados do declarante nas declarações

O sistema já possuía edição de modelos em `/admin/documentos`, mas os textos padrão eram simplificados e a geração da declaração de residência não solicitava os dados da pessoa proprietária nem o vínculo com o cliente. A tela `/clientes` agora abre um formulário para coletar nome, CPF, RG, órgão emissor, endereço do imóvel e vínculo. A cidade/UF é sugerida pelo cadastro do cliente e pode ser ajustada; a data é preenchida por extenso. O endereço residencial cadastrado também é usado como sugestão para o imóvel.

Os dois modelos padrão foram aproximados do conteúdo dos PDFs fornecidos. A declaração de residência inclui proprietário/declarante, cliente, vínculo, data/local e assinatura do declarante. A declaração de inexistência de inquéritos/processos inclui o endereço do cliente, texto declaratório, trecho do Art. 299, data/local e assinatura. Os títulos e corpos continuam editáveis em `/admin/documentos`; a seção de declarações em `/clientes` agora contém um atalho para essa tela. A declaração de não responder a inquérito continua gerando o PDF diretamente.

A nova migração `20261016_update_declaracoes` atualiza somente textos que ainda correspondem ao modelo inicial anterior. Ela preserva títulos customizados e não sobrescreve corpos já editados. A aplicação não verifica se alguém é proprietário do imóvel nem envia a declaração a órgãos externos. O declarante deve conferir se o conteúdo é verdadeiro e assinar. O texto foi baseado nos anexos; esta manutenção não constitui revisão jurídica.

### Validação

- Cinco testes novos cobrem os dados variáveis e a assinatura nos PDFs, o uso do texto salvo no painel, o formulário de geração, o retorno do arquivo PDF, o tamanho de uma página e a preservação de personalizações pela migração.
- `python3 -m pytest -q` — **137 testes aprovados**; permaneceu o aviso conhecido do Flask-Limiter sobre armazenamento em memória no ambiente de teste.
- `compileall`, `git diff --check` e a revisão do grafo Alembic passaram. `20261016_update_declaracoes` é o único head.


## 16/10/2026 — CPF formatado e endereços independentes na declaração de residência

Após o retorno de uso, a geração passou a formatar CPFs com 11 dígitos como `000.000.000-00`, tanto no corpo/assinatura do PDF quanto no campo do formulário. A residência da pessoa declarante e a residência do cliente agora são campos separados: o endereço do cliente vem como sugestão editável do cadastro; o endereço do declarante inicia vazio para não presumir que more com o cliente. O texto padrão identifica explicitamente o endereço de cada pessoa e não afirma automaticamente que o declarante é proprietário do imóvel ou titular das contas, evitando essa afirmação indevida quando o vínculo informado for, por exemplo, locatário.

A migração `20261016_sep_end_res` atualiza apenas o conteúdo padrão antigo ainda intacto. Títulos e textos personalizados são preservados. O formulário mantém a máscara visual de CPF e a geração do PDF também formata o documento no servidor, independentemente do navegador.

### Validação

- **139 testes aprovados**, incluindo regressões para CPF sem pontuação, endereços diferentes, ausência de presunção de propriedade e preservação de modelos personalizados.
- `compileall`, `node --check` do script de máscara, `git diff --check` e validação do grafo Alembic passaram; há um único head, `20261016_sep_end_res`.

### Publicação e correção do identificador Alembic

A primeira ativação do commit `69d8a88` foi interrompida porque o identificador da revisão Alembic excedia o limite de 32 caracteres da coluna de versão do PostgreSQL. O identificador foi encurtado para `20261016_sep_end_res` no commit `f612418`. Os logs do deploy confirmam a execução da migração de `20261016_update_declaracoes` para `20261016_sep_end_res`, seguida da inicialização do Gunicorn. O deploy `f612418` ficou **live**; a rota `/admin/documentos` continua redirecionando para o login, e `/clientes` responde com o redirecionamento canônico para `/clientes/`.

## 16/10/2026 — Dados reutilizáveis da declaração de residência e RG editável

- Criada a tabela `clientes_declaracoes_residencia`, com relação um-para-um com o cliente, para guardar a última versão válida dos dados usados na declaração: declarante, CPF, RG e emissor, endereços separados, vínculo e local.
- Ao gerar a declaração, os dados são salvos no cliente. Ao abrir novamente o formulário, os últimos valores são carregados e podem ser revisados/alterados; cada novo PDF continua recebendo a data atual automaticamente. O endereço do declarante permanece independente do endereço do cliente.
- A edição e o cadastro ativo de clientes agora exibem e persistem `rg` e `rg_emissor` nos campos principais de `Cliente`.
- Confirmado que os arquivos/metadados da aba **Documentos** são registros separados (`Documento`) e não atualizam automaticamente `Cliente.rg`. A declaração de residência recebe o RG da pessoa declarante informado no formulário, não o RG do cliente nem um anexo selecionado.
- Validação: **141 testes aprovados**, incluindo persistência/recarregamento da declaração, criação/edição de RG e migração reversível; compilação Python, verificação do diff e grafo Alembic com head único `20261016_decl_res_data`.

### Publicação em produção — declaração reutilizável e RG

O commit `e447b8dfc431ace49073d1cfcf3a193e9ae4d18c` foi implantado no Render e ficou **live** no deploy `dep-db97rb0ae00c739b15rg`. Os logs confirmam a migração `20261016_sep_end_res` → `20261016_decl_res_data` e a inicialização do Gunicorn. A checagem HTTP do formulário vazio `/clientes/novo` confirmou os campos `rg` e `rg_emissor`; nenhum cadastro de cliente foi consultado.


## 21/10/2026 — Análise de reutilização do DeskcommCRM sem VPS paga

Foi analisada a possibilidade de utilizar o projeto open source `melgarafael/DeskcommCRM` junto ao sistema `mauriciobtsso/precificador-m4`, sem contratar uma VPS. A análise foi registrada em `docs/ANALISE_DESKCOMMCRM_SEM_VPS.md`.

O DeskcommCRM é uma aplicação independente em Next.js/React, com Supabase, workers, scheduler e WAHA para WhatsApp. O precificador atual é uma aplicação Flask/Python em Docker, iniciada por Gunicorn, com migrações Alembic e tarefas Python. Portanto, não é recomendável copiar o CRM diretamente para dentro do precificador nem misturar os bancos sem um projeto de integração definido.

Foi confirmado que o DeskcommCRM está sob licença MIT, permitindo uso e modificação com preservação do aviso de copyright e da licença. Também foi confirmado que o WAHA, os workers e o scheduler exigem processos persistentes, o que impede executar a instalação atual integralmente apenas em funções serverless.

Foram comparadas as alternativas Oracle Cloud Always Free, computador próprio/mini-PC, Meta Cloud API com Supabase e jobs serverless, Cloudflare Workers, Vercel Hobby e implementação de um CRM reduzido dentro do Flask. A recomendação é começar com um piloto separado em Oracle Always Free ou computador próprio, mantendo o precificador independente, e integrar inicialmente por links, identificador externo, API mínima e webhooks. Para produção, deve-se escolher entre manter WAHA em uma máquina persistente ou adaptar o fluxo para a Meta Cloud API oficial.

Foram consultadas as páginas oficiais do DeskcommCRM, da licença MIT, do Supabase Free, da Vercel Hobby, dos limites do Cloudflare Workers e do Oracle Cloud Free Tier. A análise não alterou a lógica funcional da aplicação; alterou apenas a documentação.

### Validação

- Relatório `docs/ANALISE_DESKCOMMCRM_SEM_VPS.md` criado e revisado.
- `git diff --check` executado após a documentação.
- Nenhuma dependência, migração ou rota funcional foi alterada.

### Entrega

A documentação será commitada e enviada para a branch `main` do repositório `mauriciobtsso/precificador-m4`.


## 22/10/2026 — Configuração Oracle Cloud Always Free para o DeskcommCRM

Foi revisada a configuração planejada para hospedar o DeskcommCRM independente do M4. A documentação oficial atual da Oracle informa que a cota gratuita contínua do Ampere A1 equivale a **2 OCPUs e 12 GB de memória**, correspondentes a 1.500 horas de OCPU e 9.000 GB-horas por mês. Portanto, a configuração de 4 OCPUs e 24 GB não deve ser considerada gratuita 24/7; ela pode consumir a cota em aproximadamente metade do mês e gerar custo ou exigir créditos.

A orientação para uma instalação sem cobrança é criar uma única VM `VM.Standard.A1.Flex`, com 2 OCPUs, 12 GB de memória, Ubuntu ARM64 elegível para Always Free, 200 GB totais de volume em blocos na região home, IP público e portas de entrada somente SSH, HTTP e HTTPS. WAHA, PostgreSQL e Redis não devem ser expostos diretamente à internet.

Foram consultadas as páginas oficiais da Oracle sobre Free Tier, recursos Always Free, rede e regras de segurança. Nenhum código funcional do M4 foi alterado.


## 22/10/2026 — Diagnóstico de acesso SSH à VM Oracle

Foi analisado o erro `Permission denied (publickey)` ao acessar a nova VM Oracle pelo PowerShell. A conexão de rede e o IP estão funcionando, pois a VM respondeu ao handshake e aceitou o fingerprint; o problema é que o comando foi executado sem `-i` e, portanto, sem informar a chave privada correspondente à chave pública cadastrada na criação da instância.

A orientação é localizar a chave privada baixada da Oracle e conectar com `ssh -i "CAMINHO_DA_CHAVE" ubuntu@IP`, usando a chave exata da instância. Se essa chave tiver sido perdida, ela não pode ser reconstruída a partir da chave pública; será necessário usar uma conexão de console para adicionar uma nova chave ou recriar a VM vazia.

Também foi alertado que os comandos do vídeo não devem ser executados ainda: o DeskcommCRM usa Docker e seu próprio proxy HTTPS, portanto não é necessário instalar Nginx neste momento. O comando `iptables -D INPUT 5` é destrutivo e não deve ser executado sem identificar a regra. O UFW só deve ser configurado depois do primeiro acesso SSH, permitindo SSH, HTTP e HTTPS antes de ativá-lo.

A orientação foi baseada na documentação oficial da Oracle sobre conexão Linux, gerenciamento de chaves e troubleshooting de SSH. Nenhum código funcional foi alterado.


## 22/10/2026 — Correção de permissões da chave privada SSH no Windows

Foi confirmado que a chave pública `ssh-key-2026-10-21.key.pub` foi a enviada à Oracle e que a chave privada correspondente é `ssh-key-2026-10-21.key`. O novo erro `UNPROTECTED PRIVATE KEY FILE` indica que a chave correta foi localizada, mas o OpenSSH do Windows a ignorou porque o arquivo permite acesso ao grupo padrão de usuários.

A correção é remover a herança de permissões do arquivo `.key` e conceder leitura somente ao usuário atual, mantendo o arquivo `.pub` fora do parâmetro `-i`. Após isso, o acesso deve ser tentado com `ssh -i ... ubuntu@IP`. Nenhuma alteração funcional foi feita no M4.


## 22/10/2026 — Correção do principal Windows na ACL da chave SSH

Após a primeira correção, o `icacls` exibiu `POSITIVO-M4\:(R)`, sem o nome do usuário. Isso confirmou que `$env:USERNAME` não foi interpretado corretamente na concessão da permissão. A orientação foi ajustada para obter o principal completo com `whoami`, resetar a ACL e conceder leitura ao valor completo, que deve aparecer como `POSITIVO-M4\cvgbnghj:(R)` ou equivalente.


## 22/10/2026 — Acesso SSH à VM Oracle confirmado

A correção da ACL no Windows foi concluída usando o principal retornado por `whoami`, `POSITIVO-M4\Positivo-M4`. O acesso foi confirmado com a chave privada `C:\OracleCloud\ssh-key-2026-10-21.key`:

`ssh -i $key ubuntu@147.15.20.209`

A VM respondeu com Ubuntu 24.04.5 LTS em arquitetura `aarch64`, host `m4tatica`, confirmando que a instância Oracle está acessível e compatível com o plano de preparação do DeskcommCRM. A próxima etapa deve ser preparar o sistema com segurança e instalar Docker; não será instalado Nginx neste momento e não será executado `iptables -D INPUT 5`.


## 22/10/2026 — Validação de recursos e firewall da VM Oracle

A VM foi validada após o acesso SSH. A memória disponível é de aproximadamente 11 GiB, coerente com a configuração de 12 GB. O sistema está em ARM64 e o filesystem raiz apresenta aproximadamente 96 GiB disponíveis, indicando que o volume de inicialização criado é de cerca de 100 GB, não 200 GB; os 200 GB da cota Oracle são um limite combinado e não aparecem automaticamente no sistema se não forem provisionados/anexados.

O UFW foi instalado e ativado com política padrão de negar entradas e permitir saídas. Foram liberadas as portas 22/tcp, 80/tcp e 443/tcp, inclusive regras IPv6. A instalação removeu `iptables-persistent` e `netfilter-persistent`, sem necessidade de executar remoção manual de regras. Ainda não foi instalado Nginx nem Docker.


## 22/10/2026 — Decisão de iniciar com 100 GB e Docker ausente

Foi confirmado que o volume de aproximadamente 100 GB foi definido intencionalmente para a VM. A decisão é iniciar com esse espaço, monitorar o consumo de Docker, WAHA, logs e backups e somente anexar armazenamento adicional se necessário.

O comando `docker --version` confirmou que o Docker ainda não está instalado. A próxima etapa será instalar Docker Engine, CLI, containerd, Buildx e Docker Compose pelo repositório oficial compatível com Ubuntu 24.04 ARM64. Também foi orientado como colar comandos em uma sessão SSH do PowerShell/Windows Terminal, preferindo colagem por botão direito, `Shift+Insert` ou `Ctrl+Shift+V`, conforme o terminal utilizado.


## 22/10/2026 — Docker validado na VM Oracle ARM64

O Docker foi instalado e validado com sucesso na VM Oracle. Foram confirmados `Docker version 29.9.2` e `Docker Compose version v5.6.1`. O usuário foi adicionado ao grupo `docker` e aplicou `newgrp docker`, permitindo executar comandos sem `sudo` na sessão atual.

O comando `docker run hello-word` falhou apenas por erro de digitação no nome da imagem. Em seguida, `docker run hello-world` baixou e executou corretamente a imagem ARM64, exibindo `Hello from Docker!`. Isso confirma comunicação com o daemon, download do Docker Hub, criação de container e compatibilidade ARM64.


## 22/10/2026 — Plano de swap e DNS do DeskcommCRM

Foi definida a criação de um arquivo de swap de 4 GB na VM Ubuntu, depois de verificar que não existe swap ativa, com permissão 600, ativação imediata e persistência no `/etc/fstab`. A swap será usada como proteção para picos de memória durante Docker e a inicialização da stack.

Foi definido o DNS inicial do CRM como um registro `A` para `crm.m4tatica.com.br`, apontando para o IP público efêmero atual da Oracle. O registro deverá ficar inicialmente como **DNS only** na Cloudflare durante a validação do domínio e a emissão do certificado pelo proxy do DeskcommCRM. Se o IP efêmero mudar, o registro deverá ser atualizado; posteriormente poderá ser avaliada uma solução de IP reservado ou DNS dinâmico.

As orientações foram baseadas na documentação oficial da Cloudflare sobre registros DNS, status de proxy e modos SSL. Nenhuma alteração funcional foi feita no M4.


## 22/10/2026 — Registro DNS do CRM configurado

Foi confirmado que a Cloudflare está com o registro `A` `crm.m4tatica.com.br` apontando para `147.15.20.209`, com status **Somente DNS**, que é a configuração correta para a fase inicial.

Na VM Ubuntu, `nslookup` não estava instalado e `Resolve-DnsName` não existe no Bash; este último é um comando do PowerShell do Windows. A validação poderá ser feita com `getent hosts` já disponível ou instalando `dnsutils` para usar `nslookup`/`dig`. Nenhum código funcional do M4 foi alterado.


## 22/10/2026 — DNS resolvido na VM e próximo passo de instalação

A consulta `getent hosts crm.m4tatica.com.br` retornou `147.15.20.209`, confirmando que o subdomínio resolve corretamente a partir da própria VM Oracle.

O próximo passo planejado é criar e validar a swap de 4 GB, conferir disco e Docker e então clonar o repositório do DeskcommCRM para revisar o instalador antes da execução. A instalação não será iniciada às cegas; primeiro serão confirmados domínio, modo de banco/Supabase, configuração WAHA por QR e variáveis de ambiente.


## 22/10/2026 — Supabase Free aprovado para o piloto do DeskcommCRM

Foi confirmado que o Supabase Free será utilizado como backend independente do DeskcommCRM no piloto. O plano fornece PostgreSQL, Auth, Storage e Realtime, dentro dos limites atuais de 500 MB de banco, 1 GB de arquivos, 5 GB de egress e até dois projetos ativos; projetos gratuitos podem ser pausados após uma semana de inatividade e o suporte é comunitário.

O repositório do DeskcommCRM foi clonado com sucesso em `/opt/DeskcommCRM` na VM Oracle ARM64. O arquivo `.env.hostgator.example` fica na raiz do projeto, e não dentro de `hostgator-setup-kit`; a tentativa de leitura no subdiretório falhou apenas por caminho incorreto.

A configuração do Supabase para o instalador usará `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` e `SUPABASE_DB_URL` com a conexão IPv4 do **Session pooler**. O schema/baseline e as extensões deverão ser aplicados pelo instalador; não será usado Aiven nesta primeira implantação. Segredos não devem ser enviados pelo chat, commitados ou colocados no repositório do M4.


## 22/10/2026 — Hospedagem própria Oracle; HostGator não utilizado

Foi confirmado que a implantação não utilizará HostGator. O DeskcommCRM será hospedado na VM própria Oracle Cloud, com o domínio `crm.m4tatica.com.br` gerenciado pela Cloudflare e utilizando somente os recursos gratuitos definidos no projeto.

O diretório `hostgator-setup-kit` é apenas o nome histórico do kit de instalação do repositório; seu uso na VM Oracle não implica contratação, integração ou dependência da HostGator. A arquitetura seguirá com Next.js/serviços do DeskcommCRM em Docker na Oracle, Supabase Free como banco/serviços gerenciados e Cloudflare como DNS.

Antes da instalação definitiva, será executado somente o script interativo de pré-verificação `bash hostgator-setup-kit/comecar.sh`, que não instala nada sem confirmação. Nenhum código funcional do M4 foi alterado.


## 22/10/2026 — Pré-instalador iniciado na VM Oracle

O exemplo de ambiente foi conferido e confirmou os campos do Supabase e das URLs do aplicativo. O script `bash hostgator-setup-kit/comecar.sh` foi iniciado dentro de `/opt/DeskcommCRM` na VM Oracle. O menu identificou corretamente que o usuário está dentro do servidor e aguarda a opção `3` — servidor já existente e sessão atual dentro da VPS.

A instalação definitiva ainda não foi confirmada nem executada; a próxima etapa é avançar pelo assistente e revisar cada pergunta antes de aceitar alterações.


## 22/10/2026 — Escolha do provedor de IA no instalador

O instalador apresentou OpenRouter, Anthropic e OpenAI. Como o objetivo desta implantação é utilizar ferramentas gratuitas e evitar custos, a orientação é escolher `1) OpenRouter`, não aceitar o padrão Anthropic. O OpenRouter pode oferecer modelos com identificador `:free`, mas a disponibilidade, limites e desempenho dependem do provedor/modelo; a chave deve ser criada sem habilitar cobrança e não deve ser compartilhada no chat.

Anthropic e OpenAI não foram escolhidos porque, em geral, exigem créditos ou cobrança para uso de API. A IA é opcional para o funcionamento básico do CRM e poderá ser trocada posteriormente.


## 22/10/2026 — Configuração inicial do instalador do CRM

No assistente interativo, foi selecionado OpenRouter como provedor de IA. O domínio foi corrigido para o formato exigido, sem protocolo: `crm.m4tatica.com.br`. O e-mail `m4tatica@gmail.com` foi aceito para avisos de SSL.

O instalador chegou à pergunta da imagem Docker do aplicativo, oferecendo por padrão `ghcr.io/melgarafael/deskcommcrm:1.87.0`. A orientação é aceitar a imagem padrão com Enter, preservando a versão oficial fornecida pelo projeto e compatível com a implantação ARM64. A instalação definitiva ainda não foi confirmada.


## 22/10/2026 — Credenciais Supabase no instalador

A imagem padrão do app foi aceita e o instalador validou a Project URL do Supabase. A chave `anon` foi apresentada no terminal, mas a validação da `service_role` retornou HTTP 400 e o instalador voltou a solicitar o campo. O diagnóstico principal é colagem incorreta ou uso de uma chave diferente da chave legada `service_role`; o instalador exige a chave `service_role` de `Settings > API`, não a chave `anon`, `publishable` ou `secret` moderna.

Foi orientado usar colagem pelo Windows Terminal com `Ctrl+Shift+V`, botão direito ou `Shift+Insert`. Como entradas de senha/chaves ficam ocultas no prompt, a ausência de caracteres visíveis é normal. A chave `service_role` não deve ser enviada pelo chat, screenshot, GitHub ou arquivo público.


## 22/10/2026 — Connection string Supabase exposta e URI inválida

Durante o instalador, a connection string do Supabase foi colada em mensagem e continha a senha do banco. Por segurança, a senha deve ser considerada comprometida e trocada imediatamente no painel do Supabase antes de continuar. O registro não armazena a string nem qualquer segredo.

A senha também continha `%`, caractere que precisa ser percent-encoded quando usado em uma URI PostgreSQL. A orientação é gerar uma nova senha forte sem caracteres reservados de URI, ou copiar a URI do Supabase e aplicar a codificação correta. O teste do instalador puxou normalmente a imagem `postgres:17-alpine`; a falha de conexão não indica incompatibilidade ARM64 e deve ser corrigida pela troca/codificação da senha.


## 22/10/2026 — Revisão da configuração antes da instalação

O resumo do instalador foi revisado. Estão corretos o domínio, e-mail ACME, imagem oficial ARM64, URL/chaves do Supabase, e-mail do proprietário, nome do app e configurações opcionais. O `SUPABASE_ACCESS_TOKEN` vazio é adequado porque o projeto Supabase já foi criado manualmente.

Foi identificada uma pendência: `OPENROUTER_API_KEY` está vazio apesar de OpenRouter ter sido selecionado como provedor. Antes de confirmar, deve-se corrigir o item 9 com uma chave OpenRouter; caso se opte por não usar IA no primeiro momento, deve-se voltar e escolher explicitamente um modo sem IA, se oferecido, em vez de manter um provedor selecionado sem chave.

A connection string exibida de forma mascarada deve ser a nova string gerada após a troca da senha comprometida. Nenhum segredo foi armazenado no registro.


## 22/10/2026 — Instalação do DeskcommCRM concluída na Oracle

A instalação foi concluída com sucesso na VM Oracle. O instalador confirmou DNS, aplicou extensões `vector`, `citext` e `pg_trgm`, aplicou o schema do Supabase com 203 tabelas públicas, criou e promoveu o proprietário `m4tatica@gmail.com` a super-admin e iniciou 13/13 recursos Docker.

Imagens e serviços confirmados: Caddy, app `ghcr.io/melgarafael/deskcommcrm:1.87.0`, scheduler, worker, WAHA ARM64 `devlikeapro/waha:noweb-arm-2026.7.2`, Redis e serverless Redis HTTP. O app ficou saudável, o catálogo de modelos foi semeado e as chaves de cifra foram ativadas.

Pendências pós-instalação: configurar manualmente no Supabase `Authentication > URL Configuration` com Site URL `https://crm.m4tatica.com.br` e Redirect URL `https://crm.m4tatica.com.br/auth/confirm`; instalar o pacote `cron` e repetir o instalador para ativar automações e o botão de atualização; configurar SMTP/Resend somente se forem necessários convites, recuperação de senha e PDF de LGPD. A telemetria de erros anonimizados ficou ligada por escolha durante o assistente e pode ser desligada posteriormente.

O acesso inicial e a conexão do WhatsApp por QR Code ainda precisam ser testados no navegador. Nenhum código funcional do M4 foi alterado.


## 22/10/2026 — Timeout no acesso público ao CRM

O acesso ao endereço `https://crm.m4tatica.com.br/` apresentou `ERR_CONNECTION_TIMED_OUT`. A validação externa confirmou que o DNS resolve `crm.m4tatica.com.br` para `147.15.20.209` e que as portas 80 e 443 aceitam conexão TCP. Entretanto, HTTP retorna resposta vazia e HTTPS fica travado durante o handshake TLS.

O problema preliminar não parece ser DNS ou ausência de regra básica de rede; é necessário verificar localmente na VM o Caddy, os listeners 80/443, os logs do proxy e as respostas localhost. Nenhum reinício ou alteração destrutiva foi executado.


## 22/10/2026 — Causa do timeout identificada: ingress da Oracle bloqueando ACME

O diagnóstico local confirmou que todos os containers estão ativos, o app está saudável, o Caddy escuta em `0.0.0.0:80` e `0.0.0.0:443`, e HTTP local responde `308 Permanent Redirect` para HTTPS. O HTTPS local retorna alerta TLS interno porque ainda não há certificado válido.

Os logs do Caddy mostram que os desafios ACME HTTP-01 e TLS-ALPN-01 falharam com timeout ao tentar alcançar `147.15.20.209`. Portanto, as regras de entrada da VCN Security List ou NSG da Oracle não estão permitindo corretamente o tráfego público TCP 80/443, apesar do UFW estar configurado. O próximo ajuste é liberar TCP 80 e 443 de `0.0.0.0/0` na camada de rede da Oracle; não é necessário alterar Docker, Caddy ou DNS.


## 22/10/2026 — Correção das regras Oracle: porta de destino

Foi revisada a configuração feita na Default Security List da VCN. As regras foram criadas com `80` e `443` no intervalo de portas de origem e o destino em branco. Isso está invertido para tráfego web: clientes usam portas de origem efêmeras, enquanto a VM deve receber nas portas de destino 80 e 443.

A orientação foi corrigida para deixar o intervalo de portas de origem vazio/qualquer e configurar a porta de destino como `80` em uma regra e `443` em outra, com origem `0.0.0.0/0`, protocolo TCP e monitoramento de estado mantido. O comando destrutivo `iptables -D INPUT 5` do vídeo continua não sendo recomendado.


## 23/10/2026 — Preparação de acesso à VPS via Tailscale

Foi identificada a branch remota `feature/api-catalogo-openlivery`, com commit `e9d05a0`, contendo uma API Flask autenticada e somente leitura para o catálogo: `GET /api/v1/catalogo/produtos` e `GET /api/v1/catalogo/produtos/<slug>`. A implementação usa o segredo de ambiente `OPENLIVERY_CATALOG_API_KEY`, Bearer token, limite de requisições e respostas sem cache; os testes da branch foram registrados como aprovados pelo commit. A API ainda não foi publicada na VPS.

O Sandbox foi escolhido como único dispositivo disponível para a conexão Tailscale. O cliente Tailscale ARM64 1.104.2 foi instalado e o serviço foi habilitado. Como o Sandbox usa rede link-local `169.254.x.x`, foi configurado userspace networking na porta local 1055 e aplicado o workaround documentado `TS_ASSUME_NETWORK_UP_FOR_TEST=1`, sem alterar rotas padrão, exit node, DNS ou políticas de firewall. O daemon gerou uma URL de autorização; ela não foi salva neste registro por ser sensível. A autorização da conta Tailscale ainda está pendente.


## 23/10/2026 — API autenticada do catálogo para o OpenLivery

### Objetivo

Publicar a API de consulta somente leitura do catálogo do M4 e conectá-la ao agente **Consultor** do OpenLivery, sem alterar a API Meta e sem expor dados administrativos do catálogo.

### Implementação e publicação

- Incorporada na `main` a branch `feature/api-catalogo-openlivery` por merge commit `afe0342`.
- A API foi publicada no serviço Render **Loja-M4**, ligado ao repositório `mauriciobtsso/precificador-m4`, com deploy automático pela `main`.
- Foi gerado um token aleatório forte para `OPENLIVERY_CATALOG_API_KEY` e gravado somente como variável secreta do Render. O valor do segredo não foi salvo neste repositório, em arquivos de configuração ou neste registro.
- O deploy Render `dep-dbds8g2d6m0s738789e0` ficou com status **live**.
- O endpoint publicado é `GET https://loja.m4tatica.com.br/api/v1/catalogo/produtos`, protegido por `Authorization: Bearer <token>` e com parâmetro de busca `q`.

### Configuração do OpenLivery

- Agente configurado: **Consultor**, ID `1ebd6d64-5f7e-4735-a6dc-b5c7ef785573`.
- Criada a HTTP Tool `buscar_produtos_catalogo` com método `GET`.
- A ferramenta usa o domínio público `loja.m4tatica.com.br`, parâmetro obrigatório `q` e cabeçalho Authorization armazenado criptografado pelo OpenLivery.
- As instruções da ferramenta orientam consultar produtos, preço, promoção, disponibilidade, marca, categoria e código, responder somente com dados retornados e não inventar preço ou estoque.

### Validações

- `python3 -m py_compile` dos módulos da API e do teste — aprovado.
- `git diff --check` — aprovado.
- Teste externo autenticado no endpoint Render/domínio público — HTTP **200**, resposta JSON válida e paginação retornada.
- Verificado que a ferramenta aparece ativa na aba **Tools** do agente Consultor.
- O `pytest` não estava instalado no Sandbox local; a validação não alterou as dependências do projeto nem a produção.

### Segurança e observações

- O token de produção não foi incluído em commit, documentação ou resposta final; deve ser tratado como segredo compartilhado entre Render e OpenLivery.
- A API é somente leitura, exige autenticação Bearer e não usa a API Meta.
- O commit foi publicado na branch `main` e o repositório ficou sincronizado com `origin/main`.


### Complemento — consulta detalhada por produto

Após a publicação inicial, foi criada também a HTTP Tool `consultar_produto_catalogo` no agente **Consultor**, usando `GET https://loja.m4tatica.com.br/api/v1/catalogo/produtos/{slug}`. O parâmetro de caminho `slug` é obrigatório, o mesmo cabeçalho Bearer é armazenado criptografado pelo OpenLivery e as instruções determinam que a ferramenta seja usada quando a busca já tiver identificado um produto específico. O agente agora dispõe de busca por termo e consulta detalhada por slug.


## 23/10/2026 — Respostas concisas e foco no estoque real do OpenLivery

### Solicitação

Foi identificado que o agente Consultor estava respondendo a uma entrada simples como “g2c” com explicações longas, variantes de armas, acessórios, regras legais e várias perguntas de triagem, mesmo quando o objetivo era consultar munições disponíveis.

### Ajuste realizado

As instruções principais do agente Consultor no OpenLivery foram atualizadas com base no documento anexado `InstruçõesdeComportamentoparaaIA.docx`, preservando as regras de compliance, sigilo, atendimento humano e dependência das autoridades públicas.

Foi adicionada uma regra explícita de concisão: no máximo três frases ou cinco itens curtos por resposta, salvo quando o cliente solicitar detalhes; no máximo uma pergunta objetiva por vez; sem discursos comerciais, explicações jurídicas extensas ou repetição.

Para catálogo e estoque, o agente agora deve consultar primeiro `buscar_produtos_catalogo`, mostrar somente produtos retornados pela API e nunca inventar preço, quantidade, promoção, compatibilidade ou estoque. Quando a mensagem contiver somente um modelo de arma, como “G2C”, e o contexto for munição, o agente deve perguntar objetivamente qual calibre e não listar variantes da arma, carregadores ou coldres. A ferramenta `consultar_produto_catalogo` deve ser usada somente quando já existir um slug retornado pela busca.

### Validação

- Configuração salva no agente **Consultor** do OpenLivery.
- As duas ferramentas de catálogo permaneceram ativas.
- Um teste novo com “g2c” foi enviado no Playground; o provedor gratuito ainda estava processando a resposta no momento do registro, portanto o resultado do Playground não foi marcado como aprovado.
- Nenhuma chave ou segredo foi alterado ou incluído no repositório.



## 23/10/2026 — Base legal revisada e aplicada ao OpenLivery

### Solicitação

O agente Consultor estava variando as respostas sobre compra de armas e munições e afirmando requisitos sem confirmação, como curso de tiro ou teste psicológico para compra de munição. Foi fornecido um material gerado pelo NotebookLM com legislação, regras operacionais, auditoria de inconsistências e respostas seguras.

### Revisão realizada

O material foi revisado antes da aplicação. A base foi consolidada em `docs/BASE_CONHECIMENTO_LEGAL_OPENLIVERY.md`, removendo ou bloqueando o uso automático de pontos incompletos ou conflitantes. A versão revisada separa arma de munição, cidadão civil de CAC/policial/militar, e aquisição de registro, posse, porte e transporte.

Foram mantidos como bloqueios: não inventar requisitos; não afirmar curso, teste psicológico, laudo ou certidão como exigência geral; não informar cotas específicas de CAC sem validação humana; não usar regras antigas ou conflitantes da PMPI como regra geral; não prometer prazo, aprovação, taxa, dispensa de documento ou resultado de recurso; e não solicitar senha do gov.br, dados bancários ou documentos originais fora do procedimento formal.

### Aplicação no OpenLivery

- Salvo o contexto manual prioritário no agente **Consultor**, com 2.228 caracteres de regras de segurança jurídica e concisão.
- Gerado o PDF `BASE_CONHECIMENTO_LEGAL_OPENLIVERY.pdf` a partir da base revisada.
- PDF carregado no agente Consultor e processado com sucesso; o OpenLivery confirmou **6.174 caracteres extraídos**.
- Adicionada resposta fixa para “Precisa fazer curso de tiro ou teste psicológico para comprar munição?”, orientando a não tratar esses itens como exigência geral e a confirmar a categoria.

### Validação

No Playground, em conversa nova, a pergunta “Para comprar munição, preciso fazer curso de tiro e teste psicológico na Polícia Federal?” fez o agente perguntar primeiro se o cliente é cidadão civil, CAC/atirador, policial ou outra categoria. A fonte exibida foi `BASE_CONHECIMENTO_LEGAL_OPENLIVERY.pdf`. O segundo turno, após a identificação como cidadão civil, estava em processamento no momento da conferência e não foi declarado como aprovado.

Nenhuma chave, senha ou segredo foi incluído no repositório.


## 23/10/2026 — Diagnóstico dos modelos gratuitos para reconhecimento de imagem e áudio

### Investigação

Foi verificada a configuração do agente Consultor no OpenLivery. O provedor selecionado é **OpenRouter** e o modelo atual é `nvidia/nemotron-3.5-lightning:free`. As opções **Image recognition** e **Audio recognition** estão ativadas, porém são apenas capacidades do agente; não existe, nessa tela, um seletor separado de modelo para cada modalidade.

A consulta ao catálogo público do OpenRouter mostrou que o modelo atual não aparece entre os modelos gratuitos com entrada de imagem, áudio ou vídeo. Assim, ele é adequado para texto, mas não deve ser considerado suficiente para reconhecimento multimodal. O OpenLivery permite informar manualmente outro identificador no seletor de modelo usando a opção **Use [model]**.

Foram identificadas opções gratuitas multimodais no catálogo atual, incluindo `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free`, com entrada de texto, áudio, imagem e vídeo; `thinkingmachines/inkling:free` e `thinkingmachines/inkling-small:free`, com texto, imagem e áudio; e `nvidia/nemotron-3.5-super-vl:free`, com texto, imagem e vídeo. Nenhuma alteração de modelo foi salva nesta investigação.

### Referências consultadas

- Catálogo público de modelos do OpenRouter: https://openrouter.ai/api/v1/models
- Documentação de multimodalidade por imagem: https://openrouter.ai/docs/features/multimodal/images
- Documentação de entrada de áudio: https://openrouter.ai/docs/features/multimodal/audio

Nenhuma chave ou segredo foi alterado ou incluído no repositório.



## 24/10/2026 — Aplicação do Nemotron 3 Nano Omni e testes multimodais

### Configuração aplicada

Com autorização explícita, o agente **Consultor** do OpenLivery foi alterado de `nvidia/nemotron-3.5-lightning:free` para `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free`, usando o provedor OpenRouter. As opções **Image recognition** e **Audio recognition** permaneceram ativadas. O OpenLivery confirmou **Configuration saved**.

### Testes realizados no Playground

- **Imagem:** foi anexado `teste-openlivery.png`, contendo texto de teste, e enviada a solicitação para descrever o conteúdo. O Playground retornou `An unexpected error occurred`.
- **Áudio:** foi anexado `teste-openlivery.wav`, com fala em português para transcrição, e enviada a solicitação “Transcreva o áudio anexado.”. O Playground também retornou erro genérico; em uma resposta intermediária, o agente informou que não havia áudio anexado, apesar do anexo ter sido selecionado.

### Resultado

O modelo foi salvo corretamente, mas os testes de imagem e áudio não foram aprovados. O mesmo erro genérico apareceu nas duas modalidades, indicando falha na integração multimodal do OpenLivery, no formato encaminhado ao OpenRouter ou na disponibilidade/compatibilidade do endpoint gratuito, e não apenas em uma modalidade específica. A consulta de logs da VPS foi interrompida porque o Tailscale SSH solicitou nova autenticação; nenhum segredo foi alterado ou incluído no repositório.


## 11/11/2026 — Roteiro e script para piloto comparativo de OCR em PDFs

### Artefatos preparados

- Criado `tools/ocr_comparison/README.md` com o protocolo da amostra, critérios de avaliação manual, configuração isolada, comandos, interpretação de métricas e limitações do benchmark do upstream.
- Criado `tools/ocr_comparison/compare_pdf_ocr.py`, que compara o extrator local do M4 (`pdfplumber`/Tesseract com Poppler quando necessário) com o modo automático `pdf_oxide`, usando o mesmo limite padrão de três páginas e a dica de idioma `pt` (modelo Latin).
- O comparador não chama Groq, OCR.Space ou outro serviço de OCR externo, não inicializa o Flask, não acessa banco e não altera os PDFs. Por padrão, o JSON contém métricas, tempos e IDs derivados do hash do arquivo, sem nome original ou texto OCR. Salvar texto e incluir nomes exige flags explícitas; arquivos de texto são gravados com permissões restritas no sistema POSIX.
- O provisionamento de modelos do `pdf_oxide` é opcional e explícito (`--prefetch-oxide-models`). Foi tratado o export do prefetch do wheel 0.3.78, disponível no módulo nativo do pacote.

### Validação

- `py_compile` do script e `--help` — aprovados.
- Criado e processado somente um PDF sintético local, sem documentos reais. O comparativo concluiu nos dois motores; o relatório indicou `ocr_used=true` no `pdf_oxide`. Os resultados foram verificados apenas por contagens/métricas; nenhum texto bruto foi exportado.
- O pacote `pdf_oxide[ocr]==0.3.78`, ONNX Runtime, Tesseract e idiomas `por`/`eng` foram instalados em ambiente de validação temporário; isso não alterou `requirements.txt` nem o ambiente de produção.
- O teste valida a instrumentação e a execução técnica, não a superioridade do OCR. A acurácia em documentos brasileiros ainda depende da avaliação contra referência manual autorizada, conforme o roteiro.
- Nenhum documento de cliente foi processado; nenhum dado foi enviado a terceiros; nenhuma linha foi gravada no banco.

## 17/11/2026 — ID externo de munições SisgCorp/SICOVEM

Adicionado o campo opcional **ID da munição** ao cadastro de Produtos. O campo aparece no formulário somente quando o tipo selecionado é Munição, aceita o identificador usado nos sistemas SisgCorp e SICOVEM e é removido automaticamente quando o produto deixa de ser desse tipo. O valor também é salvo pelo fluxo normal e pelo autosave, registrado no histórico do produto e copiado ao duplicar um produto de munição.

O ID preenchido passou a aparecer na listagem de produtos, no modal de visualização e no módulo de conferência de munições. Cada item da conferência guarda um snapshot do ID no momento da leitura, garantindo que os relatórios históricos não mudem caso o cadastro do produto seja alterado posteriormente. As exportações Excel e PDF do inventário passaram a incluir a coluna **ID da munição**, mantendo o agrupamento separado por código, ID, calibre e lote. A tela do inventário também exibe o ID em desktop e mobile.

Foi criada a migração `20261117_id_municao_sisgcorp_sicovem.py`, encadeada após `20261006_inventario_municoes`, com coluna opcional no cadastro de produtos e nos itens do inventário.

## 17/11/2026 — Correção do deploy: merge dos heads Alembic

O deploy do Render falhou na inicialização ao executar `flask db upgrade`, com o erro `Multiple head revisions are present for given argument 'head'`. A análise identificou dois heads independentes: `20261016_decl_res_data` e `20261117_id_municao_sisgcorp_sicovem`.

Criada a migração merge-only `20261117_merge_heads_declaracoes_municoes.py`, com os dois heads como `down_revision` e sem operações de alteração de dados. Isso unifica o grafo Alembic em um único head e permite que o comando de inicialização do Docker conclua antes de iniciar o Gunicorn.

## 17/11/2026 — Correção do limite do `alembic_version` no PostgreSQL

O segundo deploy revelou que a coluna `alembic_version.version_num` do banco possui limite de 32 caracteres. O revision ID `20261117_id_municao_sisgcorp_sicovem` ultrapassava esse limite e causava `psycopg2.errors.StringDataRightTruncation` ao registrar a migração.

Os revision IDs foram encurtados para `20261117_id_municao_sisgcorp` e `20261117_merge_decl_mun`, mantendo a identificação única e atualizando a relação entre as migrações. Nenhuma operação de negócio ou dado da aplicação foi alterado.

## 17/11/2026 — ID antes do código no inventário de munições

Reorganizadas as colunas do inventário para exibir **ID** antes de **Código** em todos os pontos da conferência: tabela desktop, cartões mobile, PDF e Excel. O cabeçalho passou a usar somente o nome **ID**, mantendo o ID externo da munição identificado de forma mais objetiva para a conferência e entrega ao Exército.

## 17/11/2026 — Correção dos valores das colunas ID e Código

Corrigida a montagem das células do PDF do inventário. A lista de exportação mantém a ordem `[ID, Código, ...]`, e a renderização agora utiliza `row[0]` na coluna **ID** e `row[1]` na coluna **Código**. Assim, os títulos e os valores ficam alinhados corretamente na coluna A e na coluna B.

## 18/11/2026 — Correção das logos de marcas e modernização das configurações

Corrigido o upload de logos em `/produtos/configs`: os arquivos estavam sendo enviados ao bucket privado, enquanto o caminho `produtos/*` é servido pelo CDN público. Os uploads de criação e edição de marcas agora usam explicitamente o bucket `m4-loja-publico` e salvam a chave canônica do arquivo, permitindo que o helper global gere a URL pública corretamente.

A página de configurações de produtos também foi modernizada mantendo o layout do Sistema M4: tipografia menor e harmonizada, abas compactas, cartões-resumo, tabelas mais limpas, botões consistentes, responsividade para telas menores, preview da logo no modal e fallback visual quando uma imagem não carregar. As cinco áreas foram contempladas: categorias, marcas, calibres, tipos e funcionamentos.

## 18/11/2026 — Tratamento de erro no upload de logos

Corrigido o JavaScript do cadastro de marcas para não tentar interpretar como JSON uma página HTML retornada pelo proxy ou servidor. A resposta agora é lida com segurança, exibindo o status e uma mensagem compreensível; também foi incluído limite preventivo de 8 MB para arquivos de logo.

## 19/11/2026 — Visualização de produto respeita promoção expirada

Identificado que a rota AJAX `/produtos/<id>/visualizar` calculava o valor do cartão diretamente com `preco_final` ou `preco_a_vista`, sem executar a regra temporal de `Produto.calcular_precos()`. Com isso, um valor gravado durante uma promoção podia continuar aparecendo na visualização mesmo após `promo_data_fim`, enquanto `promo_ativada` permanecia marcada.

A rota passou a calcular o preço vigente no momento da consulta usando o mesmo método da listagem administrativa. O valor à vista e todas as parcelas do cartão agora são derivados desse preço efetivo, respeitando início, fim e expiração da promoção.

## 19/11/2026 — Compartilhamento rápido do link público da loja

Adicionada uma ação específica **Enviar link da loja** na lista administrativa de produtos, disponível na tabela desktop e nos cartões mobile. O botão monta uma mensagem curta com o nome do produto e seu endereço canônico em `loja.m4tatica.com.br/produto/...`, abrindo o WhatsApp com o texto preenchido para revisão antes do envio.

O botão anterior de WhatsApp foi preservado para continuar gerando/copiar as informações comerciais internas do produto. A URL pública é construída com o helper canônico da loja para evitar o envio de endereços internos do painel.

## 23/11/2026 — Imagens de compartilhamento no WhatsApp

Corrigida a pré-visualização social das páginas públicas de produtos e categorias. As páginas de produto agora enviam ao Open Graph uma URL absoluta, pública e normalizada da foto principal, com fallback para `sem-foto.jpg` quando a imagem não está disponível. Também foram adicionados `og:image:secure_url`, textos alternativos e os metadados equivalentes do Twitter Card para melhorar a leitura por WhatsApp e outros crawlers.

Nas páginas de categoria, o compartilhamento deixou de usar a logo transparente com detalhes claros. A prévia passa a utilizar a foto do primeiro produto disponível na categoria e usa a imagem neutra `sem-foto.jpg` somente quando não há produto com foto.

## 23/11/2026 — Modernização da gestão de categorias e descrições comerciais

Modernizada a interface de `/produtos/categorias` seguindo o padrão visual de `/produtos/configs`: tipografia mais compacta, ícones consistentes, espaçamento harmonizado, tabela responsiva, ações com indicação acessível e resumo visual com total de categorias, categorias principais, subcategorias e itens exibidos no menu.

O formulário de criação e edição também foi reorganizado em painéis objetivos, com orientação para nomes, URLs amigáveis, hierarquia, ícones, ordem de exibição e descrições voltadas à conversão. Foi criada a migração `20261123_cat_desc`, que preenche somente categorias sem descrição com um texto comercial neutro e seguro, preservando todas as descrições existentes. O fallback da descrição na vitrine pública também foi aprimorado para novos cadastros sem texto.


## 27/11/2026 — Validação de `crm_search_products` e consulta manual do catálogo G2C

Durante a investigação do atendimento do contato Mauricio, telefone `+5586998046326`, a busca direta pelo telefone no Inbox havia retornado “Nenhuma conversa com esses filtros”. Esse diagnóstico foi intermediário e está **superseded**: a conversa correta foi localizada pela busca global por `G2C`, com contato/lead `3e0c775a-79cb-46a4-9893-abcde7717440`, conversa `4f51b51c-86db-4a30-9ec9-99f4eaec079d` e canal `558630255885`.

A auditoria `api_audit_log` foi consultada em modo somente leitura, filtrando `action = mcp.tool_called` e `metadata.tool_name = crm_search_products`. A confirmação é positiva: a ferramenta foi executada de fato, e não apenas montada no turno. Foram registradas chamadas para `.380`, `380`, `pistola calibre permitido`, `pistola`, `.380 pistola`, `pistola 380` e, posteriormente, `G2C .380`. Todas retornaram `success: false`, `desfecho: sem_resultado` e `motivo: nao_encontrado`, com `limite: 8` e `somente_disponiveis: true`. Não foram expostos tokens, senhas ou chaves. A auditoria não registrou `contact_id` nessas entradas; a correlação foi feita pelos timestamps, request IDs e pelo agente publicado.

Foi feita uma requisição simulada somente leitura ao backend oficial usado pela ferramenta, consultando `catalog_products` para a organização correta, com `ativo = true` e busca de `G2C` em nome, código, descrição e marca. O retorno foi vazio. A varredura adicional dos produtos ativos retornou `0` registros e nenhum produto contendo `G2C`. Não houve alteração em estoque, catálogo, pedido, configuração ou sessão WhatsApp.

Conclusão: a IA está acionando a ferramenta oficial de catálogo em parte dos turnos, porém o catálogo oficial atualmente consultado não possui produtos ativos nem dados confirmados de G2C. As respostas que apresentaram variantes, preços ou especificações de G2C não foram confirmadas pela API e não devem ser usadas como informação comercial válida. O agente permanece em modo de teste e o atendimento público não foi liberado. Permanecem como pendências a investigação da rotina de carga/sincronização do catálogo, a revisão separada do `flywheel_judge` que usa `nvidia/nemotron-3-super-120b-a12b:free` e retorna HTTP 404, e a persistência da rede interna do worker no Compose.



## 27/11/2026 — Investigação da origem do catálogo vazio e dos scripts de sincronização

A causa do catálogo vazio foi identificada no código e confirmada no banco da organização `22c77cd1-b71c-4a3d-98ca-3d64e94676bc`. A tabela lida pelo agente (`catalog_products`) foi criada pela migration `20260901120000_0204_catalogo_de_produtos_da_loja.sql` como catálogo próprio da loja, separado de `nuvemshop_products`. A migration/baseline cria estrutura, índices, RLS e permissões, mas não possui seed de produtos comerciais. O catálogo foi projetado para ser preenchido manualmente ou por planilha.

O único importador de produtos encontrado é `POST /api/v1/products/import` (`app/api/v1/products/import/route.ts`). Ele exige papel `manager`, recebe um arquivo CSV no campo `file`, usa `lib/catalogo/planilha.ts`, aceita colunas como `codigo`, `nome`, `preco`, `marca`, `categoria` e `estoque`, e grava por upsert em `catalog_products`. O parser não importa XLSX diretamente; arquivos Excel precisam ser exportados como CSV UTF-8. A tela `/app/products` também informa que é desse catálogo que a IA obtém preços. Não foi encontrada chamada bem-sucedida dessa rota na auditoria: não existem eventos `catalog_product.imported` para a organização.

A integração Nuvemshop não alimentou o catálogo. Não existe linha `tenant_integrations` com essa organização e não existe linha em `nuvemshop_products`. O código de Nuvemshop registra os webhooks `product/created`, `product/updated` e `product/deleted`, mas o endpoint apenas valida, arquiva em `webhook_events_log` e emite um evento genérico em `event_log`; não há consumidor que converta esses eventos em linhas de `catalog_products`. O registro de handlers do `event-log-drain` também não contém handler para eventos de produto Nuvemshop. Portanto, mesmo que a integração estivesse conectada, o fluxo atual não sincronizaria produtos para a tabela consultada pelo agente.

O scheduler também não é a origem do problema. O cron `api/v1/cron/sync-model-catalog` sincroniza exclusivamente a tabela `ai_models` com o endpoint público de modelos da OpenRouter. Não foi encontrado cron de produtos, sincronização com o site da M4 Tática, sincronização de `catalog_products` ou importação automática de planilhas. Os logs recentes do app não registram tentativa de importação/sincronização de catálogo.

Medições somente leitura no banco: `catalog_products` da organização = `0` linhas; `catalog_products` ativas = `0`; `nuvemshop_products` = `0`; `tenant_integrations` = `[]`; auditoria de `catalog_product.imported` = `[]`. Nenhuma escrita foi executada nesta investigação.

Conclusão: as planilhas `ARMAS 2710.xlsx` e `MUNIÇÕES 2710.xlsx` que aparecem na base de conhecimento não foram transformadas em produtos de `catalog_products`; alimentar documentos/RAG não preenche a tabela oficial de preços consultada por `crm_search_products`. Antes de liberar o atendimento, é necessário escolher e validar uma fonte de carga: exportar os dados aprovados para CSV e importar pela tela/rota existente, ou implementar uma integração de leitura com a API oficial do site e um sincronizador seguro que grave em `catalog_products`. Nenhuma dessas opções foi executada ou alterada nesta etapa.


## 30/11/2026 — Sincronizador seguro do catálogo oficial do site

Foi implementado no repositório `melgarafael/DeskcommCRM` um cliente autenticado para a API oficial `https://loja.m4tatica.com.br/api/v1/catalogo/produtos` e uma rota protegida para execução controlada em `/api/v1/cron/sync-site-catalog`. A credencial da API foi configurada como segredo no serviço Render responsável pela loja; nenhum valor de chave foi registrado neste arquivo, em logs ou no chat.

O sincronizador lê as consultas configuradas, pagina a API, deduplica por ID externo, valida nome, preço e disponibilidade, converte o preço para centavos e preserva a origem `site_api`. Não sobrescreve produtos de origem manual ou planilha, não remove itens ausentes porque a busca não é um snapshot completo, não inventa quantidade de estoque e trata estoque desconhecido sem controle de quantidade. Produtos explicitamente `out_of_stock` seriam marcados como inativos.

A gravação permanece desativada por configuração (`SITE_CATALOG_SYNC_APPLY=false`). O cron/scheduler não foi alterado e o atendimento público do WhatsApp continua bloqueado em modo de teste. Nenhum produto foi importado ou modificado.

### Validações executadas

- A API oficial autenticada respondeu HTTP 200 para a consulta `G2C` e retornou 9 produtos oficiais, com preços, promoções e disponibilidade informados pela fonte.
- A imagem local do DeskcommCRM foi construída com sucesso e o container `app` foi recriado usando essa imagem, sem reiniciar o scheduler nem alterar o fluxo do WhatsApp.
- A rota protegida respondeu HTTP 200 em dry-run: `recebidos=9`, `validos=9`, `prontos=9`, `conflitos=0`, `gravados=0`, `aplicacao_habilitada=false`.
- Consulta somente leitura ao Supabase após o dry-run retornou HTTP 200 e zero linhas em `catalog_products` para a organização `22c77cd1-b71c-4a3d-98ca-3d64e94676bc`, confirmando que não houve escrita.
- `git diff --check` foi aprovado antes do commit.

### Commits e situação operacional

- DeskcommCRM: commit local `44ff4dd42` — `feat: adicionar sincronizador seguro do catalogo oficial`, branch `main`, um commit à frente de `origin/main`; não foi feito push para o repositório de terceiros.
- Permanecem pendentes, e exigem validação explícita antes de executar: habilitar `SITE_CATALOG_SYNC_APPLY=true`, importar produtos reais, adicionar o sincronizador ao scheduler e liberar o atendimento público.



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

## 01/12/2026 — Correção adicional do STM: execução no iframe

Após a atualização para a versão 1.0.6, o usuário testou a extensão no formulário real do STM. A página mostrou os campos divididos em quatro inputs de CPF e três inputs de data, além de nome e nome da mãe. O popup, porém, informou que nenhum campo compatível foi encontrado.

A causa foi identificada na comunicação da extensão: o popup injetava `portal-fill.js` em todos os frames, mas enviava a mensagem `M4_FILL_NOW` somente ao frame principal. Como o formulário do STM está em um iframe, a mensagem chegava a um documento sem os campos e retornava zero, mesmo quando o script estava presente no frame correto.

A extensão foi atualizada para a versão **1.0.7**. O popup agora executa a função de preenchimento em todos os frames e soma os resultados. O script também considera todos os inputs visíveis, mantendo o fallback do layout legado dividido em partes. A confirmação de preenchimento continua visual e o CAPTCHA e o envio continuam manuais.

### Validação

- `node --test tests/browser_extension/portal-fill.test.js` — **4 testes aprovados**.
- `node --check browser_extension/m4-certidoes/portal-fill.js` — aprovado.
- `node --check browser_extension/m4-certidoes/popup.js` — aprovado.
- Manifesto validado com a versão `1.0.7`.
- `git diff --check` — aprovado.
- Não foram usados dados adicionais, resolvido CAPTCHA ou enviado formulário.

### Procedimento para atualizar

Abrir `chrome://extensions`, clicar em **Recarregar** na extensão M4 Certidões e recarregar a página do STM. Depois, clicar em **Preencher esta página** no popup. O resultado esperado é uma mensagem com os campos preenchidos e conferidos. Revisar nome, CPF e data, resolver o CAPTCHA e enviar somente no portal oficial.

## 01/12/2026 — Confirmação visual da estrutura do formulário STM

A captura enviada pelo usuário confirmou que o formulário real exibe um campo de nome, quatro campos segmentados para CPF, três campos segmentados para a data de nascimento e um campo para nome completo da mãe. O arquivo HTML copiado pelo usuário continha somente o painel de acessibilidade Rybená, e não os elementos do formulário; portanto, não foi usado como fonte de seletores.

A versão 1.0.7 mantém a correção baseada na evidência visual: o popup executa o preenchimento no documento principal e em todos os frames, inclusive no iframe do STM, e consolida o resultado retornado por cada frame. A extensão não resolve CAPTCHA nem envia a certidão.

## 01/12/2026 — Correção específica pelos nomes dos inputs e relay do STM

O código-fonte do frame enviado pelo usuário confirmou os nomes reais do formulário legado: `txt_nome`, `txt_cpf1`, `txt_cpf2`, `txt_cpf3`, `txt_dv`, `txt_dia`, `txt_mes`, `txt_ano` e `txt_nome_mae`. O mesmo frame contém um reCAPTCHA externo do Google.

A versão 1.0.7 ainda podia falhar porque a injeção `allFrames` tentava alcançar também o iframe externo do reCAPTCHA. O popup foi alterado para injetar somente o script no frame principal e enviar uma mensagem ao listener principal. O script principal relaya o comando aos iframes do STM via `postMessage`, sem tentar executar código no iframe do reCAPTCHA. O preenchimento do STM agora usa diretamente os nomes oficiais dos inputs e mantém o fallback anterior.

A extensão foi atualizada para a versão **1.0.8**. Foi adicionado teste específico para os nove inputs nomeados do frame real.

### Validação

- `node --test tests/browser_extension/portal-fill.test.js` — **5 testes aprovados**.
- `node --check browser_extension/m4-certidoes/portal-fill.js` — aprovado.
- `node --check browser_extension/m4-certidoes/popup.js` — aprovado.
- Manifesto validado com a versão `1.0.8`.
- `git diff --check` — aprovado.
- Nenhum CAPTCHA foi resolvido e nenhum formulário foi enviado.

## 09/12/2026 — STM: iframe em outro subdomínio e formulário novo (versão 1.0.9)

Mesmo na versão 1.0.8, o preenchimento do STM continuava falhando. A página `https://www.stm.jus.br/servicos-ao-cidadao/atendimentoaocidadao/certidao-negativa?view=default` carrega o formulário em um iframe de `https://ceneg.stm.jus.br/emitir`. O manifesto liberava somente `https://www.stm.jus.br/*`, então o `portal-fill.js` nunca rodava no iframe e o relay via `postMessage` não tinha quem respondesse.

O formulário atual também mudou. Agora ele tem só quatro inputs: `txt_nome`, `txt_cpf` (campo único com máscara), `txt_dt_nasc` (`type="date"`, valor ISO) e `txt_nome_mae`. Os rótulos genéricos não reconheciam `txt_cpf` nem `txt_nome_mae`, porque `\b` não separa `_` de letras.

Correções:

- `manifest.json`: `host_permissions` e `content_scripts` passaram a usar `https://*.stm.jus.br/*`, que cobre `ceneg` e `www2`. A versão foi para **1.0.9**.
- `portal-fill.js`: incluído um preenchimento direto pelos nomes do formulário novo, antes do fallback legado de nove inputs, que foi mantido.
- `tests/browser_extension/portal-fill.test.js`: novo teste para o formulário do ceneg. Resultado: **6 testes aprovados**.

Para atualizar: abrir `chrome://extensions`, clicar em **Recarregar** e aceitar a nova permissão, se o Chrome pedir. Depois, recarregar a página do STM.

## 09/12/2026 — PC-PI: tipo de certidão, naturalidade, anexo do documento e novos campos do cliente (extensão 1.1.0)

O formulário `https://portal.pi.gov.br/pc/formulario-solicitacao-certidao/` é feito em Contact Form 7. Cada campo fica dentro de um `<label>` sem `for`/`id`, então `field.labels` vinha vazio. Por isso o `select[name=tipo_de_certidao]` não era encontrado, e a extensão também fixava "Antecedentes Criminais". A naturalidade não estava no payload, e o input `file` `envio_de_documento_de_identificacao` era ignorado.

Cadastro de clientes:

- Nova coluna `clientes.rg_data_emissao`, criada pela migração reversível `20261209_cliente_rg_data_emissao` (anterior: `20261203_indices_busca_catalogo`).
- **Naturalidade** (a coluna já existia) e **Data de emissão do RG** foram incluídas nos formulários de cadastro e de edição. A data de emissão também aparece na visão geral do cliente.
- O payload da extensão ganhou `naturalidade`, `nacionalidade`, `rg_data_emissao` e `documento_identificacao_url`. Se `rg_data_emissao` estiver vazio, usa a data de emissão do documento RG mais recente.
- Nova rota autenticada `GET /clientes/<id>/documento-identificacao/arquivo`. Ela entrega o binário do RG mais recente com arquivo, ou da CNH quando não houver RG, lido do bucket privado do R2.

Extensão 1.1.0:

- A PC-PI passou a localizar os campos pelo `name` real, usando o rótulo como alternativa; o rótulo agora considera o `<label>` ancestral. Também preenche a naturalidade.
- Se não houver nome do pai, a mãe é informada em Filiação 01, que é obrigatória.
- O popup mostra o seletor de Tipo de Certidão com as cinco opções exatas do site; o padrão é **Certidão de Inquérito Policial** e a escolha fica salva.
- O popup baixa o documento de identificação com a sessão do M4 e o anexa via `DataTransfer`. Se o download falhar, o popup avisa para anexar manualmente.
- Testes Node: **7 aprovados**, com um teste novo para o formulário Contact Form 7 (tipo escolhido, naturalidade, data e anexo).

O CAPTCHA e o envio continuam manuais. Após o deploy (com a migração), recarregar a extensão em `chrome://extensions`, abrir o cliente no M4 e só então abrir o portal da PC-PI.

## 02/12/2026 — Investigação de pesquisa por tipo de arma e classificação legal

Foi analisada a necessidade de permitir pesquisas como “revólver de calibre permitido”, “rifle de calibre permitido” e “rifle de calibre restrito”. O catálogo atual já possui entidades separadas para tipo de produto, calibre, categoria, marca e funcionamento, além de filtro público por calibre e busca textual. Não existe, porém, campo ou entidade para classificação jurídica vigente, fonte normativa, vigência ou histórico de alterações.

A classificação não deve ser gravada apenas como texto fixo no nome do calibre. A Polícia Federal informa que as definições estão nos arts. 11 e 12 do Decreto nº 11.615/2023 e nas Portarias Conjuntas C Ex/DG-PF nº 2/2023 e nº 3/2024, que estabelecem parâmetros e listagens de calibres nominais. O Decreto considera, entre outros elementos, o tipo de arma, funcionamento, energia e características técnicas. Portanto, o mesmo calibre nominal não deve ser presumido como universalmente permitido ou restrito em todos os tipos de arma.

A solução recomendada é criar uma classificação legal versionada, com status `permitido`, `restrito`, `proibido` ou `não classificado`, vinculada ao produto e/ou a uma regra por combinação de tipo de arma, calibre, funcionamento e parâmetros técnicos. Cada regra deve guardar fonte normativa, data de início de vigência, eventual data de fim, observação e responsável pela validação. O produto deve manter a classificação aplicada como dado conferido, sem que a IA faça inferência jurídica a partir do nome.

Na interface pública, a primeira etapa deve adicionar filtros separados para tipo de produto, calibre e classificação legal, com combinações como `tipo=revólver&classificacao=permitido` e `tipo=rifle&classificacao=restrito`. A classificação deve aparecer como etiqueta somente quando estiver validada; itens não classificados devem continuar pesquisáveis, mas sem receber selo permitido ou restrito. No cadastro administrativo, a classificação deve ser obrigatória apenas para produtos sujeitos a controle e deve exigir seleção de fonte normativa e data de revisão.

Não foram alterados produtos, preços, estoque, disponibilidade, legislação, atendimento público ou integração com WhatsApp nesta investigação. Antes da implementação, é necessária a conferência da lista oficial vigente e a definição interna de quais produtos serão classificados como arma de fogo, munição, acessório ou outro item.

Fontes consultadas:

- Polícia Federal — definições e atos aplicáveis: `https://www.gov.br/pf/pt-br/assuntos/armas/duvidas-frequentes/onde-se-encontra-a-definicao-de-armas-de-uso-restrito-e-permitido`.
- Decreto nº 11.615/2023, arts. 11 a 14: `https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2023/decreto/d11615.htm`.
- Portaria Conjunta C Ex/DG-PF nº 3/2024, que altera os Anexos A e C das listagens: `https://www.in.gov.br/en/web/dou/-/portaria-conjunta-c-ex/dg-pf-n-3-de-29-de-agosto-de-2024-582340725`.

## 02/12/2026 — Primeira etapa da classificação legal no cadastro administrativo

Foi implementada a primeira etapa para registrar classificação legal validada sem inferência automática. O modelo `Produto` recebeu `classificacao_legal`, com os valores controlados `nao_classificado`, `permitido`, `restrito` e `proibido`, além de fonte normativa, referência/link oficial, data da revisão e observação da validação.

Produtos existentes e novos permanecem como `nao_classificado` por padrão; nenhum produto foi classificado automaticamente. Foi criada a migração reversível `20261202_classificacao_legal_produto.py`, com índice por classificação e valor padrão temporário para registros existentes.

A aba técnica do cadastro administrativo agora exibe um bloco de classificação legal validada com aviso explícito para não classificar apenas pelo texto do calibre. A classificação, fonte, referência, data e observação entram no histórico de alterações do produto. A duplicação de produto copia os dados de classificação para revisão antes do novo salvamento.

A listagem administrativa ganhou filtro por classificação legal e etiquetas somente para produtos classificados como permitido, restrito ou proibido. Foram adicionados testes para persistência da classificação, data/fonte, padrão não classificado e filtro administrativo.

Validações executadas: `py_compile` dos modelos, rotas, migração e testes; parsing AST dos arquivos Python; `git diff --check`; e verificação estrutural da migração e da revisão anterior, todos aprovados. A suíte pytest não pôde iniciar neste sandbox porque as dependências completas da aplicação não estão instaladas (`ModuleNotFoundError: No module named 'sqlalchemy'`). O executor pytest foi instalado apenas no ambiente do sandbox; nenhum arquivo de dependência do projeto foi alterado.

Não foram alterados preços, estoque, disponibilidade pública, classificação jurídica de produtos existentes ou integração com atendimento. A etapa de filtros públicos e regras versionadas por combinação técnica permanece separada para a próxima implementação.

## 02/12/2026 — Harmonização visual da página administrativa de produtos

A página `/produtos` foi ajustada visualmente para seguir o padrão compacto e harmonioso já utilizado em `/produtos/categorias`. A alteração ficou restrita à apresentação: foi criada uma camada visual escopada em `.produtos-page`, com tipografia menor, cabeçalho compacto com ícone, cards de resumo, painel de filtros com bordas suaves, tabela mais densa, ações menores e estados responsivos para telas estreitas.

Foram preservados os IDs, rotas, filtros, paginação, atualização AJAX, modal de visualização, exclusão, impressão, compartilhamento e demais ações existentes. Nenhum dado, regra de negócio, preço, estoque ou classificação legal foi alterado.

Validações: `git diff --check` aprovado e verificações estruturais do template Jinja aprovadas.


## 03/12/2026 — Diagnóstico e correções de performance da aplicação

### Evidências coletadas

Foi consultado o serviço Render `Loja-M4` (`srv-d8unjq8g4nts73835850`), conectado ao repositório `mauriciobtsso/precificador-m4`. O serviço está no plano Free, na região Oregon, com uma única instância e deploy automático pela branch `main`.

Nas métricas disponíveis das últimas 24 horas, a CPU permaneceu baixa, sem sinal de saturação. A memória variou aproximadamente de 365 MB para 409 MB. O Render não retornou séries de métricas HTTP nem logs de requisições para o período consultado, portanto não foi possível obter do painel o p95 da latência por rota. Os logs de aplicação retornaram apenas um aviso não relacionado à lentidão de páginas: uma chamada Groq usando o modelo inexistente `llama-3.1-8b-instant`.

A inspeção do código confirmou que o gargalo é predominantemente de acesso ao PostgreSQL remoto e quantidade/complexidade de consultas por requisição, não de CPU do Render. A configuração anterior não definia `pool_pre_ping`, reciclagem, timeout de aquisição, timeout de conexão ou limites explícitos do pool. A listagem administrativa fazia paginação e quatro consultas auxiliares a cada carregamento; a busca pública combinava vários `ILIKE '%termo%'` em produtos e tabelas relacionadas, embora somente parte dos campos tivesse índices trigram.

### Correções implementadas

- `app/config.py`: adicionado pool PostgreSQL ajustável por ambiente, com `pool_pre_ping=True`, `pool_recycle`, `pool_timeout`, `pool_size`, `max_overflow`, `pool_use_lifo` e `connect_timeout`. Os valores padrão são conservadores para o plano Free e podem ser ajustados pelas variáveis `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_RECYCLE`, `DB_POOL_TIMEOUT` e `DB_CONNECT_TIMEOUT`.
- `app/produtos/routes/main.py`: adicionados `joinedload` para categoria, marca, calibre e tipo na consulta paginada da listagem administrativa, evitando consultas N+1 quando esses relacionamentos são acessados durante os fluxos da página.
- `migrations/versions/20261203_indices_busca_catalogo.py`: criada migração reversível que garante `pg_trgm` e adiciona índices GIN trigram em descrição, tags, descrição comercial e nomes de categoria, marca e calibre, campos usados pela busca textual do catálogo.
- `app/__init__.py`: adicionada instrumentação de requisições lentas. Requisições acima de 1.500 ms geram log `[PERF]` com método, caminho, status e duração; o limite pode ser alterado por `M4_SLOW_REQUEST_MS`. Isso permite medir as rotas reais no Render após o deploy, já que as métricas HTTP históricas estavam indisponíveis.

Nenhuma regra comercial, filtro, ordenação, cálculo de preço ou contrato de API foi alterado.

### Validações

- Compilação Python dos arquivos alterados e da nova migração — aprovada.
- `git diff --check` — aprovado.
- A verificação dos nomes físicos das tabelas confirmou `produtos`, `categoria_produto`, `marca_produto` e `calibre_produto`.
- `pytest -q tests/test_catalogo_busca.py tests/test_produtos.py tests/test_promocoes.py tests/test_pagespeed_regressions.py` — **37 testes aprovados**.
- `pytest -q` — **148 testes aprovados**; permaneceu somente o aviso esperado do Flask-Limiter sobre armazenamento em memória no ambiente de teste.

### Limitações e próximos passos

O Render não disponibilizou métricas HTTP/logs de requisição no intervalo consultado e não há credencial do banco Aiven no Sandbox para executar `EXPLAIN (ANALYZE, BUFFERS)` em produção. A migração de índices deverá ser aplicada pelo deploy do Render; a eficácia pode ser confirmada posteriormente nos logs `[PERF]` e, idealmente, com `pg_stat_statements`/`EXPLAIN` no Aiven. O plano Free continua sujeito a cold starts e a uma única instância; aumentar o plano não substitui as otimizações de consulta.

## 03/12/2026 — Simulação concorrente e análise da migração GIN

### Simulação concorrente do pool

Foi executada uma carga local controlada com 16 workers e 80 requisições simultâneas para `/catalogo/?q=produto`, usando banco SQLite temporário apenas para exercitar o ciclo HTTP e a concorrência da aplicação. O resultado foi:

- 80 requisições concluídas;
- 80 respostas HTTP 200;
- 0 exceções;
- latência mínima: 22,76 ms;
- latência média: 154,91 ms;
- p95 local: 576,82 ms;
- máximo: 781,40 ms;
- tempo total de parede: 787,44 ms.

A configuração efetiva preparada para PostgreSQL também foi instanciada sem conexão externa e conferida: `pool_size=5`, `max_overflow=2`, `pool_timeout=15`, `pool_recycle=1800` e `pool_pre_ping=True`.

Essa simulação valida a ausência de falhas de concorrência no ciclo da aplicação e os parâmetros do engine, mas não substitui um teste contra o Aiven: o Sandbox não possui `DATABASE_URL` de produção e o SQLite não reproduz latência de rede, comportamento do pool PostgreSQL ou locks do banco remoto.

### Análise do impacto do GIN trigram

O Sandbox não possui acesso ao PostgreSQL Aiven e, portanto, não foi executado `EXPLAIN (ANALYZE, BUFFERS)` antes/depois. Também não foi inventado um percentual de ganho. O Render confirmou o serviço atualizado após o push, mas os logs disponíveis não registraram a execução detalhada do `db upgrade`; a aplicação aplica a migração no próximo start conforme o `CMD` do Docker.

A migração cobre os campos efetivamente usados por `_build_search_filter`: `produtos.descricao`, `produtos.tags_palavras_chave`, `produtos.descricao_comercial`, `categoria_produto.nome`, `marca_produto.nome` e `calibre_produto.nome`, além de garantir a extensão `pg_trgm`. A validação estrutural confirmou a presença dos seis campos na rota de busca e a criação da extensão na migração.

O ganho esperado ocorre nas condições `ILIKE '%texto%'` com termos de pelo menos três caracteres, especialmente quando o conjunto de produtos cresce. O índice GIN evita varredura completa para esses campos, mas o plano final depende da seletividade, estatísticas e combinação dos `OR`/`AND` e joins. Termos muito curtos, tabelas pequenas, padrões sem trigrama útil e consultas sem filtro textual podem continuar usando Seq Scan; o índice também aumenta espaço usado e custo de escrita/atualização.

Para medir em produção, após a confirmação da migração no Aiven, devem ser coletados os planos das buscas representativas com `EXPLAIN (ANALYZE, BUFFERS)`, comparando uma consulta com termo de 3+ caracteres e outra com múltiplos tokens. Também deve ser verificado se o plano mostra `Bitmap Index Scan`/`Bitmap Heap Scan` nos índices `*_trgm`, além de tempo total, buffers lidos e linhas filtradas.

### Resultado operacional

O serviço Render `Loja-M4` permanece no plano Free, com uma instância, e o deploy automático pela `main` está habilitado. A medição de produção deve ser repetida após o primeiro tráfego real, consultando os logs `[PERF]` adicionados na correção anterior.

## 03/12/2026 — Classificação manual das armas de fogo concluída

O usuário informou que concluiu a revisão manual dos produtos classificados como armas de fogo, atribuindo a cada item o status legal validado **Restrito** ou **Permitido**.

A classificação foi realizada no cadastro administrativo e deve ser tratada como dado revisado pela equipe, não como inferência automática pelo nome do calibre, tipo ou descrição do produto. Permanecem inalterados os produtos que não sejam armas de fogo, incluindo munições, acessórios e demais categorias, salvo classificação específica posteriormente validada.

A listagem administrativa já possui filtro e etiquetas para `permitido` e `restrito`. A próxima etapa técnica possível é disponibilizar esses filtros também no catálogo público, preservando a exibição somente dos produtos com classificação validada e mantendo `não classificado` sem selo jurídico.


## 03/12/2026 — Filtro público por classificação legal

### Solicitação e escopo

Disponibilizar no site público filtros para produtos classificados manualmente como **Permitido** ou **Restrito**, sem inferir classificação por calibre, nome, categoria ou descrição e sem alterar produtos não classificados, munições, acessórios ou demais itens.

### Implementação

- O catálogo público (`/catalogo/`) passou a aceitar `classificacao=permitido` ou `classificacao=restrito`.
- O filtro pode ser combinado com busca textual e calibre; produtos somente entram no resultado quando o valor persistido em `Produto.classificacao_legal` corresponde exatamente ao filtro validado.
- Valores inválidos ou não permitidos são ignorados, preservando a consulta sem filtro jurídico.
- O seletor de classificação legal, o estado selecionado, os parâmetros de busca e calibre e a paginação são preservados no HTML do catálogo.
- Os resultados filtrados exibem selo visual **Permitido** ou **Restrito**. Produtos `nao_classificado` não recebem selo.
- As páginas públicas de categoria da loja também aceitam o mesmo parâmetro e preservam a classificação ao aplicar preço, marca, calibre, ordenação e paginação. A chave de cache já baseada em `request.full_path` diferencia as combinações do novo filtro.
- As opções exibidas ao público são derivadas de `CLASSIFICACOES_LEGAIS`, mas a validação das rotas permite somente `permitido` e `restrito`; `proibido` e `nao_classificado` não são opções públicas.

### Testes e validações

- `pytest -q tests/test_catalogo_busca.py tests/test_pagespeed_regressions.py tests/test_loja_seo.py` — **45 testes aprovados**; permaneceu apenas o aviso conhecido do Flask-Limiter sobre armazenamento em memória nos testes.
- Os testes cobrem retorno exclusivo de Permitido, retorno exclusivo de Restrito, combinação do filtro legal com busca, rejeição de valor inválido como filtro e presença do seletor/estado selecionado no HTML.
- `python3 -m py_compile app/catalogo/routes.py app/loja/routes.py` — aprovado.
- `git diff --check` — aprovado após remoção de espaços finais do template.

### Limitações

A classificação continua sendo exclusivamente manual e revisada pela equipe. Esta alteração não classifica automaticamente nenhum produto e não substitui análise jurídica ou orientação das autoridades competentes.


## 03/12/2026 — Busca pública por classificação legal com variações de gênero

Foi implementada a interpretação semântica da busca pública do catálogo para reconhecer, sem alteração dos dados cadastrados, as variações `permitido`, `permitida`, `permitidos` e `permitidas` como a classificação validada `permitido`, e `restrito`, `restrita`, `restritos` e `restritas` como `restrito`. A expressão `calibre` e conectores como `ou` são tratados como termos estruturais quando aparecem junto de uma intenção jurídica, permitindo consultas como `pistola calibre permitido`, `pistola calibre permitida`, `pistola permitido`, `pistola permitida`, `revolver restrito` e `revolver restrita`.

A lógica foi centralizada em helper reutilizável pela página `/catalogo/` e pela API `/catalogo/api/buscar`. Os termos jurídicos são removidos somente da busca textual após a intenção inequívoca ser identificada, e o resultado é filtrado por igualdade em `Produto.classificacao_legal`. A busca textual também passou a considerar `TipoProduto.nome`, com equivalência de `revolver` para `revólver`, para localizar corretamente o tipo da arma. Filtros explícitos existentes (`classificacao=permitido` ou `classificacao=restrito`), filtro de calibre, paginação e sugestões foram preservados; quando há filtro explícito, ele prevalece sobre a intenção implícita da consulta.

A implementação não classifica produtos por nome, calibre, categoria, descrição ou tipo, não altera nenhum valor de `Produto.classificacao_legal` e continua excluindo produtos não classificados ou com classificação divergente quando a consulta jurídica é usada. Foram adicionados testes regressivos para gênero masculino/feminino, expressão `calibre`, revólver sem acento, exclusão de classificações divergentes e aplicação do filtro na API antes do limite de resultados.

Validações executadas: `python3 -m py_compile app/catalogo/routes.py tests/test_catalogo_busca.py` — aprovado; `git diff --check` — aprovado. A suíte `pytest -q tests/test_catalogo_busca.py` não pôde ser iniciada neste Sandbox porque o executável `pytest` não está instalado (`bash: pytest: command not found`); nenhuma dependência do projeto foi alterada.


## 03/12/2026 — Correção da busca principal da loja pública

Foi identificado que a implementação anterior atendia corretamente `/catalogo/`, mas o campo de busca do cabeçalho em `https://loja.m4tatica.com.br/` envia a consulta para a rota raiz `/`. Essa rota ainda utilizava o parser fuzzy antigo, que não reconhecia `permitida` como classificação `permitido` e não aplicava classificação legal à consulta. Por isso o catálogo podia funcionar enquanto a busca principal apresentava a frase de resultado sem retornar os itens esperados.

A rota raiz da loja e o endpoint `/api/buscar-fuzzy` passaram a reutilizar o parser semântico do catálogo. As variações masculinas, femininas e plurais de `permitido` e `restrito` são interpretadas como filtros exatos de `Produto.classificacao_legal`; a parte textual restante continua sendo pesquisada nos campos públicos, incluindo o tipo de produto. O filtro é aplicado no banco, antes da paginação ou do limite do autocomplete. O cache da página raiz recebeu nova versão para evitar servir respostas antigas da mesma URL.

A alteração não modifica a classificação dos produtos nem cria inferência jurídica. Foi adicionado teste regressivo para a busca raiz com `pistola permitida`, garantindo o retorno do produto permitido e a exclusão do produto restrito. Validações: `python3 -m py_compile app/loja/routes.py app/catalogo/routes.py tests/test_loja_seo.py tests/test_catalogo_busca.py` — aprovado; `git diff --check` — aprovado. A suíte pytest e a execução direta da aplicação não puderam ser realizadas neste Sandbox porque `pytest`/`SQLAlchemy` não estão instalados.


## 03/12/2026 — Ordenação da busca com filtro de classificação legal

A busca principal da loja pública passou a permitir ordenação por **Novidades**, **Menor Preço** e **Maior Preço** mesmo quando a consulta ativa contém classificação legal implícita, como `pistola permitida`, ou outros termos reconhecidos pelo parser. O filtro `Produto.classificacao_legal` continua sendo aplicado antes da ordenação, portanto produtos com classificação divergente não entram no resultado.

Foi adicionado o seletor `Ordenar por` à tela de resultados da busca principal (`/`). As opções preservam a consulta e a ordenação selecionada nos links de paginação. A ordenação padrão continua sendo por novidades; valores inválidos de `sort` também retornam ao padrão. O cache da página recebeu nova versão para evitar reaproveitamento de respostas antigas sem o seletor.

A ordenação já existente nas páginas de categoria continua preservando classificação, marca, calibre, faixa de preço e paginação. Foi adicionado teste regressivo para confirmar que `pistola permitida` ordenada por menor preço mantém somente produtos permitidos e altera a ordem corretamente.

Validações: `python3 -m py_compile app/loja/routes.py tests/test_loja_seo.py` — aprovado; `git diff --check` — aprovado. A suíte `pytest` não foi executada porque o executável não está instalado neste Sandbox.


## 09/12/2026 — Ícone oficial na extensão M4 Certidões

O repositório foi atualizado com `git pull --ff-only origin main`, trazendo o commit `b1976f2`, que inclui a última etapa da certidão da Polícia Civil e as atualizações da extensão para PC-PI.

A extensão `browser_extension/m4-certidoes` recebeu o ícone oficial da M4 Tática, derivado de `app/static/img/favicon-loja.png`. Foram gerados os tamanhos PNG de 16, 32, 48 e 128 pixels em `browser_extension/m4-certidoes/icons/`. O `manifest.json` passou a declarar esses arquivos tanto no nível da extensão quanto na ação do navegador, permitindo que o ícone apareça na barra, no gerenciador de extensões e nos atalhos compatíveis. O popup também exibe o ícone ao lado do título `M4 Certidões`.

A versão da extensão foi incrementada de `1.1.0` para `1.1.1`, e o README foi atualizado. Nenhuma regra de preenchimento de certidões, permissão, seletor de portal ou fluxo de segurança foi alterado.

Validações previstas: JSON do manifesto, dimensões e formatos dos quatro ícones, `git diff --check` e testes existentes da extensão com Node.js.

## 11/12/2026 — Gerador automático de SKU e Código Interno no cadastro de produtos

### Solicitação e escopo

Adicionar ao cadastro administrativo de produtos um local reservado para gerar automaticamente dois códigos: SKU de seis dígitos e Código Interno hexadecimal segmentado por pontos.

### Implementação

- Mantido `Produto.codigo` como identificador legado, usado por importações, vendas e integrações existentes; foram adicionados os campos independentes `sku` e `codigo_interno`.
- Criada a migração Alembic `20261211_codigos_produto`, com índices únicos e campos nullable para não quebrar produtos já cadastrados.
- Criado `app/produtos/codigos.py`, que gera SKU no formato `000000` a `999999` com zeros à esquerda e Código Interno no formato hexadecimal maiúsculo `1.3.3.3.3.3`, totalizando 16 dígitos hexadecimais. A unicidade é conferida antes da persistência.
- O formulário de produto recebeu os campos SKU e Código Interno e o botão **Gerar códigos automaticamente**. O botão consulta a rota autenticada `/produtos/gerar-codigos`, preenche a prévia no navegador e só persiste quando o usuário salva o produto.
- O backend valida novamente os formatos, gera os campos automaticamente quando o cadastro novo deixa algum deles vazio, preserva os códigos existentes na edição quando os inputs não são reenviados e registra alterações no histórico do produto.
- Códigos já informados manualmente continuam sendo aceitos quando respeitam os formatos; não há substituição automática sem ação explícita do usuário.

### Limitação documentada

Os exemplos do sistema externo não revelam a regra matemática que relaciona os códigos a produto, categoria ou outros dados. Portanto, esta implementação reproduz rigorosamente os formatos e a unicidade observados, usando geração criptograficamente segura, mas não afirma compatibilidade algorítmica com o sistema externo. Para reproduzir a mesma sequência/regra será necessário receber a especificação ou exemplos suficientes da fórmula original.

### Validações

- `python3 -m py_compile app/produtos/codigos.py app/produtos/models.py app/produtos/routes/main.py migrations/versions/20261211_codigos_produto.py tests/test_produtos.py` — aprovado.
- `git diff --check` — aprovado.
- Os testes específicos de produtos foram preparados em `tests/test_produtos.py`, cobrindo formato, endpoint, geração no cadastro e preservação na edição. A execução automatizada não foi possível neste ambiente porque o executável `pytest` não está instalado.

## 11/12/2026 — Correção do encadeamento da migração dos códigos de produto

O primeiro deploy do gerador de SKU falhou antes de aplicar a migração porque `20261211_codigos_produto` havia sido criado como uma ramificação paralela ao head mais recente `20261209_cliente_rg_data_emissao`. O Render registrou `Multiple head revisions are present for given argument 'head'` ao executar `flask db upgrade`.

A migração foi corrigida para ser descendente de `20261209_cliente_rg_data_emissao`, mantendo o merge anterior de declarações e inventário no histórico e deixando um único head Alembic. Nenhuma alteração de dados ou de regra dos códigos foi feita; a correção apenas permite que o deploy aplique as colunas `sku` e `codigo_interno` no PostgreSQL.


## 16/12/2026 — Atualização de dependências e plano de modernização web

### Preparação e arquivos conferidos

O repositório `mauriciobtsso/precificador-m4` foi clonado no workspace em `/home/ubuntu/precificador-m4`. Antes da atualização, foram conferidos o `requirements.txt`, este registro e o `Dockerfile`.

O `requirements.txt` original estava codificado em UTF-16 e continha versões fixadas. O arquivo foi convertido para texto ASCII/UTF-8 legível e suas dependências foram atualizadas em um ambiente virtual isolado com Python 3.12. A atualização foi feita sem alterar a lógica da aplicação.

### Dependências atualizadas

Foram atualizados os pacotes diretos e transitivos resolvidos pelo projeto, incluindo Flask, Werkzeug, SQLAlchemy, Alembic, Gunicorn, Pydantic, pandas, NumPy, Pillow, Playwright, bibliotecas Google, boto3, requests, pytest, Redis, RQ e demais dependências presentes no arquivo. O `tenacity` também foi atualizado depois da primeira resolução porque ainda havia uma versão mais nova disponível no índice.

O conjunto final foi congelado novamente no `requirements.txt`. A verificação posterior não apontou pacotes desatualizados no ambiente usado para a validação.

### Validações da atualização

- Compilação de todos os arquivos Python em `app`, `migrations` e `tests` — aprovada.
- `git diff --check` — aprovado.
- Suíte de testes — **155 aprovados, 2 falhas preexistentes de configuração de rota e 1 aviso**.
- O aviso é o já conhecido armazenamento em memória do Flask-Limiter durante testes.

As duas falhas ocorreram em `tests/test_loja_seo.py`, nos testes que chamam `/` esperando a vitrine pública. O fixture padrão usa `M4_AMBIENTE=ADMIN`; nesse modo, a rota `/` pertence ao painel administrativo e redireciona para `/dashboard`, enquanto a loja pública está em `/loja/`. A regra de produção não foi alterada. A correção recomendada é ajustar o fixture desses testes para `M4_AMBIENTE=LOJA_PUBLICA` ou usar `/loja/`, conforme o cenário que cada teste pretende validar.

### Referência analisada

Foi clonado e analisado o repositório [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance). A documentação pública do Chrome descreve o projeto como um conjunto de orientações sobre CSS, HTML, JavaScript, acessibilidade, Core Web Vitals, segurança, formulários e melhorias progressivas. A análise usou também a [documentação do Modern Web Guidance](https://developer.chrome.com/docs/modern-web-guidance) e os guias locais de design tokens, layout responsivo, formulários acessíveis, prioridade de imagens, diagnóstico de INP, modo escuro, cores e sub-recursos externos seguros.

O repositório foi comparado com a aplicação Flask/Jinja atual. Não foi recomendado migrar para SPA, trocar o Bootstrap de uma vez ou adotar um framework frontend novo. A aplicação é uma aplicação multipágina e pode receber melhorias de plataforma de forma gradual, preservando as rotas, os templates existentes e a degradação funcional em navegadores sem suporte às APIs mais novas.

### Evidências encontradas na aplicação

- O projeto usa Flask/Jinja, Bootstrap 5.3, jQuery, Select2, chamadas XHR e vários scripts inline.
- Foram encontrados **237 usos** combinados de padrões como `XMLHttpRequest`, `var`, `innerHTML`, handlers inline e dependências legadas nos templates e scripts.
- A aplicação já possui cabeçalhos de segurança com Flask-Talisman, política de referrer, CSP, HSTS, `Permissions-Policy` e proteção contra MIME sniffing.
- Há dependências externas sem SRI consistente, incluindo Bootstrap, jQuery, Select2, Font Awesome, Chart.js, Marked, Inputmask e outros recursos carregados de CDNs.
- As imagens de logo ainda não declaram dimensões intrínsecas em todos os templates. As fotos de produtos precisam de revisão sistemática para `loading`, dimensões e prioridade de carregamento.
- A identidade visual está distribuída em estilos inline e folhas diferentes. Os tokens mais claros são o dourado M4 `#c5a059`, o preto `#111111`, os grafites `#121212`/`#1e1e1e`, os neutros claros `#f8f9fa` e o laranja usado em módulos administrativos `#ff5e00`.
- O manifesto web ainda usa os valores genéricos `MyWebSite`, `MySite`, branco como `theme_color` e branco como `background_color`. Isso não representa completamente a marca M4 Tática.
- Existem templates antigos com sufixo `_old` e cópias versionadas na árvore. Eles não devem ser modernizados junto com telas ativas sem confirmar uso e cobertura.

### Regra visual obrigatória

Toda modernização deve preservar a identidade M4 Tática. Os tokens devem partir do dourado `#c5a059`, do preto/grafite e dos neutros já usados. Novas tonalidades devem ser derivadas por tokens e validadas por contraste, sem substituir o dourado por azul, roxo ou outra paleta genérica de biblioteca. O uso de `oklch`, `color-mix()` ou `light-dark()` fica restrito a aprimoramentos progressivos e deve manter fallback para os valores atuais.

Estados de sucesso, erro, alerta e classificação legal não podem depender somente de cor. Devem manter texto, ícone, rótulo ou outra indicação acessível. O dourado pode continuar como acento, mas textos pequenos sobre dourado precisam ser conferidos pela relação mínima de contraste.

### Plano de ação priorizado por menor impacto

A sequência abaixo começa por mudanças isoladas, reversíveis e de baixo risco. Cada etapa deve manter as rotas existentes, preservar a renderização server-side e incluir teste ou evidência de validação.

#### P0 — Corrigir a base de validação e documentar o baseline

1. Ajustar os testes de `tests/test_loja_seo.py` para declarar explicitamente o ambiente `LOJA_PUBLICA` quando a intenção for testar a raiz da vitrine. Manter testes separados para o comportamento administrativo de `/` redirecionando para `/dashboard`.
2. Registrar no CI a versão do Python, o modo `M4_AMBIENTE`, o navegador alvo e os comandos de compilação, testes e `git diff --check`.
3. Criar uma matriz mínima de páginas críticas: login, dashboard, cadastro de produto, catálogo, detalhe do produto, carrinho, checkout e loja pública.
4. Medir antes das mudanças o status HTTP, LCP, CLS, INP, tamanho das imagens e erros de console nas páginas da matriz.

Critério de saída: a suíte distinguirá claramente as duas aplicações hospedadas pelo mesmo código e o baseline poderá ser comparado após cada etapa.

#### P1 — Consolidar tokens visuais e metadados da marca

1. Criar uma folha de tokens compartilhada, com nomes como `--m4-gold`, `--m4-dark`, `--m4-surface`, `--m4-text`, `--m4-muted`, `--m4-border`, `--m4-success`, `--m4-warning` e `--m4-danger`.
2. Substituir gradualmente cores repetidas em templates ativos por tokens, sem alterar o valor visual da interface nesta etapa.
3. Atualizar `site.webmanifest` com nome, nome curto, `theme_color`, `background_color` e caminhos corretos dos ícones M4.
4. Adicionar `color-scheme` somente onde a tela já oferecer uma experiência coerente de tema. Não ativar modo claro/escuro global sem revisar contrastes e componentes.

Critério de saída: a aparência atual permanece equivalente, as cores ficam centralizadas e o manifesto deixa de usar valores genéricos.

#### P2 — Imagens estáveis e carregamento progressivo

1. Adicionar `width` e `height` ou `aspect-ratio` às imagens de logo, cards e detalhe para reduzir Cumulative Layout Shift.
2. Usar `loading="lazy"` nas imagens fora da primeira dobra e manter a imagem candidata a LCP sem lazy loading.
3. Definir `fetchpriority="high"` somente para a imagem principal realmente candidata a LCP; não aplicar prioridade alta em massa.
4. Manter WebP/PNG/JPEG como fallback e avaliar `picture`/AVIF somente depois de medir o custo e a compatibilidade.
5. Garantir texto alternativo útil para imagens de produto e `alt=""` para imagens puramente decorativas.

Critério de saída: nenhuma imagem crítica causa salto de layout e os ganhos são verificados pelo Lighthouse/PageSpeed e pela matriz de páginas.

#### P3 — Acessibilidade de formulários e componentes

1. Completar a associação `label`/`for`/`id` nos formulários ativos, priorizando login, clientes, produtos, pedidos e checkout.
2. Declarar `autocomplete`, `inputmode`, `type` e `enterkeyhint` adequados quando aplicável, sem usar `type="number"` para identificadores que podem ter zeros à esquerda.
3. Usar `:user-invalid` como aprimoramento visual após a interação e manter mensagens textuais associadas aos campos.
4. Revisar foco visível, teclado, ordem de tabulação, `aria-expanded`, `aria-controls`, nomes acessíveis e estados dos offcanvas/modais Bootstrap.
5. Substituir confirmações e modais customizados somente quando houver uma tela candidata; preferir `<dialog>`/Popover de forma progressiva, com fallback para o comportamento atual.

Critério de saída: os fluxos principais permanecem operáveis sem mouse e passam por auditoria automatizada e verificação manual de teclado/leitor de tela.

#### P4 — Segurança e dependências externas do frontend

1. Inventariar cada CDN usado nos templates ativos e eliminar duplicações de versões, como jQuery e Font Awesome carregados por caminhos diferentes.
2. Fixar URLs imutáveis e adicionar SRI `sha384`, `crossorigin="anonymous"` e `referrerpolicy` aos scripts e folhas externas compatíveis.
3. Preferir servir localmente os recursos estáveis e retirar dependências que não têm uso comprovado.
4. Revisar a CSP depois de remover scripts inline, mantendo a identidade visual e os fluxos de pagamento, WhatsApp, mapas, vídeos e editores que realmente dependem de origem externa.
5. Não aplicar SRI a URLs mutáveis sem primeiro fixar uma versão; validar o hash em build/release, nunca em runtime.

Critério de saída: recursos de terceiros são versionados, auditáveis e cobertos por uma CSP mais específica sem quebrar páginas públicas ou administrativas.

#### P5 — JavaScript moderno por módulo, sem reescrita ampla

1. Migrar primeiro chamadas `XMLHttpRequest` pequenas e isoladas para `fetch()` com `AbortController`, tratamento de erro e `response.ok`.
2. Trocar `var` por `const`/`let` apenas nos arquivos alterados e evitar uma conversão automática de toda a árvore.
3. Extrair scripts inline repetidos de templates para módulos ou arquivos estáticos com escopo por página.
4. Remover `innerHTML` quando houver dados não confiáveis. Preferir `textContent`, criação de nós ou sanitização explícita para conteúdo externo.
5. Para atualizações de tabela e busca, medir INP e evitar leitura de layout logo após mutações DOM. Agrupar leituras e escritas e usar `scheduler.yield()` somente como aprimoramento com fallback.

Critério de saída: cada migração tem teste de regressão, não altera contratos de endpoint e apresenta melhoria ou neutralidade mensurável no INP.

#### P6 — Navegação e performance da aplicação multipágina

1. Avaliar View Transitions somente entre páginas públicas estáveis e atrás de `@supports`/feature detection. Não usar em fluxos com estado sensível sem teste.
2. Avaliar `speculationrules` apenas para páginas públicas de leitura, com prefetch conservador e exclusão explícita de logout, carrinho, checkout, APIs e rotas que alteram estado.
3. Manter o server-side rendering como caminho principal. Não transformar a aplicação inteira em SPA.
4. Usar cache, compressão e pré-carregamento de forma orientada por métricas; não adicionar preload ou prerender a todos os links.
5. Instrumentar INP com uma solução de RUM ou, no mínimo, registrar interações lentas e rotas afetadas, respeitando privacidade e consentimento.

Critério de saída: as páginas públicas ficam mais rápidas sem prefetch indevido de operações sensíveis e sem aumento de consultas ou custo no Render.

#### P7 — Limpeza estrutural e governança contínua

1. Confirmar quais templates `_old`, cópias `.bak` e arquivos duplicados ainda são referenciados antes de removê-los.
2. Adicionar lint HTML/CSS/JavaScript apropriado ao escopo atual e checks para imagens sem dimensões, formulários sem labels e CDNs sem versão/SRI.
3. Adicionar uma etapa de revisão Modern Web Guidance ao desenvolvimento de novas telas e componentes.
4. Repetir a matriz de performance e acessibilidade em cada release visual.

Critério de saída: a modernização deixa de ser uma ação pontual e passa a ser uma verificação de cada alteração de frontend.

### Itens explicitamente fora da primeira etapa

Não faz parte da primeira etapa trocar Flask/Jinja por React, reescrever o CSS inteiro, remover Bootstrap/jQuery de uma vez, classificar produtos por inferência automática, alterar regras comerciais ou mudar a paleta de cores. Essas mudanças têm impacto alto e só devem ser avaliadas após métricas, testes e decisão de arquitetura.

### Fontes

- [Modern Web Guidance — documentação do Chrome](https://developer.chrome.com/docs/modern-web-guidance)
- [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance)
- [Modern Web Guidance — guia de cores](https://github.com/GoogleChrome/modern-web-guidance/blob/main/skills/modern-web-guidance/guides/visual-design/color.md)
- [Modern Web Guidance — modo escuro e `color-scheme`](https://github.com/GoogleChrome/modern-web-guidance/blob/main/skills/modern-web-guidance/guides/visual-design/dark-mode.md)
- [Modern Web Guidance — prioridade de imagens](https://github.com/GoogleChrome/modern-web-guidance/blob/main/skills/modern-web-guidance/guides/performance/optimize-image-priority.md)
- [Modern Web Guidance — causas de INP](https://github.com/GoogleChrome/modern-web-guidance/blob/main/skills/modern-web-guidance/guides/performance/identify-inp-causes.md)
- [Modern Web Guidance — sub-recursos externos seguros](https://github.com/GoogleChrome/modern-web-guidance/blob/main/skills/modern-web-guidance/guides/security/secure-external-subresources.md)


## 16/12/2026 — Correção P0: raiz administrativa e estabilidade dos testes da vitrine

- Confirmado o comportamento por ambiente: com `M4_AMBIENTE=ADMIN`, a rota `/` deve redirecionar para `/dashboard`; a vitrine pública permanece em `/loja/`.
- Atualizados os testes de SEO da loja para exercitar a URL pública correta (`/loja/`) e incluído o teste `test_admin_root_redirects_to_dashboard`, que verifica o status HTTP 302 e o destino `/dashboard`.
- Corrigidas as asserções de busca para refletirem o HTML real da vitrine: a classificação legal é validada pela inclusão do produto permitido, exclusão do produto restrito e preservação da ordenação por nome/preço, sem depender de texto existente apenas no template do catálogo administrativo.
- Isolada a sessão SQLAlchemy entre testes e recriada a sessão antes do teardown dos dados temporários, eliminando `StaleDataError`/`PendingRollbackError` causados por entidades obsoletas no identity map.
- Preservadas as rotas, a identidade visual e as paletas existentes; nenhuma alteração de regra comercial ou de apresentação foi introduzida.

### Validação

- `pytest -q tests/test_loja_seo.py`: **17 passed**, 1 warning esperado do armazenamento em memória do Flask-Limiter.
- `python3 -m py_compile $(find app migrations tests -type f -name '*.py' | sort)`: **sucesso**.
- `git diff --check`: **sucesso**.
- `pytest -q`: **158 passed**, 1 warning esperado do armazenamento em memória do Flask-Limiter.


## 16/12/2026 — Correção do build do Render após atualização de dependências

O primeiro deploy do commit `dae8ad1` falhou durante `pip install -r requirements.txt`. O log do Render identificou conflito entre `google-genai==3.10.0`, que exige `tenacity>=8.2.3,<9.2.0`, e `tenacity==9.2.1`, que havia sido fixado na atualização anterior.

A dependência foi ajustada para `tenacity==9.1.4`, versão disponível e compatível com o requisito do `google-genai`. A resolução completa do `requirements.txt` foi validada localmente com `pip install --dry-run --ignore-installed -r requirements.txt`, sem conflito.


## 16/12/2026 — Correção de inicialização do PostgreSQL no Render

Após a correção do conflito de `tenacity`, o build foi concluído, mas a atualização do serviço falhou na inicialização com `ModuleNotFoundError: No module named 'psycopg'`. O SQLAlchemy 2.1 seleciona o driver `psycopg` para a URL PostgreSQL do Render, enquanto o arquivo instalava apenas `psycopg2-binary`.

Foi adicionada a dependência `psycopg[binary]==3.2.13`, mantendo `psycopg2-binary` por compatibilidade com os usos existentes. A resolução completa das dependências foi validada com `pip install --dry-run`, e o módulo foi importado com sucesso no ambiente local.


## 16/12/2026 — Fase P1, primeira entrega: tokens visuais e manifesto da loja

Com o deploy estabilizado, foi iniciada a fase P1 do plano Modern Web Guidance. Foi criada a folha compartilhada `app/static/css/m4-tokens.css`, centralizando tokens derivados da identidade existente: dourado `#c5a059`, preto, superfícies claras, textos, bordas, estados e laranja administrativo. Aliases compatíveis com a loja foram mantidos para evitar alteração visual nesta primeira etapa.

O `site.webmanifest` deixou de usar os valores genéricos `MyWebSite`/`MySite` e branco. Agora identifica a M4 Tática, usa `theme_color` `#111111`, fundo `#f8f9fa`, ícones referenciados por caminhos relativos válidos e escopo público `/loja/`. O layout da loja passou a declarar o manifesto e a folha de tokens compartilhados.

Foi incluído teste regressivo para validar o manifesto, o escopo público e a presença da referência no layout. A aparência atual foi preservada; esta entrega não ativa modo escuro global nem altera regras de negócio.

Validações: `pytest -q tests/test_pagespeed_regressions.py tests/test_loja_seo.py` — **42 passed**, 1 aviso esperado do Flask-Limiter; compilação e suíte completa serão executadas antes da publicação.

Validação final da entrega P1: `python3 -m py_compile $(find app migrations tests -type f -name '*.py' | sort)` — aprovada; `git diff --check` — aprovado; `pytest -q` — **159 passed**, 1 aviso esperado do Flask-Limiter.


## 16/12/2026 — Fase P2, primeira entrega: imagens estáveis no detalhe de produto

Foi iniciada a fase P2 com uma alteração de baixo risco no detalhe público de produto. As miniaturas da galeria agora declaram `width="160"` e `height="120"`, as prévias de vídeos do YouTube declaram `480x360` e o primeiro frame do tour 360 declara `800x600`. As imagens não críticas continuam com `loading="lazy"` e `decoding="async"`; a imagem principal mantém `loading="eager"` e `fetchpriority="high"` por ser candidata a LCP.

A entrega reduz a possibilidade de Cumulative Layout Shift sem alterar URLs, proporções visuais, fallback de imagens ou comportamento da galeria. Foi adicionada cobertura regressiva para os atributos de dimensão e carregamento.

Validações: testes direcionados de frontend/loja — **42 passed**, 1 aviso esperado; suíte completa — **159 passed**, 1 aviso esperado; compilação Python — aprovada; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, primeira entrega: associações de campos no cadastro de produtos

Foi iniciada a fase P3 pelo fluxo administrativo de produtos, priorizando uma mudança de baixo risco e sem alteração visual. No formulário geral, os rótulos de código, SKU, nome, classificações, munição e descrição agora possuem `for` correspondente aos respectivos `id`; a descrição também recebeu um identificador explícito. Os campos de código e nome usam `autocomplete="off"`, sem converter identificadores para `type="number"` nem alterar os nomes enviados ao backend.

No parcial de e-commerce, foram associados os rótulos dos checkboxes de publicação, destaque, lançamento e documentação, além dos campos de SEO, peso, dimensões, nome comercial, slug, resumo e ficha técnica. Os checkboxes que não possuíam identificador passaram a ter `id` estável, preservando os valores e contratos do formulário.

Foram adicionados testes regressivos para verificar as associações `label`/`for`/`id` e a presença de `autocomplete`/`inputmode` nos campos prioritários. A identidade visual, a paleta M4 Tática e a lógica de persistência permaneceram inalteradas.

Validações parciais: testes direcionados de acessibilidade dos formulários — **2 passed**; `git diff --check` — aprovado após remoção de espaços finais. A suíte completa e a publicação serão executadas após a conclusão desta entrega incremental.


## 16/12/2026 — Fase P3, segunda entrega: formulário de preços

No parcial de preços do cadastro de produtos, os rótulos de promoção, custos, impostos e valores calculados foram associados aos `id` reais dos respectivos controles. Também foram corrigidas três associações que apontavam para nomes de campos em vez dos identificadores HTML efetivamente renderizados (`in_promo_preco`, `in_promo_inicio` e `in_promo_fim`).

Nenhum `name`, regra de cálculo, tipo numérico ou contrato de persistência foi alterado. Foi adicionado teste regressivo para garantir a presença das associações `label`/`for`/`id` em todos os campos prioritários do parcial.

Validação isolada: `pytest -q tests/test_pagespeed_regressions.py -k 'product_prices_form'` — **1 passed**; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, terceira entrega: formulário técnico de produtos

No parcial técnico, os rótulos de especificações, dados balísticos, documentação e classificação legal foram associados aos identificadores reais dos controles. Os campos dinâmicos de ficha técnica, que não possuem labels visuais próprios, receberam nomes acessíveis via `aria-label`, incluindo o botão de remoção de cada especificação.

A alteração preserva os nomes dos campos, valores, serialização JavaScript e regras de classificação legal. Não foram alterados tipos de identificadores nem a aparência dos componentes. Foi adicionado teste regressivo para as associações `label`/`for`/`id` e para os nomes acessíveis dos controles dinâmicos.

Validação isolada: `pytest -q tests/test_pagespeed_regressions.py -k 'product_technical_form'` — **1 passed**; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, quarta entrega: autenticação e login

Os formulários de autenticação administrativa, recuperação de senha e login público da loja passaram a ter labels associados aos campos por `for`/`id`. Foram adicionados `autocomplete="username"`, `autocomplete="current-password"` ou `autocomplete="email"` conforme o campo, além de `inputmode="email"` no e-mail da loja e `enterkeyhint` para orientar o teclado móvel.

Os nomes dos campos, rotas, tokens CSRF e contratos de autenticação foram preservados. A aparência visual não foi alterada; no login administrativo, os labels foram mantidos visualmente ocultos para preservar o layout existente. Foi adicionado teste regressivo cobrindo os três formulários.

Validação isolada: `pytest -q tests/test_pagespeed_regressions.py -k 'authentication_forms'` — **1 passed**; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, quinta entrega: formulário de clientes

No formulário principal de novo cliente, foram preservadas as associações de labels já existentes e adicionados atributos semânticos de preenchimento e teclado. Documento e CEP mantêm `type="text"`, com `inputmode="numeric"` para preservar máscaras e zeros à esquerda; nome, endereço, e-mail e contatos receberam tokens `autocomplete` adequados. Telefone e celular passaram a usar `type="tel"` e `inputmode="tel"`, sem alterar os nomes enviados ao backend.

A aparência, as máscaras JavaScript e o contrato de criação de clientes permaneceram inalterados. Foi adicionado teste regressivo para os campos principais, labels e atributos semânticos.

Validações: `pytest -q tests/test_pagespeed_regressions.py -k 'new_customer_form'` — **1 passed**; `pytest -q tests/test_clientes.py` — **4 passed**, 1 aviso esperado; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, sexta entrega: documentos e detalhe do cliente

Os formulários de documentos foram revisados nos fluxos de edição, CNH, CR e RG. Os campos de pré-visualização agora possuem labels associados aos IDs, os uploads receberam rótulos próprios e os campos de CPF preservam `type="text"` com `inputmode="numeric"`. No detalhe do cliente, os campos de liberação e troca de acesso receberam labels, IDs estáveis, `autocomplete="email"`/`autocomplete="new-password"` e orientação de teclado.

Também foram adicionados rótulos acessíveis aos botões de fechamento dos modais alterados quando aplicável. Nomes de campos, endpoints, uploads, serialização OCR e contratos existentes foram preservados. Foi adicionado teste regressivo cobrindo os documentos e os modais de acesso.

Validação isolada: `pytest -q tests/test_pagespeed_regressions.py -k 'customer_documents_and_detail'` — **1 passed**; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, sétima entrega: formulários e filtros de pedidos

No formulário administrativo de pedidos, o campo de status inicial recebeu um `id` e label correspondentes. Os campos repetíveis de itens passaram a ter nomes acessíveis por `aria-label` para código, descrição, quantidade, valor unitário e total; o valor unitário também declara `inputmode="decimal"`. O botão de remoção recebeu nome acessível tanto nas linhas renderizadas quanto nas linhas criadas dinamicamente por JavaScript.

No painel administrativo de pedidos da loja, o filtro de status passou a ter associação explícita entre label e select. Nomes de campos, valores monetários, rotas e lógica de descontos foram preservados. Foram adicionados testes regressivos específicos para o formulário e o filtro.

Validações: `pytest -q tests/test_pedidos_ui.py` — **6 passed**; teste do filtro de pedidos — **1 passed**; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, oitava entrega: formulário de checkout

No checkout, os campos de identificação e entrega receberam IDs e labels associados, além de `autocomplete` e `inputmode` adequados para nome, e-mail, documento, telefone, CEP e endereço. Documento e CEP continuam como texto para preservar máscaras e zeros à esquerda; telefone passou a declarar `type="tel"` sem alterar o nome enviado ao backend.

As opções de frete receberam um nome de grupo acessível, o botão de busca de CEP ganhou rótulo explícito e as abas de pagamento passaram a declarar `role="tab"`, `aria-controls` e `aria-selected`. A lógica de PIX, frete, CSRF, payload JSON e pagamento permaneceu inalterada. Foi adicionado teste regressivo para os controles e estados principais.

Validações parciais: teste específico de checkout — **1 passed**; `pytest -q tests/test_checkout_pix.py` — **13 passed**, 1 aviso esperado; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, nona entrega: foco e estados ARIA nos componentes Bootstrap

Foi iniciada a revisão de componentes interativos pela loja pública. O botão do menu mobile passou a declarar `aria-controls` para o colapso de navegação. O modal de documentos da conta recebeu `aria-labelledby`, o botão que o abre declara `aria-controls` e as abas de documento pessoal/CRAF passaram a expor `aria-controls`, `aria-selected`, `aria-labelledby` e painéis focáveis com `tabindex="0"`.

A alteração preserva o comportamento Bootstrap, os destinos dos componentes e a aparência existente. Foi adicionado teste regressivo estático para verificar os relacionamentos entre gatilhos, modais, abas e painéis. A revisão de componentes administrativos será feita em uma unidade posterior.

Validação isolada: `pytest -q tests/test_pagespeed_regressions.py -k 'store_bootstrap_components'` — **1 passed**; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, décima entrega: componentes ARIA administrativos

O painel administrativo recebeu uma revisão incremental dos controles interativos. O botão de alternância de tema e o menu do usuário no dashboard passaram a expor nomes, estados e relacionamentos ARIA explícitos. Os botões de fechamento dos alertas no layout administrativo e na tela de integrações agora possuem `aria-label="Fechar aviso"`.

Os botões que alternam a visibilidade de tokens e chaves de integração também receberam nomes acessíveis específicos, mantendo `type="button"`, os handlers existentes e o comportamento visual. Não foram alteradas rotas, nomes enviados por formulários, regras de negócio ou paleta M4 Tática. Foi adicionado teste regressivo estático para os estados e relacionamentos administrativos.

Validações: `pytest -q tests/test_pagespeed_regressions.py -k 'admin or dashboard or bootstrap'` — **4 passed**; `pytest -q tests/test_pagespeed_regressions.py` — **36 passed**, 1 aviso esperado do Flask-Limiter; compilação Python — aprovada; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, décima primeira entrega: modais e alertas da conta pública

Nos componentes interativos da área pública da conta, os alertas e botões de fechamento de documentos e endereços passaram a usar nomes acessíveis em português (`Fechar aviso` e `Fechar`). O modal de novo endereço passou a declarar `aria-labelledby` para seu título, enquanto o gatilho recebeu `type="button"` e `aria-controls` explícito.

A alteração mantém o comportamento Bootstrap, as rotas, os campos enviados, a busca de CEP e a identidade visual existentes. Foi ampliado o teste regressivo dos componentes Bootstrap públicos para cobrir os relacionamentos do modal e os nomes acessíveis dos fechamentos.

Validações: `pytest -q tests/test_pagespeed_regressions.py -k 'store_bootstrap or customer_documents'` — **2 passed**; `pytest -q tests/test_pagespeed_regressions.py` — **36 passed**, 1 aviso esperado do Flask-Limiter; compilação Python — aprovada; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, décima segunda entrega: modal público de parcelamento

No detalhe público de produto, o gatilho “Ver todas as formas de parcelamento” passou a declarar `type="button"` e `aria-controls="modalParcelas"`. O modal recebeu `aria-labelledby="modalParcelasLabel"`, e seu título passou a ter o identificador correspondente.

A alteração mantém o fluxo Bootstrap, o cálculo e a apresentação das opções de pagamento, sem modificar regras financeiras, rotas ou identidade visual. Foi adicionado teste regressivo para garantir os relacionamentos entre gatilho, modal e título.

Validações: `pytest -q tests/test_pagespeed_regressions.py -k 'installment_modal'` — **1 passed**; `pytest -q tests/test_pagespeed_regressions.py` — **37 passed**, 1 aviso esperado do Flask-Limiter; compilação Python — aprovada; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, décima terceira entrega: alertas administrativos e tema mobile

O alerta fechável do layout administrativo principal passou a ter `aria-label="Fechar aviso"`. O botão de alternância de tema exibido no dashboard mobile recebeu `type="button"` e `aria-label="Alternar tema"`, alinhando seus estados semânticos ao controle equivalente para desktop.

A alteração não modifica a lógica de tema, o comportamento dos alertas, a aparência ou os contratos da aplicação. O teste regressivo administrativo foi ampliado para cobrir os dois controles móveis e o alerta principal.

Validações: `pytest -q tests/test_pagespeed_regressions.py -k 'admin or dashboard'` — **3 passed**; `pytest -q tests/test_pagespeed_regressions.py` — **37 passed**, 1 aviso esperado do Flask-Limiter; compilação Python — aprovada; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, décima quarta entrega: dropdowns da conta pública

Os menus de ações com três pontos na área pública de documentos, armas/CRAF e endereços passaram a ter botões com `type="button"`, nomes acessíveis, `aria-expanded="false"` e `aria-controls`. Cada menu recebeu `id` próprio e `aria-labelledby` apontando para seu gatilho, preservando os itens de visualização, remoção e exclusão existentes.

A alteração mantém o comportamento do Bootstrap, as rotas, as confirmações, os formulários e a identidade visual. O teste regressivo dos componentes Bootstrap públicos foi ampliado para garantir os relacionamentos dos três tipos de dropdown.

Validações: `pytest -q tests/test_pagespeed_regressions.py -k 'store_bootstrap'` — **1 passed**; `pytest -q tests/test_pagespeed_regressions.py` — **37 passed**, 1 aviso esperado do Flask-Limiter; compilação Python — aprovada; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, décima quinta entrega: botões de ação com ícones

Os botões de atualização da timeline do dashboard e das notificações passaram a declarar `type="button"` e nomes acessíveis. A ação dinâmica de marcar notificações como lidas recebeu `aria-label` e o ícone de confirmação foi marcado como decorativo. O botão de cópia do resumo de parcelamento recebeu nome acessível e tipo explícito.

A alteração preserva os IDs, handlers JavaScript, textos visuais, payloads e fluxos existentes. Foi criado teste regressivo estático para os controles de atualização, cópia e marcação dinâmica.

Validações: `pytest -q tests/test_pagespeed_regressions.py -k 'icon_action'` — **1 passed**; `pytest -q tests/test_pagespeed_regressions.py` — **38 passed**, 1 aviso esperado do Flask-Limiter; compilação Python — aprovada; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, décima sexta entrega: ações do comparador

No comparador público de produtos, o botão de geração da análise recebeu `type="button"` e nome acessível. Os botões dinâmicos de remoção passaram a declarar `type="button"`, nomear o produto removido e ocultar o símbolo visual de remoção do leitor de tela.

A alteração preserva a seleção, a função `remover`, a geração da análise e a aparência existente. Foi adicionado teste regressivo estático para os controles do comparador.

Validações: teste do comparador e ações — **2 passed**; `pytest -q tests/test_pagespeed_regressions.py` — **39 passed**, 1 aviso esperado do Flask-Limiter; compilação Python — aprovada; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, décima sétima entrega: filtros de notificações

Os filtros ativos do painel de notificações passaram a ter labels visualmente ocultos associados por `for`/`id` para tipo, nível, status e busca. O campo textual também recebeu `autocomplete="off"`, preservando o layout, os nomes enviados, o filtro JavaScript e os valores existentes.

Foi adicionado teste regressivo para garantir as associações dos quatro controles.

Validações: `pytest -q tests/test_pagespeed_regressions.py -k 'notification_filters'` — **1 passed**; `pytest -q tests/test_pagespeed_regressions.py` — **40 passed**, 1 aviso esperado do Flask-Limiter; compilação Python — aprovada; `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, décima oitava entrega: configurações, integrações e fluxos complementares

Foi concluída a revisão de acessibilidade dos controles administrativos e públicos que estavam pendentes na sequência do redesign.

- Em `app/templates/configuracoes.html`, os campos de ativação do PIX, percentual de débito e mensagem do WhatsApp receberam `id` estável, labels associados por `for` e descrições por `aria-describedby`. Os três botões de salvamento passaram a declarar `type="submit"`; os ícones decorativos receberam `aria-hidden="true"`.
- Em `app/loja_admin/templates/loja_admin/integracoes.html`, foram associados labels e identificadores aos campos de sandbox, chave PIX, beneficiário, cidade, host, porta, usuário e remetente SMTP e número de WhatsApp. Todos os `name` e chaves de configuração foram preservados.
- Em `app/carrinho/templates/carrinho/index.html`, os botões de remoção, decremento e incremento passaram a ter tipo explícito e nomes acessíveis específicos por produto; a quantidade passou a ser identificada para tecnologia assistiva; o CEP recebeu label associado e a remoção do frete recebeu nome acessível.
- Em `app/loja/templates/loja/auth/cadastro.html`, os campos receberam labels associados e `autocomplete` já existente foi preservado; o CPF e a confirmação de senha passaram a referenciar mensagens de ajuda/validação; alertas receberam fechamento acessível e o ícone decorativo foi ocultado.
- Nas telas de impressão de pedidos (`etiqueta.html` e `imprimir.html`), os botões de imprimir e fechar passaram a declarar `type="button"` e nomes acessíveis.

A revisão foi sem alteração de rotas, handlers, payloads ou contrato de configuração. O botão de impressão do resumo do carrinho e o botão de cópia do sucesso já estavam com `type="button"`; os demais controles auditados já possuíam tipo explícito ou nome visível/ARIA adequado.

### Validações

- Dependências de `requirements.txt` instaladas com sucesso.
- Parsing Jinja dos templates alterados — aprovado.
- `git diff --check` — aprovado.
- `pytest -q tests/test_pagespeed_regressions.py` — **40 testes aprovados**, com o aviso esperado do Flask-Limiter sobre armazenamento em memória.
- `pytest -q` — **175 testes aprovados**, com o mesmo aviso não bloqueante.

A fase P4 — inventário de CDNs, versões duplicadas, URLs externas, SRI e CSP — permanece fora desta etapa e não foi iniciada.


## 16/12/2026 — Fase P3, décima nona entrega: refinamento do comparador e filtros de notificações

Foi realizada uma segunda auditoria nos itens do comparador e dos filtros de notificações, preservando as correções já registradas e acrescentando apenas os pontos residuais identificados.

No comparador (`app/loja/templates/loja/comparador.html`), o campo de busca recebeu label explícito, `aria-describedby`, `aria-controls` e atualização de `aria-expanded` conforme o dropdown abre e fecha. Os resultados dinâmicos passaram a usar `role="option"`, foco por teclado e ativação por Enter ou Espaço, sem alterar o endpoint ou o fluxo de seleção. O estado de carregamento e a mensagem de nenhum resultado passaram a ser anunciados; os botões de remoção continuam com `type="button"`, nome específico do produto e o símbolo `×` decorativo.

Nos filtros de notificações (`app/templates/notificacoes_v2.html`), os quatro campos passaram a referenciar uma orientação comum por `aria-describedby`. A tabela e os estados de carregamento/vazio passaram a expor `aria-busy` e regiões de status, e o ícone inserido após marcar uma notificação como lida permanece decorativo. O rótulo existente da ação dinâmica foi preservado para manter o contrato de regressão já coberto.

### Validações

- `node --check` dos scripts extraídos dos templates — aprovado.
- `git diff --check` — aprovado.
- `pytest -q tests/test_pagespeed_regressions.py tests/test_comparador_helpers.py` — **44 testes aprovados**, com o aviso esperado do Flask-Limiter.


## 16/12/2026 — Fase P3, vigésima entrega: configurações administrativas ativas e select de PIX

Na revisão do item 3 foi identificado que `app/templates/configuracoes.html` já possuía as associações acessíveis, mas a rota ativa `/admin/configuracoes` renderiza `app/admin/templates/admin/configuracoes.html`. Esse template ainda mantinha o select de PIX sem `id`/`for`, os campos de débito e mensagem sem associações explícitas e os botões de salvamento sem `type="submit"`.

O template ativo foi corrigido com labels, IDs e `aria-describedby` para o select de PIX, percentual de débito e textarea da mensagem. Os três botões de salvamento agora declaram `type="submit"`; ícones decorativos foram ocultados e as ações genéricas de editar/excluir receberam nomes acessíveis. Os nomes `chave` e `valor`, as rotas administrativas e o contrato de persistência foram preservados.

Foi adicionado teste regressivo específico para o template ativo e para o select de PIX.

### Validações

- Parsing Jinja do template ativo — aprovado.
- `pytest -q tests/test_pagespeed_regressions.py` — **41 testes aprovados**, com o aviso esperado do Flask-Limiter.
- `git diff --check` — aprovado.


## 16/12/2026 — Fase P3, vigésima primeira entrega: campos administrativos de integrações

Foi concluída a revisão de acessibilidade dos campos de integrações em `app/loja_admin/templates/loja_admin/integracoes.html`. Os campos de sandbox do Melhor Envio e Pagar.me, chave PIX, beneficiário, cidade, host, porta, usuário e remetente SMTP e número de WhatsApp permanecem com os mesmos `name` e contrato de configuração, agora com associações explícitas entre `label for` e `id`.

A auditoria também identificou e corrigiu labels pendentes nos campos de token do Melhor Envio, chave secreta do Pagar.me, senha SMTP e chave da Brevo. Os tokens receberam `autocomplete="off"` quando aplicável, e os ícones dos botões de mostrar/ocultar segredo foram marcados como decorativos. Não foram alterados endpoints, chaves persistidas, handlers de teste ou payloads.

Foi adicionado teste regressivo para verificar os campos candidatos, suas associações e a preservação dos nomes de configuração.

### Validações

- Parsing Jinja do template de integrações — aprovado.
- `pytest -q tests/test_pagespeed_regressions.py` — **42 testes aprovados**, com o aviso esperado do Flask-Limiter.
- `git diff --check` — aprovado.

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

## 16/12/2026 — Fase P4, primeira entrega: inventário inicial e remoção de CDN duplicado

Foi iniciado o inventário da Fase P4, cobrindo CDNs, versões de bibliotecas, recursos externos, correspondentes locais e a CSP atual. O levantamento identificou que a aplicação possui assets locais de Bootstrap, Bootstrap Icons, Font Awesome, CKEditor, Summernote e fontes, enquanto ainda existem dependências externas em templates ativos para jQuery, Bootstrap, Select2, Chart.js, Marked, IMask, imagens de bandeiras de pagamento, Google Tag Manager e APIs de CEP.

Também foram separados do inventário ativo os templates históricos, backups, arquivos vendor e URLs de conteúdo/documentação, evitando tratar referências arquivadas ou dados de usuário como dependências executáveis. A CSP atual permanece ampla, com origens HTTPS genéricas e `'unsafe-inline'`, e será refinada somente após mapear os scripts inline e origens efetivamente necessárias.

Como primeira correção segura, `app/templates/parcelamento_index.html` deixou de recarregar jQuery 3.6.4 e Select2 4.1.0 via cdnjs. A tela já herda `app/templates/base.html`, que carrega jQuery 3.6.0, Select2 4.1.0 e o tema Bootstrap 5 correspondente. O fluxo de seleção e o contrato JavaScript foram preservados, eliminando carregamentos redundantes e a divergência de versões.

Foi adicionado teste regressivo para garantir que a tela continue dependendo somente dos assets já fornecidos pelo template base.

### Validações

- `git diff --check` — aprovado.
- `pytest -q tests/test_pagespeed_regressions.py` — **45 testes aprovados**, com o aviso esperado do Flask-Limiter.

## 16/12/2026 — Fase P4, segundo bloco: consolidação de assets administrativos locais

Os templates administrativos base (`app/templates/base.html` e `app/templates/base_auth.html`) deixaram de carregar Bootstrap e Font Awesome por CDN. As referências passaram a usar os arquivos locais versionados em `app/static/vendor/bootstrap` e `app/static/vendor/fontawesome`, incluindo o bundle JavaScript do Bootstrap no template base principal.

A alteração reduz dependência de rede, evita divergência entre o asset testado no repositório e o asset entregue ao navegador e mantém jQuery, Select2 e jquery.mask externos nesta etapa, pois não há equivalentes locais completos correspondentes a todos os usos ativos. O template histórico `base - 13102025 0945.html` não foi tratado como ativo.

Foi adicionado teste regressivo para garantir que os templates base administrativos usem os caminhos locais e não reintroduzam os CDNs de Bootstrap e Font Awesome.

### Validações

- `git diff --check` — aprovado.
- `pytest -q tests/test_pagespeed_regressions.py` — **46 testes aprovados**, com o aviso esperado do Flask-Limiter.

## 16/12/2026 — Fase P4, terceiro bloco: assets locais na impressão de vendas

O template ativo `app/vendas/templates/vendas/print_documento.html` deixou de carregar Bootstrap 5.3.0 e Font Awesome 6.0 por CDN. As referências foram substituídas pelos assets locais já versionados em `app/static/vendor/bootstrap` e `app/static/vendor/fontawesome`, mantendo o layout, as classes de impressão e o fluxo de visualização/impressão existentes.

O ícone de impressão também foi marcado como decorativo (`aria-hidden="true"`), pois o botão já possui texto visível. Nenhuma rota, payload ou contrato de vendas foi alterado.

Foi adicionado teste regressivo para impedir o retorno dos CDNs externos nesse template e confirmar os caminhos locais.

### Validações

- `git diff --check` — aprovado.
- `pytest -q tests/test_pagespeed_regressions.py` — **47 testes aprovados**, com o aviso esperado do Flask-Limiter.

## 16/12/2026 — Fase P4, quarto bloco: versionamento fixo e SRI nos JavaScripts externos

O inventário dos templates ativos confirmou que não existem cópias locais compatíveis de Chart.js, Marked ou IMask. Para evitar URLs flutuantes e alterações silenciosas de dependências, os carregamentos foram consolidados com versões explícitas e SRI:

- Chart.js `4.4.7` em `app/templates/dashboard.html` e `app/templates/dashboard_v2.html`;
- Marked `12.0.2` em `app/loja/templates/loja/comparador.html`;
- IMask `7.6.1` em `app/templates/pedidos/novo.html` e `app/carrinho/templates/carrinho/checkout.html`.

Os hashes `sha384` foram calculados sobre os arquivos efetivamente retornados pelo CDN, e os scripts receberam `crossorigin="anonymous"`. A troca de CDN do IMask de unpkg para jsDelivr mantém a mesma biblioteca e o mesmo global `IMask`; não foram alterados handlers, máscaras, payloads ou contratos das telas.

Foi adicionado teste regressivo para exigir URL versionada, integridade SRI e `crossorigin` nos cinco carregamentos.

### Validações

- `git diff --check` — aprovado.
- `pytest -q tests/test_pagespeed_regressions.py` — **48 testes aprovados**, com o aviso esperado do Flask-Limiter.

## 16/12/2026 — Fase P4, quinto bloco: dependências restantes, ícones locais e CSP explícita

Foi concluída a revisão dos carregamentos externos restantes nos templates ativos.

- jQuery `3.6.0` recebeu SRI no `app/templates/base.html` e em `app/loja_admin/templates/loja_admin/base_admin.html`;
- Select2 `4.1.0-rc.0`, o tema `select2-bootstrap-5-theme 1.3.0` e `jquery.mask 1.14.16` receberam SRI no template base administrativo;
- as imagens de pagamento Visa, Mastercard e Pix, antes servidas pelo Icons8, foram baixadas e incorporadas em `app/static/img/payment`, com referências locais no template base da loja;
- o carregamento dinâmico do Google Tag Manager foi mantido, pois é uma integração funcional de analytics e não um asset estático que possa receber SRI sem alterar o mecanismo de carregamento.

A CSP foi refinada progressivamente: `script-src` agora lista apenas `'self'`, scripts inline legados e as origens efetivamente utilizadas por jQuery, jsDelivr, cdnjs e Google Tag Manager; `style-src` deixou de aceitar HTTPS genérico e mantém somente `'self'`, estilos inline legados e jsDelivr. As diretivas de imagens e conexões continuam permitindo HTTPS por causa de imagens de produtos/banners, APIs e integrações externas configuráveis.

Foram adicionados testes regressivos para exigir SRI nas dependências, impedir o retorno do Icons8 no template ativo e confirmar as origens explícitas da CSP.

### Validações

- `git diff --check` — aprovado.
- `pytest -q tests/test_pagespeed_regressions.py` — **50 testes aprovados**, com o aviso esperado do Flask-Limiter.

## 16/12/2026 — Fase P4, validação runtime da CSP e do Google Tag Manager

Foi realizada validação em execução com uma instância Flask temporária, SQLite efêmero e chave de configuração exclusiva do processo de teste. O cabeçalho HTTP emitido confirmou a CSP refinada, incluindo `https://www.googletagmanager.com` em `script-src` e sem retorno de HTTPS genérico nessa diretiva.

A tela de login foi renderizada normalmente no navegador, sem mensagens de violação CSP no console. Como a página pública completa da loja depende de dados de catálogo e não pode ser reproduzida em um SQLite vazio sem carga de dados, foi executado um probe efêmero contendo o mesmo carregador inline do GTM utilizado em `app/loja/templates/loja/base.html`.

No probe, o navegador confirmou:

- `window.dataLayer` criado com o evento `gtm.js`;
- script `https://www.googletagmanager.com/gtm.js?id=GTM-W786W67Z` injetado no DOM;
- recurso GTM registrado na Performance API;
- nenhuma mensagem de bloqueio ou violação CSP no console.

A validação confirmou que a origem declarada para o carregador do GTM está autorizada pela política atual. A carga de tags adicionais configuradas dentro do container GTM permanece dependente da configuração externa do próprio container e deve continuar sendo observada no ambiente de produção.

## 16/12/2026 — Fase P4, sexto bloco: observabilidade CSP em modo Report-Only

Foi adicionada uma política `Content-Security-Policy-Report-Only` em paralelo à CSP bloqueante existente. A política Report-Only reutiliza as diretivas refinadas atuais e inclui `report-uri /csp-report`, permitindo observar violações reais sem alterar o comportamento de bloqueio já validado.

O endpoint interno `POST /csp-report` recebe os formatos de relatório CSP legado e estruturado, registra somente um resumo dos campos relevantes e limita valores textuais a 512 caracteres. O endpoint é isento exclusivamente de CSRF, pois os navegadores não conseguem enviar token CSRF em relatórios automáticos; nenhuma outra rota foi alterada.

A política enforcement continua sendo emitida normalmente em `Content-Security-Policy`. O novo cabeçalho é complementar e não substitui a proteção ativa. A coleta deve ser monitorada em homologação/produção para identificar origens adicionais carregadas por configurações externas do Google Tag Manager, integrações e conteúdo remoto antes de novos estreitamentos.

Foram adicionados testes regressivos para confirmar a presença simultânea dos cabeçalhos, a ausência de `report-uri` na política bloqueante e o retorno `204` do endpoint de coleta.

### Validações

- `git diff --check` — aprovado.
- `pytest -q tests/test_pagespeed_regressions.py` — **52 testes aprovados**, com o aviso esperado do Flask-Limiter.
- `pytest -q` — **187 testes aprovados**, com o mesmo aviso não bloqueante.

## 16/12/2026 — Fase P4, sétimo bloco: logs JSON estruturados para violações CSP

O endpoint `POST /csp-report` passou a emitir uma linha JSON por violação em `app.logger`, facilitando ingestão por `jq`, Loki, ELK, CloudWatch ou outros coletores de logs.

Cada evento contém, quando disponível:

- `event`: sempre `csp_violation`;
- `mode`: `report-only`;
- `timestamp`: ISO 8601 em UTC;
- `document_uri`, `violated_directive`, `blocked_uri` e `source_file`;
- `line_number` e `column_number`;
- `user_agent` limitado a 256 caracteres.

Os campos textuais são limitados a 512 caracteres e query strings ou fragmentos são removidos de URLs antes do registro, reduzindo o risco de persistir tokens, identificadores ou dados inseridos pelo usuário. O payload completo não é armazenado.

O teste regressivo agora decodifica o evento JSON emitido, confirma o agrupamento por evento/modo e verifica a sanitização de query strings. O formato permite consultas como contagem por `blocked_uri`, `violated_directive` e `document_uri` sem depender de parsing de texto livre.

### Validações

- `git diff --check` — aprovado.
- `pytest -q tests/test_pagespeed_regressions.py` — **52 testes aprovados**, com o aviso esperado do Flask-Limiter.
- `pytest -q` — **187 testes aprovados**, com o mesmo aviso não bloqueante.

## 16/12/2026 — Fase P4, oitavo bloco: utilitário operacional de consulta CSP

Foi criado `scripts/relatorio_csp.py`, utilitário reutilizável para resumir os eventos JSON de `csp_violation` coletados pelo endpoint `/csp-report`. O comando aceita o log principal, reconhece JSON compacto ou formatado mesmo com prefixo textual do logger e pode emitir resumo humano ou JSON com:

- total de eventos;
- total relacionado ao GTM;
- linhas JSON inválidas;
- contagem por diretiva;
- contagem por host bloqueado;
- contagem por página de origem.

O filtro de GTM considera `googletagmanager`, `google-analytics` e `analytics.google` nos campos de origem bloqueada, arquivo de origem ou documento. Foi adicionado teste regressivo com evento GTM e evento não relacionado.

A execução sobre `logs/precificador.log` encontrou **2 eventos CSP estruturados**, ambos sintéticos dos testes, e **0 eventos relacionados ao GTM**. Não foram identificados bloqueios reais do Google Tag Manager nos logs disponíveis.

### Validações

- `git diff --check` — aprovado.
- `python3 scripts/relatorio_csp.py logs/precificador.log --json` — executado.
- `pytest -q` — **188 testes aprovados**, com o aviso esperado do Flask-Limiter.

## 16/12/2026 — Fase P4, pausa planejada para observação em ambiente real

A conclusão da Fase P4 foi deliberadamente pausada após a implementação da observabilidade CSP. A aplicação permanecerá com a CSP enforcement atual, a política `Content-Security-Policy-Report-Only`, o endpoint `/csp-report`, os logs JSON estruturados e o utilitário `scripts/relatorio_csp.py` ativos.

A decisão evita estreitar prematuramente `img-src`, `connect-src`, `frame-src` ou remover `'unsafe-inline'` sem evidência suficiente. Os logs atuais contêm somente eventos sintéticos dos testes e nenhum bloqueio real do Google Tag Manager. A retomada da fase ocorrerá após um período de tráfego real em homologação ou produção, quando será possível classificar as origens efetivamente utilizadas e concluir o refinamento da CSP com segurança.

A Fase P4 permanece aberta e em estado de observação; nenhum comportamento funcional adicional foi alterado nesta pausa.


## 16/12/2026 — Fase P5, primeiro bloco: dashboard com fetch e cancelamento de sincronização

A Fase P5 foi iniciada com escopo de modernização JavaScript por módulo, sem reescrita ampla da árvore. O primeiro alvo foi o script isolado `app/static/js/dashboard.js`, que carregava sequencialmente `/dashboard/api/resumo` e `/dashboard/api/timeline` por `XMLHttpRequest`.

As duas leituras GET foram migradas para `fetch()` com `AbortController` por ciclo de sincronização, cancelamento da sincronização anterior quando o usuário atualiza o dashboard novamente, verificação explícita de `response.ok`, propagação de erro HTTP com a URL e o status e tratamento silencioso de `AbortError` para cancelamentos esperados.

A alteração preserva os métodos GET, URLs, autenticação, ordem de carregamento e contratos JSON existentes. Foi deliberadamente limitada ao módulo do dashboard: não houve conversão automática de `var` em toda a árvore, alteração de endpoints, mudança de payloads ou reescrita do fluxo de renderização. Foi adicionado teste regressivo estático confirmando o uso de `fetch`, `AbortController`, `response.ok`, os dois endpoints originais e a remoção de `XMLHttpRequest` desse módulo.

### Validações

- `node --check app/static/js/dashboard.js` — aprovado.
- `git diff --check` — aprovado.
- `pytest -q tests/test_pagespeed_regressions.py` — **54 testes aprovados**, com o aviso esperado do Flask-Limiter.
- `pytest -q` — **189 testes aprovados**, com o mesmo aviso não bloqueante do Flask-Limiter.
- Medição de INP — ainda não aplicável a este primeiro bloco; será estabelecido baseline no bloco de instrumentação e medição da P5.


## 16/12/2026 — Fase P5, segundo bloco: busca global do dashboard V2 em módulo seguro

A busca global de `app/templates/dashboard_v2.html` foi extraída do script inline para `app/static/js/dashboard_v2_search.js`. A chamada `XMLHttpRequest` para `/dashboard/api/search?q=...` foi migrada para `fetch()` com `AbortController`, cancelamento de requisições anteriores durante nova digitação, verificação de `response.ok` e tratamento de `AbortError`.

A montagem dos resultados deixou de usar `innerHTML` com dados retornados pela API. Os links, ícones, títulos e subtítulos agora são criados como nós DOM, com os textos inseridos via `textContent`; o mapa de classes dos ícones permanece fechado em valores conhecidos. O endpoint, o parâmetro `q`, o atraso de 300 ms, a apresentação dos resultados e os tipos de resultado existentes foram preservados.

Foi adicionado teste regressivo para confirmar a inclusão do módulo estático, o uso de `fetch`, `AbortController` e `response.ok`, a presença do endpoint original e a ausência de `innerHTML` e `XMLHttpRequest` nesse fluxo.

### Validações

- `node --check app/static/js/dashboard_v2_search.js` — aprovado.
- `git diff --check` — aprovado.
- `pytest -q tests/test_pagespeed_regressions.py` — **55 testes aprovados**, com o aviso esperado do Flask-Limiter.
- `pytest -q` — **190 testes aprovados**, com o mesmo aviso não bloqueante do Flask-Limiter.

## 16/12/2026 — Fase P5, terceiro bloco: painel de notificações V2 em módulo seguro

O painel ativo de notificações (`app/templates/notificacoes_v2.html`) deixou de manter um script inline com quatro chamadas `XMLHttpRequest` e renderização por `innerHTML`. O comportamento visual, os filtros, o endpoint `/notificacoes/api`, a ação de marcar como lida e a atualização do contador no sino foram preservados.

A lógica foi extraída para `app/static/js/notificacoes_v2.js`, com escopo isolado por página. As consultas usam `fetch()` com `AbortController`, cancelando a leitura anterior quando os filtros são enviados novamente, verificando `response.ok` e tratando `AbortError` como cancelamento esperado. A ação POST de marcar uma notificação como lida também verifica o status HTTP e desabilita o botão durante a operação.

A tabela e os estados de carregamento/vazio/erro agora são montados com `createElement`, `replaceChildren`, `textContent` e atributos DOM, sem interpolar dados da API em HTML. Títulos de mensagens, nomes de clientes, tipos e identificadores retornados pelo endpoint não são mais inseridos como markup executável. O teste regressivo foi atualizado para localizar o nome acessível da ação no módulo extraído, e a cobertura P5 foi ampliada para confirmar a ausência de `innerHTML` e `XMLHttpRequest` nesse fluxo.

O ambiente virtual local `.venv/` foi criado para instalar todas as dependências fixadas em `requirements.txt` e passou a ser ignorado pelo Git.

### Validações

- `node --check app/static/js/notificacoes_v2.js` — aprovado.
- `python3 -m py_compile $(find app migrations tests -type f -name '*.py' | sort)` — aprovado.
- `git diff --check` — aprovado.
- Testes direcionados da P5 — **5 aprovados**.
- `pytest -q` — **191 testes aprovados**, com 1 aviso não bloqueante já conhecido do Flask-Limiter sobre armazenamento de rate limit em memória.

## 16/12/2026 — Fase P6, primeiro bloco: View Transitions progressivas na vitrine pública

Foi iniciada a P6 com a adoção conservadora da API de View Transitions entre páginas públicas de leitura. A nova folha `app/static/css/p6-navigation.css` usa `@supports (view-transition-name: root)` e `@view-transition { navigation: auto; }`, mantendo fallback automático para navegadores sem suporte. A preferência `prefers-reduced-motion: reduce` desativa a duração das animações.

A classe `m4-view-transition-public` é aplicada no layout da loja somente para os endpoints de leitura `loja.index`, `loja.categoria`, `loja.detalhe_produto`, `loja.links_uteis`, `loja.perguntas_frequentes`, `loja.fale_conosco` e `loja.exibir_pagina`. Carrinho, checkout, autenticação, área do cliente, comparador, APIs, webhooks e rotas administrativas não recebem a ativação. O SSR continua sendo o caminho principal; não foi introduzido SPA, `speculationrules`, `rel="prefetch"` ou prefetch de navegação.

Foi adicionada cobertura regressiva para a presença da folha, o escopo de endpoints estáveis, o fallback progressivo, a preferência de movimento reduzido e a ausência de prefetch de navegação no layout.

### Validações

- `pytest -q tests/test_pagespeed_regressions.py -k 'public_navigation or store_web_manifest'` — **2 aprovados**.
- `pytest -q` — **192 testes aprovados**, com 1 aviso não bloqueante já conhecido do Flask-Limiter sobre armazenamento de rate limit em memória.
- `python3 -m py_compile $(find app migrations tests -type f -name '*.py' | sort)` — aprovado.
- `git diff --check` — aprovado.

## 16/12/2026 — Fase P6, segundo bloco: speculation rules conservadoras para leitura pública

Foi adicionada uma segunda melhoria progressiva de navegação no layout público da loja. Nas mesmas páginas públicas de leitura já autorizadas para View Transitions, o layout agora emite um bloco `script[type="speculationrules"]` com `prefetch` de eagerness `moderate`.

Os padrões permitidos são limitados à home, categorias, detalhes de produto, páginas institucionais, links úteis, perguntas frequentes e fale conosco. Os padrões são gerados com `url_for`, preservando o prefixo correto tanto no ambiente administrativo (`/loja`) quanto no ambiente `LOJA_PUBLICA` (raiz). Não são incluídos carrinho, checkout, login, cadastro, logout, área do cliente, comparador, APIs, webhooks, endpoints administrativos ou rotas que alteram estado. Nenhum `rel="prefetch"` ou prerender foi adicionado.

A implementação mantém SSR como caminho principal e só é emitida nas páginas públicas de leitura. A cobertura regressiva valida o bloco, a eagerness moderada, os padrões de endpoints públicos e a ausência de rotas sensíveis na regra.

### Validações

- `pytest -q tests/test_pagespeed_regressions.py -k 'public_navigation or store_web_manifest'` — **2 aprovados**.
- `pytest -q` — **192 testes aprovados**, com 1 aviso não bloqueante já conhecido do Flask-Limiter sobre armazenamento de rate limit em memória.
- `python3 -m py_compile $(find app migrations tests -type f -name '*.py' | sort)` — aprovado.
- `git diff --check` — aprovado.

## 16/12/2026 — Fase P6, terceiro bloco: instrumentação mínima de INP

Foi adicionada instrumentação leve de Interaction to Next Paint (INP) nas mesmas páginas públicas de leitura já autorizadas nos blocos anteriores. O novo módulo `app/static/js/p6-rum.js` usa `PerformanceObserver` com suporte progressivo e observa somente interações acima de 200 ms, mantendo em memória o maior valor da página até `pagehide`.

Quando existe uma interação lenta, o módulo registra um evento mínimo `m4_inp_slow` no `dataLayer` existente, contendo apenas o nome da métrica, o valor arredondado e o `pathname` público sem query string. Não há novo endpoint, cookie, `sendBeacon` ou coleta direta de dados pessoais; o GTM já existente decide se e quando o evento é processado conforme a configuração de consentimento do container. Rotas sensíveis não carregam o módulo.

### Validações

- `node --check app/static/js/p6-rum.js` — aprovado.
- Parsing Jinja de `app/loja/templates/loja/base.html` — aprovado.
- Teste direcionado de navegação pública — **1 aprovado**.
- `pytest -q` — **192 testes aprovados**, com 1 aviso não bloqueante já conhecido do Flask-Limiter sobre armazenamento de rate limit em memória.
- `python3 -m py_compile $(find app migrations tests -type f -name '*.py' | sort)` — aprovado.
- `git diff --check` — aprovado.

## 16/12/2026 — Encerramento da Fase P6: cache, compressão e preloads orientados por métricas

Foi concluído o último bloco da P6 com a revisão da entrega de ativos públicos. A aplicação já possuía cache de um ano para `/static/` e Flask-Compress; a política de compressão agora fica explícita na fábrica Flask, priorizando Brotli, usando gzip como fallback, mantendo limiar mínimo de 500 bytes e nível de compressão 6.

A revisão dos preloads confirmou que os recursos declarados existem e são críticos: logo WebP, banner LCP da home quando disponível e fonte de ícones. Não foi adicionado `immutable`, pois os nomes dos assets não são versionados por hash e essa diretiva poderia manter versões antigas após deploy. Também não foram adicionados preloads genéricos ou prerender.

Foi adicionada cobertura regressiva que verifica a política efetiva de compressão, o cache público de um asset estático, a codificação negociada e os preloads críticos da vitrine.

### Validações

- Testes direcionados de navegação, cache e compressão — **2 aprovados**.
- `pytest -q` — **193 testes aprovados**, com 1 aviso não bloqueante já conhecido do Flask-Limiter sobre armazenamento de rate limit em memória.
- `python3 -m py_compile $(find app migrations tests -type f -name '*.py' | sort)` — aprovado.
- `git diff --check` — aprovado.

Com este bloco, os cinco itens planejados para a Fase P6 foram revisados: View Transitions, speculation rules, SSR como caminho principal, cache/compressão/preloads orientados por métricas e instrumentação mínima de INP.

## 16/12/2026 — Fase P7, primeira entrega: limpeza de artefatos legados não referenciados

Foi iniciado o bloco de governança estrutural com inventário dos arquivos `_old`, `.bak`, `.bk` e arquivos arquivados dentro de `app`. As referências foram verificadas por caminho literal em Git e por busca de uso em `render_template`, `include`, `extends`, `send_file` e `send_from_directory`, evitando conclusões baseadas apenas em fragmentos genéricos como `routes.py`.

Foram removidos oito artefatos versionados sem referência operacional: `app/loja/routes_auth_old.py`, `app/main/routes.py.bak`, `app/main/routes_old.py.bk`, `app/produtos/routes_old.rar` e os templates antigos `detalhe_old.html`, `form_old.html`, `lista_old.html` e `listar_old.html`. Backups de banco e arquivos de dados fora de `app` não foram alterados. A remoção é rastreável pelo Git e não altera rotas ativas, templates utilizados ou regras de negócio.

Foi adicionado teste regressivo para impedir o retorno desses artefatos ao diretório ativo da aplicação.

### Validações

- Auditoria de referências literais e descoberta de templates — aprovada.
- Teste direcionado da limpeza P7 — **1 aprovado**.
- `pytest -q` — **194 testes aprovados**, com 1 aviso não bloqueante já conhecido do Flask-Limiter sobre armazenamento de rate limit em memória.
- `python3 -m py_compile $(find app migrations tests -type f -name '*.py' | sort)` — aprovado.
- `git diff --check` — aprovado.


## 16/12/2026 — Fase P7, segunda entrega: governança contínua de frontend

Foi criada uma etapa dedicada de GitHub Actions para cada pull request direcionado a `main`, push em `main` e execução manual. As ferramentas de governança são dependências de desenvolvimento separadas do runtime da aplicação. O job instala versões fixadas de DjLint, ESLint e Stylelint e executa também testes isolados do próprio auditor.

A verificação combina lint de templates HTML/Jinja, CSS e JavaScript com auditoria semântica dos templates. São verificados `width`/`height` (ou `aspect-ratio`) nas imagens, nomes acessíveis nos controles de formulários e recursos externos de CDN com versão imutável, SRI SHA-384, `crossorigin="anonymous"` e política restritiva de `referrerpolicy`. Arquivos de terceiros e minificados são excluídos dos linters próprios.

Para não exigir uma reescrita ampla do legado, foi registrada uma baseline por arquivo e regra. O CI impede aumento de achados no mesmo arquivo/regra, enquanto arquivos novos começam sem tolerância. O guia `docs/frontend-governance.md` documenta a revisão Modern Web Guidance, o procedimento excepcional de atualização da baseline e uma matriz de performance/acessibilidade para releases visuais. A checklist correspondente foi adicionada ao template de pull request.

A baseline inicial contém 307 achados DjLint, 42 ESLint (incluindo 2 erros de parsing preexistentes), 226 achados semânticos — 166 controles sem label, 25 imagens sem dimensão, 1 CDN sem versão, 8 sem SRI, 7 sem `crossorigin` e 19 sem política restritiva de referrer — e nenhum achado Stylelint. Esses valores são registrados como dívida preexistente e o pipeline bloqueia regressões; a etapa não alterou rotas, regras de negócio nem os arquivos funcionais da aplicação.

### Validações

- `npm ci` — concluído; auditoria de dependências Node registrou **0 vulnerabilidades**.
- `npm run lint:frontend` — aprovado, sem aumento de achados em relação à baseline.
- `python3 -m pytest --noconftest -q tests/test_frontend_governance.py` — **4 testes aprovados**.
- `python3 -m py_compile $(find app migrations tests scripts -type f -name '*.py' | sort)` — aprovado.
- `node --check eslint.config.mjs` — aprovado.
- `git diff --check` — aprovado.
- A suíte integral da aplicação não foi executada nesta entrega, pois não houve alteração de runtime e o sandbox não tem as dependências funcionais da aplicação instaladas; os testes P7 foram executados isoladamente sem carregar o `conftest.py` geral.

A autorização explícita para commit e push das alterações para `origin/main` foi recebida nesta sessão.


## 16/12/2026 — Planejamento da Fase P8: redução incremental da dívida de frontend

Foi estruturado o plano detalhado em `docs/plano-fase-p8.md`, com entregas para confirmar o CI e classificar achados ativos, resolver os dois erros de parsing JavaScript, corrigir labels de formulários prioritários, estabilizar imagens do catálogo e detalhe de produto, proteger recursos CDN e executar a matriz de release.

O plano parte das contagens registradas na baseline P7, prioriza correções por risco e exige reduzir a baseline sem elevar tolerâncias. A Fase P8 permanece planejada; nenhuma correção funcional dessa fase foi iniciada por esta solicitação.

## 16/12/2026 — Fase P8.0: confirmação do CI, inventário e ratchet da baseline

Foi confirmada a execução bem-sucedida do workflow `Frontend governance` no GitHub para a entrega P7. A baseline semântica foi inventariada por caminho de template, evidência estática de uso, regra e contagem. O levantamento classificou 42 templates com referência literal em `render_template` ou diretivas Jinja, 2 cópias com data no nome como candidatas a arquivo e 15 templates para revisão manual por falta de referência estática direta. A ausência de referência não foi tratada como prova de inatividade; HTML montado por JavaScript permanece fora da auditoria literal P7.

O inventário está em `docs/p8-inventario-baseline.md`. Ele registra prioridade por tela, evidência de uso e cobertura de teste conhecida. A auditoria P7 cobre as regras semânticas por fixture, mas a baseline não liga cada template a um teste de renderização. Essa cobertura deve ser associada nas correções de cada tela.

Foi implementado `--ratchet-baseline` e o comando `npm run lint:frontend:ratchet`. O ratchet só grava a baseline quando cada contagem por arquivo/regra permanece igual ou diminui. Qualquer aumento, inclusive em um arquivo/regra novo, recusa a atualização. `--update-baseline` permanece como alias com a mesma proteção. Foram adicionados testes para redução aceita e aumento rejeitado; a baseline atual não foi alterada nesta entrega.

O plano P8 foi atualizado para manter P8.1–P8.5 planejadas. Não foram feitas correções funcionais de templates ou JavaScript. As alterações P8.0 permanecem locais, sem commit ou push.

### Validações

- `npm run lint:frontend` — aprovado; DjLint 307, ESLint 42 e auditoria semântica 226, sem aumento em relação à baseline.
- `python3 -m pytest --noconftest -q tests/test_frontend_governance.py` — **6 testes aprovados**, incluindo ratchet monotônico e rejeição de aumento.
- `python3 -m py_compile scripts/check_frontend_governance.py tests/test_frontend_governance.py` — aprovado.
- `python3 -m json.tool package.json`, `node --check eslint.config.mjs` e `git diff --check` — aprovados.


## 16/12/2026 — Fase P8.1: correção dos erros de parsing JavaScript

O commit P8.0 `c46c39b` foi enviado para `origin/main`. Na P8.1, as referências confirmaram que os dois scripts são ativos: `alertas.html` carrega `app/static/js/alertas.js`, e a rota `sales_core.novo_pdv` renderiza `pdv_form.html`, que carrega `app/vendas/static/vendas/pdv_script.js`.

Em `alertas.js`, um bloco CSS inválido no final do arquivo duplicava regras já carregadas por `app/static/css/alertas.css`; removi apenas essa cópia do JavaScript. Em `pdv_script.js`, removi as cercas Markdown e a cópia integral do template Jinja que estavam anexadas ao módulo. O código JavaScript original permaneceu no arquivo ativo e o template continuou sendo servido separadamente.

Com o parsing restaurado, o ESLint revelou uma atribuição inicial redundante em `actionsHtml` e um argumento `cr` não utilizado em `selectClient`. Ambos foram eliminados sem alteração do carrinho, seleção de cliente, preços, cálculo, pagamento ou contratos de rota. Foi adicionado teste que verifica as inclusões dos scripts ativos, executa `node --check` e garante que o CSS permaneça em sua folha correta.

O ratchet removeu da baseline somente os dois registros `parse-error`. O total ESLint caiu de 42 para 40; DjLint permaneceu em 307 e os achados semânticos em 226. Nenhuma tolerância foi aumentada.

### Validações

- `node --check` nos dois scripts — aprovado.
- ESLint nos dois scripts — aprovado, sem erros ou avisos.
- `npm run lint:frontend:ratchet` — aprovado; baseline reduzida apenas nos dois erros de parsing.
- `npm run lint:frontend` — aprovado após a redução; DjLint 307, ESLint 40, semântica 226.
- `python3 -m pytest --noconftest -q tests/test_frontend_governance.py` — **7 testes aprovados**.
- `git diff --check` — aprovado.

A P8.1 foi commitada e enviada em `a0c34b1`. A P8.2 foi iniciada na entrega seguinte.


## 16/12/2026 — Fase P8.2: acessibilidade dos formulários prioritários

Foram associados rótulos visíveis aos controles dos formulários ativos de documentos e endereços da conta da loja, do formulário de vendas e dos formulários de edição de armas em clientes. A busca de cliente recebeu um rótulo visualmente oculto. Os campos de número e complemento do endereço receberam IDs. Nos modais repetidos de armas, os IDs agora incluem o identificador da arma para evitar duplicidade. Os nomes de campo, rotas, handlers e regras comerciais foram mantidos. O formulário de armas do estoque não foi alterado porque seu uso operacional segue sem confirmação.

O ratchet reduziu em 59 os achados `form-control-label`, de 226 para 167 achados semânticos totais. Os totais de DjLint e ESLint permaneceram em 307 e 40. A baseline só foi atualizada após testes e lint aprovados.

### Validações

- `python3 -m pytest --noconftest -q tests/test_frontend_governance.py` — **9 testes aprovados**, incluindo auditoria dos cinco templates e renderização de duas armas para verificar IDs únicos, labels apontando para controles e nomes de campo preservados.
- `npm run lint:frontend` — aprovado sem regressões: DjLint 307, ESLint 40 e auditoria semântica 167.
- `npm run lint:frontend:ratchet` — aprovado; baseline reduzida de forma monotônica.
- `git diff --check` — aprovado.

Não foi realizado ensaio manual de teclado e foco visual. A P8.2 foi enviada em `eeddc86`.

## 17/12/2026 — Fase P8.3: estabilidade de imagens do catálogo e produto

Os slots das imagens prioritárias passaram a declarar `aspect-ratio: auto 1 / 1` como fallback. O navegador usa a proporção intrínseca da imagem quando ela carrega. A correção abrange quatro cards SSR e os cards dinâmicos por categoria no índice do catálogo, a imagem principal, as miniaturas e os produtos relacionados do detalhe do catálogo, e a imagem do lightbox público da loja.

Os slots quadrados existentes e `object-fit: contain` foram preservados. As miniaturas `t280` mantêm a proporção original porque o gerador limita a caixa máxima sem recortar a imagem. O `srcset` responsivo 800w/1200w e o lazy loading existente foram mantidos. Nenhuma prioridade alta foi adicionada e nenhuma rota, regra comercial ou contrato foi alterado.

Os dois testes PageSpeed existentes para redimensionamento e entrega responsiva não puderam ser coletados: `tests/conftest.py` importa SQLAlchemy, ausente neste sandbox. A verificação específica de P8.3 executada sem `conftest.py` passou.

### Validações

- `python3 -m pytest --noconftest -q tests/test_frontend_governance.py` — **10 testes aprovados**, incluindo renderização Jinja e execução Node do HTML dos cards dinâmicos.
- `npm run lint:frontend:ratchet` — aprovado; baseline reduzida monotonicamente de 167 para 159 achados semânticos.
- `npm run lint:frontend` — aprovado: DjLint 307, ESLint 40 e semântica 159.
- `git diff --check` — aprovado.

Não havia ambiente válido de medição LCP/CLS nesta execução. A comparação dessas métricas permanece sem medição, sem valores estimados.


## 17/12/2026 — Fase P8.4: proteção e racionalização de recursos externos

A auditoria verificou os scripts e estilos CDN dos templates da aplicação. As duas cópias datadas de `base` e `dashboard` foram confirmadas como snapshots históricos: não há referência a seus caminhos no código atual e os commits correspondentes têm mensagens `backup:`. Foram preservadas intactas. A variante `app/templates/dashboard.html` também não tem referência de rota/include; `/dashboard` renderiza `dashboard_v2.html`, e a ocorrência em `app/loja/routes_auth.py` corresponde a outro caminho (`loja/cliente/dashboard.html`). O dashboard legado foi mantido e protegido, sem tratá-lo como fluxo ativo.

Dois downloads jQuery redundantes foram retirados sem mudar os fluxos: `clientes/form_cliente.html` usava apenas APIs DOM nativas na máscara, e `produtos/form/produto_form.html` já herda jQuery de `base.html` antes do próprio bloco `scripts`. Os demais recursos foram mantidos nas versões fixadas. Nenhuma origem CSP foi retirada e nenhum asset local foi criado, pois as dependências CDN mantidas têm URLs versionadas estáveis.

Onze tags revisadas correspondem a oito URLs versionadas: IMask 7.6.1, Marked 12.0.2, jQuery 3.6.0, Select2 4.1.0-rc.0 (CSS e JS), Select2 Bootstrap 5 Theme 1.3.0, jquery.mask 1.14.16 e Chart.js 4.4.7. Cada URL respondeu HTTP 200; o SHA-384/base64 recalculado dos bytes servidos coincidiu com o hash novo fixado. Os SRI anteriores de SHA-384 estavam em hexadecimal, não eram hashes base64 correspondentes aos bytes; todos foram substituídos. As tags mantidas declaram `crossorigin="anonymous"` e `referrerpolicy="strict-origin-when-cross-origin"`. A tabela completa de URLs e hashes está em `docs/p8-inventario-baseline.md`.

### Validações

- `python3 -m pytest --noconftest -q tests/test_frontend_governance.py` — **12 testes aprovados**, incluindo conferência das URLs, quantidades, hashes base64, `crossorigin`, `referrerpolicy` e remoção das duplicações.
- Verificação HTTP dos recursos — **11 de 11 usos coincidiram com SHA-384 recalculado**, sem mismatch.
- `npm run lint:frontend:ratchet` — aprovado; baseline semântica reduzida de 159 para 143 sem aumento de qualquer tolerância.
- `npm run lint:frontend` — aprovado: DjLint 307, ESLint 40 e semântica 143.
- `python3 -m py_compile tests/test_pagespeed_regressions.py tests/test_frontend_governance.py` e `git diff --check` — aprovados.
- A suíte PageSpeed não pôde ser coletada: `ModuleNotFoundError: No module named 'sqlalchemy'` ao importar os módulos da aplicação. Não foi alegado teste de navegador ou funcionalidade visual.

A P8.4 não alterou rotas, contratos, CSP ou regras comerciais. A P8.5 permanece planejada.

## 17/12/2026 — Início do levantamento da automação SINARM (Aquisição e Registro)

Foi clonado `mauriciobtsso/precificador-m4` no workspace em `/home/ubuntu/precificador-m4`. A extensão existente está em `browser_extension/m4-certidoes` (Manifest V3, versão 1.1.1) e já implementa o padrão de cliente selecionado no M4, preenchimento assistido e revisão humana. A extensão não possui dependências próprias; as dependências Node da raiz foram instaladas com `npm ci` (108 pacotes, auditoria com 0 vulnerabilidades).

O PDF `FORMULARIO_AQUISICAO_E_REGISTRO.pdf` foi inspecionado. Ele documenta dois fluxos SINARM distintos e exemplos de pessoas diferentes; os dados exemplificativos do documento não foram tratados como dados a importar ou reutilizar. Inventário de campos visíveis:

### Requerimento de Aquisição de Arma de Fogo

- **Identificação / procurador:** indicação de requerimento por procuração; CPF, nome e e-mail do procurador.
- **Requerente:** tipo do formulário (Pessoa Física/Pessoa Jurídica), categoria, CPF ou CNPJ, nome/razão social, filiação (pai e mãe), data de nascimento, sexo, país/UF/município de nascimento, RG, data e órgão/UF de expedição, estado civil, título eleitoral, profissão, indicador de aposentado e e-mail. A extensão deve categorizar automaticamente CPF como Pessoa Física e CNPJ como Pessoa Jurídica, sem inferir dados não fornecidos.
- **Endereço residencial:** CEP, tipo, logradouro, número, complemento, bairro, UF, município, telefone fixo e celular.
- **Dados profissionais:** CNPJ da empresa, razão social, CEP, tipo, logradouro, número, complemento, bairro, UF, município e telefone comercial.
- **Dados da arma:** número de série, marca, modelo, quantidade de canos, capacidade de tiros, quantidade de raias, funcionamento, número da nota fiscal, CNPJ e razão social do revendedor, país de fabricação, espécie, calibre, comprimento do cano e unidade (mm), tipo de alma, sentido das raias, acabamento e data da nota fiscal.
- **Declarações:** texto livre obrigatório de motivos da efetiva necessidade e texto livre obrigatório sobre armazenamento seguro; declaração de veracidade e ciência de guarda de documentos originais por cinco anos.
- **Atendimento/segurança:** UF, município e unidade de atendimento, mais CAPTCHA. A tela final confirma emissão e mostra protocolo/documento.

### Requerimento de Registro de Arma de Fogo

- **Entrada/pesquisa:** tipo do formulário (Pessoa Física/Pessoa Jurídica), categoria, CPF/CNPJ, espécie de autorização (SINARM, Comando do Exército ou registro sem autorização prévia) e código da autorização; a tela contém CAPTCHA e botão de pesquisa.
- **Identificação e endereços do requerente:** os campos mostrados no fluxo de identificação são equivalentes aos da aba de identificação da Aquisição, incluindo dados pessoais, residencial e profissionais, sujeitos à confirmação dos controles reais no DOM.
- **Dados da arma:** número de série, marca, modelo, quantidade de canos, capacidade de tiros, quantidade de raias, funcionamento, número da nota fiscal, CNPJ/razão social do revendedor, país de fabricação, espécie, calibre, comprimento/unidade do cano, tipo de alma, sentido das raias, acabamento e data da nota fiscal.
- **Declarações e atendimento:** caixa de confirmação da declaração de efetiva necessidade; declarações de veracidade, guarda dos documentos e demais termos apresentados pelo portal; UF, município e unidade de atendimento. O exemplo de PI apresenta Teresina, Picos e Parnaíba como cidades; isso é referência do formulário, não uma lista fechada a codificar sem confirmar as opções do portal.
- **Conclusão:** tela de protocolo e impressão do requerimento.

### Diretrizes e pendências antes do preenchimento funcional

A extensão deve preencher somente controles editáveis visíveis, usando campos do cadastro M4 quando compatíveis e deixando dados da arma, autorização e declarações que não existam no cadastro para entrada/revisão explícita do usuário. Não preencher CAPTCHA, não marcar aceite/declarações em nome do usuário, não pesquisar, emitir ou transmitir o requerimento e não acionar botões finais. Preservar a confirmação visual antes de qualquer continuação manual.

O PDF contém rótulos e capturas, mas não identifica a URL oficial efetivamente usada nem expõe o HTML/DOM, nomes, IDs, estrutura de frames ou opções reais dos controles. Portanto, ainda não foram definidos host permissions, seletores, estratégia de roteamento das telas nem testes de integração; não se deve inferir o portal a partir apenas da imagem. Próxima etapa: obter/confirmar a URL de cada fluxo e inspecionar o DOM das telas de Aquisição e Registro para estabelecer seletores específicos e testar sem submeter requerimentos.

### Dependências e validação desta etapa

- `npm ci` — concluído; 108 pacotes instalados, 0 vulnerabilidades reportadas.
- `node --test tests/browser_extension/portal-fill.test.js` — **7 testes aprovados**.
- Nenhuma dependência nova ou alteração funcional da extensão nesta etapa de levantamento.

### Inspeção ao vivo do portal oficial — Aquisição

Com autorização do usuário, foi aberta a página de Aquisição em `https://servicos.pf.gov.br/sinarm-internet/faces/publico/incluirReqAquisicaoArmaFogo/incluirReqAquisicaoArmaFogo.seam` e inspecionado o DOM da aba Identificação. O portal utiliza JSF/RichFaces e IDs com prefixos `formGeral:formTabIdentificacao:`; o host oficial observado é `servicos.pf.gov.br`. Para Manifest V3, a permissão de host deve ser limitada ao domínio e aos caminhos SINARM necessários, após confirmar as duas rotas.

IDs técnicos observados (registrados sem valores digitados no formulário):

- Tipo pessoa: `tipoPessoa:0` / `tipoPessoa:1`; categoria PF `categoriasPF`; documento `numeroCPF`; nome PF `nomePF`; filiação `nomePaiPf` e `nomeMae`; nascimento `dataNascInputDate`; sexo `sex`; país `paisNasc`; UF e município de nascimento `ufNasc` e `municNasc`.
- Identidade: `numRG`, `dtExpRGInputDate`, `orgaoExpRG`, `ufExpeRG`, `estadoCivil`, `tituloEle`, `prof`, `checkAposentado` e `email`.
- Endereço residencial: `cepRes`, `tipoEndResidencial`, `logradouroRes`, `numRes`, `complRes`, `bairroRes`, `ufRes`, `municipioRes`, `dddTelFixoComerRes`, `telFixoComerRes`, `dddTelCelRes` e `telCelRes`.
- Endereço profissional: `cnpjEmp`, `razaoSocProf`, `cepProf`, `tipoEndProf`, `logradouroProf`, `numeroEndProf`, `complEndProf`, `bairroEndProf`, `ufEndProf`, seletor municipal JSF `j_id286`, `dddComercialProf` e `telComercialProf`.
- Procuração: checkbox `checkProcurador`; os campos condicionais do procurador ainda não foram expostos/inspecionados.
- Navegação: painel de abas `formGeral:tabPanel`, Identificação `formGeral:Identificacao_lbl`, Dados da Arma `formGeral:DadosArma_lbl`, Declaração `formGeral:DeclaracaoNecessidade_lbl` e Termo `formGeral:TermoResponsabilidade_lbl`.

As abas Dados da Arma, Declaração e Termo estavam desabilitadas no estado observado, aparentemente até a conclusão/validação da identificação. Não foram preenchidos campos, alterados checkboxes, acionadas ações de pesquisa, emissão ou envio, nem armazenados no repositório dados pessoais exibidos na sessão do portal. A cópia HTML de inspeção foi removida do workspace após a extração dos metadados.

Próximo passo de inspeção ao vivo: abrir o serviço/formulário de Registro em uma aba separada para preservar a sessão de Aquisição atual; depois inspecionar as demais abas somente se puderem ser abertas sem inserir dados reais ou avançar/submeter o requerimento.

### Inspeção ao vivo do portal oficial — Aquisição / Dados da Arma

Após o usuário avançar para a aba Dados da Arma, foram confirmados os controles técnicos: espécie (`formGeral:formDadosArma:especieArma`, select com 26 opções incluindo a opção inicial) e calibre (`formGeral:formDadosArma:calibreArma`, select com 176 opções incluindo a opção inicial). A tela ativa de Aquisição apresenta somente esses dois campos, ambos obrigatórios. Nenhum valor foi alterado e não foi acionada a navegação Próxima.

### Inspeção ao vivo do portal oficial — Aquisição / Declaração de Efetiva Necessidade

Na aba de declaração foram confirmados dois campos multilinha obrigatórios: motivos da efetiva necessidade, ID/nome `formGeral:formDeclaracaoNecessidade:j_id369:0:txtAreaAquisicao`, e armazenamento seguro, ID/nome `formGeral:formDeclaracaoNecessidade:j_id369:1:txtAreaAquisicao`. Os textos digitados na sessão não foram lidos nem registrados. A aba também exibe apenas as ações locais Anterior, Próxima e Limpar; nenhuma foi acionada durante a inspeção.

### Inspeção ao vivo do portal oficial — Aquisição / Termo de Responsabilidade

Foram confirmados os seguintes controles técnicos: declaração de veracidade (`formGeral:termoResponsabilidade:declaracaoVeracidade`), ciência de guarda dos originais por cinco anos (`formGeral:termoResponsabilidade:declaracao5Anos`), UF da unidade (`formGeral:termoResponsabilidade:ufUnidadeAtendimento`), município (`formGeral:termoResponsabilidade:municipiosUnidade`) e posto/unidade (`formGeral:termoResponsabilidade:postoAtendimento`). O seletor de UF contém 28 opções incluindo o placeholder; município e posto começam sem opções úteis e são listas dependentes da seleção anterior. Nenhuma caixa foi marcada nem lista alterada durante a inspeção.

A tela contém CAPTCHA e a ação final **Emitir Requerimento**. Ambos permanecem fora da automação; o identificador/valor do CAPTCHA não foi registrado. A inspeção de Aquisição cobre agora as quatro abas e confirma que o preenchimento assistido deve parar antes dos aceites e da emissão.

### Inspeção ao vivo do portal oficial — Registro / etapa inicial

A rota oficial observada para Registro é `/sinarm-internet/faces/publico/incluirReqRegistroArmaFogo/consultarRequerimentoRegistro.seam`, no host `servicos.pf.gov.br`. Foram mapeados, sem copiar valores preenchidos: tipo de pessoa (`form-consulta-requerimento-registro:tipoPessoa:0` / `:1`); categoria (`name=form-consulta-requerimento-registro:j_id44`); CPF/CNPJ (`name=form-consulta-requerimento-registro:j_id57`); espécie de autorização (`name=form-consulta-requerimento-registro:j_id74`, opções por sufixo `:0`, `:1`, `:2`); e código da autorização (`name=form-consulta-requerimento-registro:j_id83`). A tela também contém CAPTCHA e botão Pesquisar; ambos permanecem fora da automação e não foram acionados. O próximo passo depende de o usuário preencher a autorização/código e concluir manualmente a pesquisa no portal; somente então será possível inspecionar os controles da etapa seguinte.

### Complemento do mapeamento — telas de Registro do PPTX

O arquivo `SINARM_PREENCHIMENTO_SOLICITACAO_REGISTRO.pptx` foi inspecionado como referência visual; nenhum dado de exemplo das imagens foi copiado. As telas confirmam estes grupos para o fluxo de Registro:

- **Identificação do requerente:** indicação de requerimento por procuração; campos de CPF/nome/e-mail do procurador; tipo Pessoa Física/Jurídica e categoria; CPF/CNPJ; nome/razão social; nomes do pai e da mãe; data de nascimento; sexo; país, UF e município de nascimento; RG, órgão/UF e data de expedição; estado civil; título eleitoral; profissão, aposentadoria e e-mail.
- **Endereço residencial:** CEP, tipo, logradouro, número, complemento, UF, bairro, município, telefone fixo e telefone celular.
- **Dados profissionais:** CNPJ e razão social; CEP, tipo, logradouro, número, complemento, UF, bairro, município e telefone comercial.
- **Dados da arma:** número de série; marca; modelo; quantidade de canos; capacidade de tiros; quantidade de raias; funcionamento; número da nota fiscal; CNPJ do revendedor; país de fabricação; espécie; calibre; comprimento e unidade do cano; tipo de alma; sentido das raias; acabamento; data da nota fiscal; razão social do revendedor. Os campos marcados obrigatórios na referência incluem número de série, marca, espécie, calibre e CNPJ do revendedor.
- **Declaração:** a captura indica uma caixa de confirmação obrigatória (“Marque o campo para prosseguir”), sem texto livre nesta etapa. Seu texto/escopo deve ser confirmado no DOM antes de qualquer automação; a extensão não a marcará automaticamente.
- **Termo:** declaração de veracidade e ciência de guarda dos originais por cinco anos; listas dependentes de UF, município e unidade de atendimento; CAPTCHA; botão Emitir Requerimento. CAPTCHA, aceite de termos e emissão ficam explicitamente fora do preenchimento automático.

O PPTX documenta rótulos e layout, não os IDs/names dos controles da tela interna de Registro. A etapa inicial de Registro tem seletores reais registrados na seção de inspeção ao vivo; os seletores das abas internas continuam pendentes de DOM. O exemplo cita Teresina, Picos e Parnaíba para PI, mas a extensão deve ler opções do portal em vez de codificar esses municípios como valores fixos. A última página do PPTX não contém uma tela legível adicional.

## 17/12/2026 — Protótipo integrado de preenchimento assistido SINARM

### Implementação

- Criado `browser_extension/m4-certidoes/sinarm-fill.js` como content script isolado para as rotas observadas de Aquisição e da etapa inicial de Registro em `servicos.pf.gov.br`.
- Aquisição: o protótipo usa seletores de identificação e endereço residencial que foram confirmados no DOM, preenche somente controles visíveis e vazios e formata CPF e data de nascimento. O tipo PF/PJ é inferido pelo comprimento do documento; telefones são divididos em DDD e número. Campos já preenchidos são preservados.
- Registro: a etapa inicial recebe a classificação PF/PJ e o CPF/CNPJ formatado nos seletores confirmados. Código da autorização e modalidade não são inferidos nem preenchidos.
- O manifesto passou à versão `1.2.0`, registrou o content script para os dois caminhos SINARM observados e ampliou as permissões para o host oficial da Polícia Federal. O escopo do script de conteúdo continua limitado às rotas SINARM de Aquisição e Registro.
- O popup reconhece essas rotas e envia o comando dedicado ao content script, sem alterar o fluxo existente de certidões. O título, rótulos e `browser_extension/m4-certidoes/README.md` foram atualizados.
- O script utiliza somente os dados do cliente já selecionado no M4, com validade local máxima de 30 minutos. A integração não aciona pesquisa ou navegação do formulário.

### Limites de segurança e cobertura

- CAPTCHA, declarações, aceites, procuração, campos da arma, autorização, pesquisa, emissão e envio permanecem fora da automação. Nenhuma ação foi executada no formulário do usuário nesta etapa.
- A cobertura de Aquisição é parcial e focada nos campos de identificação/endereço residencial com seletores confirmados. Campos profissionais, categoria, sexo, naturalidade, endereço profissional e condicionais de procuração permanecem pendentes de mapeamento/implementação.
- Para Registro, somente a tela inicial tem seletores reais confirmados. As telas internas continuam documentadas visualmente pelo PPTX e precisam de confirmação DOM antes de qualquer cobertura automatizada. Não foi consumida outra autorização nem usada autorização fictícia.
- A validação foi feita com testes isolados simulando DOM e mensagens da extensão; não houve teste funcional ao vivo no portal após a integração. O usuário deve recarregar a extensão em `chrome://extensions` e recarregar a aba SINARM para carregar a versão nova, revisar cada campo e concluir manualmente.

### Testes e validações

- `node --check browser_extension/m4-certidoes/sinarm-fill.js` e `node --check browser_extension/m4-certidoes/popup.js` — aprovados.
- `node --test tests/browser_extension/*.test.js` — **10 testes aprovados**, incluindo três casos SINARM: preenchimento confirmado de Aquisição, entrada inicial de Registro e preservação de CAPTCHA/termos e de valores já existentes.
- Validação JSON do manifesto — versão `1.2.0` e dois padrões SINARM específicos confirmados.
- `git diff --check` — aprovado.

### Reinspeção do Registro em 17/12/2026

Foi consultado somente o estado da aba autorizada já aberta. O portal permaneceu na etapa inicial de Registro e indicou que o requerimento referente à autorização apresentada já havia sido emitido. Nenhum botão foi acionado, nenhum dado foi lido/copied para o código ou para o registro, e não foi tentada nova pesquisa ou progressão. Como não existe outra autorização disponível, as abas internas continuam inacessíveis nesta sessão; seus seletores DOM não podem ser acrescentados com segurança a partir apenas do PPTX. A extensão e o repositório permanecem limitados à cobertura parcial descrita acima, até que o usuário disponibilize uma sessão autorizada em uma tela interna.


## 17/12/2026 — SINARM: complementos M4 e validação de CPF/CEP ao sair dos campos

### Implementação

- Criada a migração reversível `20261217_campos_sinarm_cliente_arma`, descendente de `20261211_codigos_produto`, com campos opcionais de nascimento, UF de emissão do RG, título eleitoral, categoria SINARM, aposentadoria, procuração, empregador e textos de efetiva necessidade/armazenamento; foram adicionados também complementos de aquisição ao cadastro de arma.
- O formulário de cliente M4 agora oferece esses dados opcionais tanto na criação quanto na edição. Endereço profissional é persistido como endereço separado, e telefone comercial como contato próprio. A edição localiza o endereço residencial pelo campo `tipo`, sem depender da posição na lista e sem sobrescrever o endereço profissional.
- Os modais ativos de criação/edição de armas exibem os dados complementares que podem ser usados em Aquisição. As rotas de armas interpretam e persistem os novos atributos e datas.
- `cliente_payload()` passou a incluir sexo, dados SINARM, endereço/telefone profissional e a lista de armas cadastradas, preservando o CEP como string de dígitos e removendo máscara de CPF/CNPJ quando aplicável.
- Na extensão, a versão avançou para `1.3.0`. Em Aquisição, CPF e CEP recebem foco, setter nativo e eventos `input`/`change`, seguidos do `blur()` nativo e espera de 250 ms para os eventos JSF; CEP inválido ou com quantidade diferente de oito dígitos é ignorado. Não é disparado Tab sintético, pois isso não executa navegação nativa.
- A extensão transfere o sexo M/F para o controle confirmado, seleciona o `option.value` real cuja descrição é exatamente “Residencial” e usa os seletores de nascimento, identidade, categoria, aposentadoria, endereço profissional e telefone já registrados neste histórico. Os controles dependentes de município são consultados novamente após a atualização da UF.
- Espécie e calibre são preenchidos somente quando existe exatamente uma arma cadastrada e os controles correspondentes estão visíveis, usando seus seletores confirmados. Com múltiplas armas, não há escolha arbitrária. Os textos de necessidade e armazenamento só são transferidos quando fornecidos expressamente no cadastro M4.
- Os campos do requerimento de Registro após a etapa inicial e os campos condicionais do procurador sem seletor confirmado não foram presumidos. CAPTCHA, caixas de declaração/aceite, pesquisa, emissão e envio continuam manuais. A automação de Aquisição pode ser executada novamente após o usuário abrir outra aba do formulário.

### Testes e validações

- `python3 -m pytest -q` — **207 testes aprovados**, com um aviso já conhecido do Flask-Limiter sobre armazenamento de rate limit em memória.
- `node --test tests/browser_extension/*.test.js` — **13 testes aprovados**, cobrindo foco/blur do CPF e CEP, CEP incompleto, sexo, opção residencial, textos fornecidos, arma única e proteção contra seleção ambígua.
- `python3 -m py_compile` nos modelos, rotas, catálogo, migração e testes — aprovado.
- Parsing Jinja dos formulários de cliente e armas — aprovado; o teste de governança dos modais agora resolve os parciais incluídos usando `FileSystemLoader`.
- `npm run lint:frontend` — aprovado; DjLint 307, ESLint 40 e semântica 143, sem aumento em relação ao baseline.
- `git diff --check` — aprovado.
- Grafo Alembic verificado offline: head único `20261217_campos_sinarm_cliente_arma`, predecessor `20261211_codigos_produto`. O comando Flask `db heads` requer `DATABASE_URL` no ambiente; não foi realizada conexão com banco de produção.

### Revisão manual necessária

Após instalar/atualizar a extensão, recarregue a extensão e a aba SINARM. Confira os dados populados em cada aba e complete campos não mapeados. Revise pessoalmente as declarações e todos os dados antes de aceitar termos ou emitir o requerimento; a extensão não submete nem assina o formulário.


## 18/12/2026 — Fase P8.5: execução parcial da matriz desktop/mobile

### Escopo e ambiente

A matriz foi executada contra a loja pública `https://loja.m4tatica.com.br` em Chromium/Playwright no Sandbox, com viewport desktop de 1440×1000 e mobile de 390×844. Foram feitas navegações somente de leitura; nenhum produto foi adicionado ao carrinho, formulário de login enviado, dado pessoal submetido ou pagamento/pedido iniciado. Também foram emuladas as preferências `prefers-reduced-motion: reduce` e navegação por teclado com Tab.

Rotas públicas verificadas em ambos os viewports: início (`/`), categoria (`/categoria/armas-de-fogo`), detalhe de produto (`/produto/pistola-taurus-tx38tpc-subcompacta-calibre-38-tpc-3-4-pol-13-tiros-toro`), catálogo de atendimento (`/catalogo/`), login da loja (`/login`), carrinho (`/carrinho/`) e perguntas frequentes (`/perguntas-frequentes`). Todas responderam HTTP 200. A rota real de checkout, `/carrinho/checkout`, redirecionou (302) para `/carrinho/` com o carrinho vazio; o checkout não foi exercitado para não criar uma transação de teste.

### Resultados e achados

- **Sem overflow horizontal observado:** início, login da loja, carrinho e FAQ nos dois viewports; categoria e catálogo de atendimento no desktop.
- **Overflow horizontal:** detalhe de produto excedeu 12 px no desktop e no mobile; categoria excedeu 25 px no mobile; catálogo de atendimento excedeu aproximadamente 190 px no mobile. No catálogo de atendimento, o seletor de categorias é intencionalmente rolável, mas o cabeçalho também ultrapassa a largura: o botão “Loja virtual” fica fora da viewport e o documento reporta largura de rolagem de aproximadamente 580 px para viewport de 390 px. Esses excessos devem ser corrigidos ou justificados antes de encerrar P8.5.
- **Acessibilidade/foco:** o input de CEP de entrega no detalhe do produto (`id=cep_detalhe`) não tem `<label>`, `aria-label` ou `aria-labelledby`; o placeholder não substitui nome acessível. No mobile, após Tab, o botão “Abrir Menu” recebe foco (`:focus-visible`), mas seus estilos computados são outline e box-shadow transparentes/zerados, sem indicação visual identificável. No desktop, o primeiro link recebe outline do navegador. A verificação refinada não confirmou links visíveis sem nome nas páginas de categoria e FAQ.
- **Recursos ausentes:** `/static/img/bg-auth.jpg`, referenciado na página de login da loja, respondeu HTTP 404. No catálogo de atendimento, miniaturas `*_t280.jpg` do CDN falharam no navegador (`ERR_BLOCKED_BY_ORB`); uma URL representativa respondeu HTTP 404 com `Content-Type: text/html`, não imagem. A imagem do lightbox do detalhe que não possui `src` é um elemento vazio oculto até abrir a galeria e não foi classificada como imagem quebrada.
- **JavaScript/console:** não foram observadas exceções JavaScript não tratadas nas rotas navegadas. O console exibiu o aviso de CSP report-only sobre `upgrade-insecure-requests`; login e catálogo também têm os erros de recursos 404 descritos acima.
- **Movimento reduzido/teclado:** o contexto reportou `prefers-reduced-motion: reduce` ativo nas páginas testadas. O teste de Tab identificou foco, inclusive a ausência de indicador visual no botão de menu mobile; não foi realizado ensaio com tecnologias assistivas físicas.
- **Core Web Vitals:** o coletor exploratório capturou LCP/CLS, mas em uma única execução por rota, sob rede/cache não controlados e com variação expressiva entre navegações. INP não foi medido por não haver interação de usuário qualificada. Esses números não são considerados baseline nem comparação válida; registrar métricas apenas após repetir em ambiente/viewport controlados.

### Testes automatizados

- `python3 -m pytest -q tests/test_pagespeed_regressions.py` — **59 aprovados**, com o aviso conhecido do Flask-Limiter sobre armazenamento de rate limit em memória.
- `npm run lint:frontend` — aprovado sem aumento de achados: DjLint 307, ESLint 40 e semântica 143.
- O inventário, governança e testes estáticos não substituem o smoke test das telas operacionais.

### Limitações e próxima ação

A matriz permanece **parcial; P8.5 não está encerrada**. Login de administração, dashboard e cadastro de produto exigem o host/sessão autenticada do M4, indisponíveis neste navegador do Sandbox. Checkout não avançou porque a sessão pública estava sem itens e não foi criado um carrinho artificial. Corrigir o overflow no detalhe, categoria e catálogo mobile, restaurar/atualizar as imagens 404, associar label ao CEP e fornecer foco visível ao botão de menu; depois repetir a matriz e obter acesso autorizado às telas administrativas e a um checkout de teste seguro. LCP/CLS/INP devem ser repetidos sob condições controladas antes de concluir a P8.5.


## 18/12/2026 — Correções e retestes da fase P8.5

### Alterações

- No detalhe do produto, o gutter da linha principal é reduzido em mobile para alinhar as colunas à viewport. As grades de acessórios e itens relacionados foram colocadas dentro de um container, corrigindo linhas Bootstrap que ficavam fora do container em desktop e mobile.
- A paginação de categoria agora pode quebrar em múltiplas linhas em telas estreitas e usa links mais compactos no mobile.
- O cabeçalho do Catálogo de Atendimento passa a quebrar em duas linhas abaixo de 600 px. Busca, modo de atendimento e link da loja mantêm sua posição dentro da largura disponível.
- `convert_thumb_url()` deixou de montar caminhos de derivados `_t280` que podem não existir no CDN. Agora ele remove sufixos antigos e pede a imagem original ao proxy local com redimensionamento sob demanda.
- O painel lateral do login da loja usa gradientes CSS locais, sem a referência ausente `/static/img/bg-auth.jpg`.
- Foram adicionados cinco testes de regressão para thumbnails, asset de login, paginação, cabeçalho mobile e container/gutter do detalhe.

### Verificações

- `python3 -m pytest -q tests/test_pagespeed_regressions.py` — **64 aprovados**.
- `python3 -m pytest -q` — **212 aprovados**; permanece o aviso conhecido do Flask-Limiter sobre armazenamento de rate limit em memória.
- `npm run lint:frontend` — aprovado, sem aumento sobre o baseline: DjLint 307, ESLint 40 e semântica 143.
- `git diff --check` — aprovado.
- Em Chromium, as regras CSS corrigidas foram injetadas como prévia nas páginas públicas. O `scrollWidth` resultou em 1440 px para viewport de 1440 px no detalhe desktop, e 390 px para viewport de 390 px no detalhe mobile, categoria e catálogo. No Catálogo, o botão “Loja virtual” ficou dentro da viewport, entre x=260 e x=374.
- O teste do helper confirmou que tanto a URL original quanto uma URL com `_t280` geram uma chamada ao proxy local baseada no arquivo original, com `w=280&q=82`.
- O login administrativo foi validado em `https://app.m4tatica.com.br` pelo Chromium. O dashboard e o GET `/produtos/novo` responderam HTTP 200. Nenhum formulário de cadastro foi submetido ou salvo. A tentativa anterior pelo cliente HTTP recebeu 400; a navegação pelo formulário do navegador autenticou corretamente.

### Situação e pendências

As correções foram commitadas em `0ae48bf` (`fix: corrigir overflow e recursos 404 na loja`) e enviadas para `origin/main`. Nenhum deploy foi confirmado, portanto a versão pública pode continuar exibindo os problemas até a implantação. Depois do deploy, é necessário repetir o smoke test visual e confirmar que login e miniaturas deixaram de solicitar os recursos 404.

Na validação inicial, o checkout não foi exercitado porque a sessão estava sem itens e não foi criada uma transação artificial; também foram identificados o CEP de simulação sem nome acessível e a falta de foco visual no botão “Abrir Menu”. O teste do checkout e as correções desses itens estão registrados na seção seguinte. LCP/CLS/INP ainda exigem medição repetida sob condições controladas.


## 18/12/2026 — Checkout e acessibilidade pendente da P8.5

### Alterações

- O CEP da simulação de frete no detalhe do produto recebeu um `<label>` visualmente oculto, `autocomplete="postal-code"` e região de status `aria-live="polite"` para anunciar o resultado aos leitores de tela.
- O botão de menu mobile recebeu foco de teclado explícito com contorno dourado e contraste ao redor, visível em `:focus-visible` sem alterar a aparência em repouso.
- Foram adicionados testes de regressão para o nome acessível do CEP, anúncio do resultado, foco do menu e comportamento do checkout com carrinho vazio.

### Verificações

- `python3 -m pytest -q` — **215 aprovados**. A integração de checkout percorre a página, valida dados e cotação assinada, cria o pedido, valida o QR PIX e a tela de sucesso, e confirma a limpeza do carrinho usando banco SQLite de teste e gateway simulado. A recusa de cartão também é testada no servidor; não foi enviada cobrança ao Pagar.me nem criado pagamento real.
- `npm run lint:frontend` — aprovado, sem aumento sobre o baseline: DjLint 307, ESLint 40 e semântica 143.
- `git diff --check` — aprovado.

### Situação e limites

As pendências identificadas de acessibilidade foram corrigidas e protegidas por testes. O fluxo funcional foi testado com gateway simulado; a integração com uma conta Pagar.me sandbox/produção e a confirmação por webhook real não foram exercitadas. Nenhum pedido ou cobrança real foi criado. Naquele momento, a publicação (deploy) ainda não havia sido confirmada; a verificação pública posterior está registrada na seção seguinte.


## 21/12/2026 — Confirmação pública do deploy e smoke test P8.5

O deploy foi confirmado funcionalmente pela versão pública em `https://loja.m4tatica.com.br`: o HTML servido contém as correções verificáveis do CEP acessível e do foco do menu, e as páginas testadas apresentam a geometria responsiva esperada. Não foi consultado o painel do provedor; a confirmação é baseada no comportamento público, não em um identificador de release.

Foram abertas em Chromium a página inicial, categoria, detalhe de produto, Catálogo de Atendimento, login, carrinho, FAQ e checkout. As sete rotas públicas responderam HTTP 200; o checkout vazio respondeu HTTP 302 e redirecionou corretamente ao carrinho. Em viewports de 390 × 844 e 1440 × 900 px, `documentElement.scrollWidth` permaneceu igual à largura da viewport nas oito rotas. O Chromium não registrou exceções JavaScript nem falhas de requisição nas navegações. O menu mobile mostrou contorno de foco teclado de 3 px, e o campo CEP do detalhe apresentou label acessível e região de status. Trinta e seis URLs distintas de imagens do produto e do catálogo responderam como imagem HTTP 200; os ícones de pagamento também responderam HTTP 200.

O endereço legado `/static/img/bg-auth.jpg` ainda retorna HTTP 404 quando solicitado diretamente, mas não está referenciado nas páginas verificadas, portanto não constitui um recurso 404 solicitado pelo site. O checkout permaneceu sem itens e não foi criado pedido ou pagamento; seu fluxo completo já havia sido validado em testes isolados com gateway simulado. Este smoke test não mediu LCP/CLS/INP nem substitui validação com usuários de tecnologia assistiva.

## 21/12/2026 — Medições repetidas de CWV sintéticos da P8.5

### Método

- Coletadas **24 navegações** na versão pública, três repetições por combinação de rota e viewport: início, categoria de armas de fogo, detalhe de produto e Catálogo de Atendimento, em 390 × 844 e 1440 × 900 px. Todas responderam HTTP 200 e as 24 amostras produziram LCP, CLS e INP.
- Cada repetição usou um novo contexto Chromium headless, com viewport e escala de dispositivo fixos, movimento reduzido e cache isolado/frio. A emulação foi mantida em 40 ms de latência, 10 Mbps de download, 5 Mbps de upload e throttling de CPU 1,5×. A navegação aguardou `networkidle`; houve uma pausa de estabilização e uma interação benigna antes da leitura final.
- LCP, CLS e INP foram obtidos com a biblioteca oficial `web-vitals@4`, carregada temporariamente no Sandbox a partir de unpkg (HTTP 200); nenhuma dependência ou arquivo da aplicação foi alterado para medir. Para gerar uma interação observável, foi aberto/fechado o menu mobile, digitado e limpo texto de busca no desktop ou clicado o chip local “Todos” no Catálogo. Não foram enviados formulários nem alterados dados persistentes.

### Resultados — mediana de três execuções (faixa observada)

| Rota | Viewport | LCP (ms) | CLS | INP sintético (ms) |
|---|---:|---:|---:|---:|
| Início | 390 × 844 | 7.316 (5.484–13.112) | 0,000 (0,000–0,000) | 40 (32–40) |
| Categoria | 390 × 844 | 16.724 (15.712–16.796) | 0,000 (0,000–0,000) | 24 (24–24) |
| Produto | 390 × 844 | 4.952 (1.636–6.588) | 0,000 (0,000–0,000) | 24 (24–24) |
| Catálogo | 390 × 844 | 3.580 (3.248–5.940) | 0,001 (0,000–0,001) | 8 (8–8) |
| Início | 1440 × 900 | 10.240 (4.916–17.068) | 0,000 (0,000–0,000) | 40 (32–40) |
| Categoria | 1440 × 900 | 2.320 (1.620–7.608) | 0,000 (0,000–0,000) | 16 (16–16) |
| Produto | 1440 × 900 | 2.076 (1.916–11.232) | 0,000 (0,000–0,000) | 16 (16–16) |
| Catálogo | 1440 × 900 | 3.404 (3.268–4.952) | 0,000 (0,000–0,001) | 8 (8–8) |

### Interpretação e limites

O CLS sintético ficou entre 0 e 0,001 em todas as amostras. Pela referência de campo do Core Web Vitals, LCP acima de 2.500 ms não atinge o limite “bom”: a mediana da categoria mobile foi 16.724 ms; início mobile, 7.316 ms; detalhe mobile, 4.952 ms; início desktop, 10.240 ms; e Catálogo mobile/desktop, 3.580/3.404 ms. A categoria desktop (2.320 ms) e o detalhe desktop (2.076 ms) ficaram abaixo do limite na mediana, mas tiveram execuções individuais muito mais lentas, mostrando variação relevante. Os INPs observados (8–40 ms) descrevem somente as interações automatizadas escolhidas.

Estas são **medições sintéticas locais de laboratório**, não percentis de usuários reais nem CrUX/field data. O INP oficial de campo é avaliado no percentil 75 de visitas elegíveis; uma interação automatizada por carregamento não o substitui. O navegador headless, a máquina do Sandbox, a rede pública e a baixa amostragem (n=3 por célula) também limitam generalização, e as faixas largas indicam variabilidade. Portanto, os resultados servem como sinal para priorizar investigação de LCP — especialmente categoria e início — e não como prova isolada de desempenho em produção para todos os usuários.

### Resultado e situação

Coleta completada sem erros de navegação ou valores ausentes nas 24 amostras. Nenhuma alteração de código da loja foi feita nesta etapa. O registro foi atualizado localmente; **não foi feito commit nem push**, pois não havia autorização específica para publicar estas novas medições.


## 21/12/2026 — Otimização da prioridade de imagens LCP

### Diagnóstico

A instrumentação de Chromium associou o candidato LCP da página de categoria à imagem do primeiro card de produto. O card compartilhado marcava todas as imagens como `loading="lazy"`, inclusive a primeira imagem visível no início da listagem. Na página inicial, a imagem do banner já usa preload responsivo de alta prioridade; entretanto, o template-base também fazia preload global do logo com `fetchpriority="high"`, competindo desnecessariamente com o conteúdo principal em todas as rotas. As navegações de diagnóstico tiveram variação de TTFB/rede, portanto não são usadas como comparação antes/depois.

### Alterações

- Criado o bloco Jinja `critical_preloads` no `<head>` para que páginas possam anunciar recursos LCP específicos.
- A categoria agora emite preloads responsivos para até as três primeiras imagens, usando as mesmas larguras 160/280 px e `sizes` do `srcset` dos cards.
- As imagens dos três primeiros cards da categoria recebem `loading="eager"` e `fetchpriority="high"`; as demais continuam lazy, preservando carregamento sob demanda.
- Removido o preload global de alta prioridade do logo. O logo continua no HTML e será solicitado normalmente; o preload responsivo já existente do banner da página inicial foi mantido.
- Adicionados testes de regressão para o bloco de preload, os candidatos iniciais, a prioridade condicional e a ausência do preload global do logo.

### Validação e limites

- `python3 -m pytest -q tests/test_pagespeed_regressions.py` — **68 aprovados**, com o aviso conhecido do Flask-Limiter em armazenamento de teste em memória.
- Parsing Jinja de `base.html`, `categoria.html` e `_card_produto.html` — aprovado.
- `git diff --check` — aprovado.
- O código ainda não foi implantado. A nova medição de LCP em página pública só pode ser comparada depois do deploy; não foi alegada melhoria numérica antes dessa etapa.
- O usuário autorizou commit e push em 21/12/2026; a publicação desta implementação na branch `main` está incluída nesta entrega. O envio ao GitHub não executa, por si só, o deploy do provedor; a comparação pública de LCP dependerá da implantação.


## 21/12/2026 — Redução de consultas e materialização em páginas públicas

### Diagnóstico e alterações

- A busca pública `/api/produtos/buscar` podia acessar `categoria` e `calibre_rel` com carregamento lazy dentro do loop de até 20 resultados, resultando em consultas adicionais por produto. A consulta agora usa `joinedload` para ambos os relacionamentos. Foi adicionado teste funcional com três categorias e calibres distintos: serialização completa em **uma consulta SELECT**, sem crescimento de queries por resultado.
- Os filtros da página de categoria carregavam coleções de todos os produtos de cada marca e calibre com `subqueryload`, embora o template só precisasse do nome do calibre e da contagem da marca. Marcas agora recebem contagens agregadas pelo banco, preservando a contagem total exibida antes; calibres são carregados sem hidratar a coleção de produtos. A view recebe tuplas marca/contagem e usa chaves de cache `v2` para não reutilizar o formato antigo durante a transição. Resultados vazios também passam a ser reconhecidos como cache válido (`is None`).

### Validação e entrega

- Testes focalizados de Pagespeed e consultas — **70 aprovados**.
- Suíte completa `python3 -m pytest -q` — **219 aprovados**, com um aviso conhecido do Flask-Limiter sobre armazenamento de rate limit em memória.
- `npm run lint:frontend` — aprovado, sem novos achados sobre o baseline; `py_compile` e `git diff --check` — aprovados.
- O código desta otimização requer o deploy da aplicação para refletir-se no site público; não foram alegadas reduções numéricas de latência sem medição após a publicação.
- Conforme autorização recorrente do usuário em 21/12/2026, as alterações e este registro serão commitados e enviados para `main`; o push não equivale a deploy.


## 21/12/2026 — Auditoria de cobertura CSS e custo de scripts da loja

### Escopo e medições

Foi feita uma inspeção laboratorial em Chromium headless, viewport mobile de 390 × 844 px, nas páginas públicas de início, categoria e detalhe de produto, além de inspeção dos recursos JavaScript no detalhe. Esta amostra representa apenas as rotas/estados visitados e não é dado de campo (CrUX/RUM) nem substitui uma medição após deploy.

- `bootstrap.min.css`: **232.911 bytes decodificados** em cada página e cerca de **33.205 bytes codificados** transferidos em acesso sem cache; regras usadas na renderização inicial: home **18.046 bytes (7,7%)**, categoria **22.676 bytes (9,7%)** e detalhe **21.165 bytes (9,1%)**.
- `bootstrap-icons-loja.css`: **4.066 bytes**, com cobertura observada de **22,6%** na home, **24,5%** na categoria e **35,7%** no detalhe. O subconjunto já é pequeno e sua cobertura inicial não inclui todos os ícones/estados que podem surgir após interação.
- `loja-card.css`: **3.247 bytes**, dos quais **2.825 (87,0%)** tiveram uso observado em cada rota. `m4-tokens.css` teve 99,8% observado; `p6-navigation.css`, 21,6%.
- No detalhe, o bloco inline específico de galeria, zoom e frete contém **12.980 caracteres**. Os scripts externos globais (`bootstrap.bundle`, `cart-handler` e RUM, quando habilitado) já usam `defer`; GTM já é postergado para `load`/interação.
- Um carregamento público medido no detalhe reportou `DOMContentLoaded` em 6.472 ms e `load` em 6.569 ms. Esses tempos incluem rede/servidor e variabilidade do ambiente, não isolam custo de JavaScript nem constituem comparação antes/depois; não se atribui esse atraso ao bloco inline.

### Decisão técnica

Não foi removido CSS do Bootstrap nem adiado/externalizado o JavaScript inline nesta rodada. A cobertura de regras da primeira renderização não captura com segurança dropdowns, modais, toast, offcanvas, estados dinâmicos, responsividade e interações da galeria. Uma poda baseada somente nestes percentuais poderia causar regressão visual/funcional. O Bootstrap também já é transferido comprimido; qualquer substituição por subconjunto requer cobertura de toda a loja e testes dos estados interativos em viewports desktop e mobile. O script da galeria liga eventos a elementos do DOM e altera estado acessível/visual; movê-lo ou adiá-lo sem teste de interação poderia introduzir janela sem resposta. Assim, esta etapa foi mantida como auditoria, sem alteração de código de produção.

### Próximos passos

A próxima intervenção deve primeiro ampliar a coleta de cobertura para páginas e estados completos da loja e mapear classes geradas dinamicamente; depois poderá ser avaliada uma folha Bootstrap reduzida com testes visuais/funcionais de navegação, busca, carrinho, toast, galeria/zoom e frete. Também será necessário distinguir tempos de servidor/rede da execução no navegador e repetir medições comparáveis após deploy. O push deste registro não implica deploy nem alteração pública da aplicação.


## 21/12/2026 — Cobertura CSS ampliada por viewport e estados interativos

### Método e escopo

A coleta foi repetida em Chromium headless nas rotas públicas de início, `/categoria/armas-de-fogo` e detalhe do produto Taurus TX38TPC, em mobile **390 × 844 px** e desktop **1440 × 1000 px**. As seis navegações retornaram HTTP 200. Em cada amostra, a página foi percorrida até o fim para ativar conteúdo abaixo da dobra e regras responsivas; a coleta de regras usadas acumulou a renderização e as interações executadas. As porcentagens abaixo são bytes/ranges de regras CSS usados pelo Chromium nessas amostras, não proporção universal de seletores nem cobertura completa do site.

### Interações cobertas

- Início/categoria/detalhe: menu mobile abre e fecha, busca recebe foco e consulta `taurus` para ativar sugestões; a página é percorrida verticalmente.
- Categoria: controle de ordenação recebe foco; o offcanvas de filtros foi aberto e fechado, com confirmação do estado Bootstrap `.show` por evento DOM. O clique de ponteiro automatizado teve timeout, portanto não se usa esse ensaio como comprovação de acionamento físico por toque.
- Detalhe: troca de miniatura; abertura do lightbox, atalhos `+` e `ArrowRight`, e fechamento por `Escape`; modal de parcelas aberto/fechado no desktop; CEP inválido (`123`) mostra a mensagem de validação sem fazer chamada de cálculo.
- Desktop: hover no menu de navegação. Não foram acionados favoritos, carrinho, compra, checkout ou gravações de dados.

O modal de parcelas não foi confirmado no viewport mobile e foi excluído como estado mobile coberto. O estado inválido de frete foi confirmado no mobile via evento DOM, e no desktop por interação do navegador. Não houve erros JavaScript de página nos cenários concluídos.

### Cobertura observada do Bootstrap global

| Rota | Mobile 390 × 844 | Desktop 1440 × 1000 |
|---|---:|---:|
| Início | 21.466 / 232.911 bytes (**9,2%**) | 22.881 / 232.911 (**9,8%**) |
| Categoria | 26.252 / 232.911 (**11,3%**) | 27.072 / 232.911 (**11,6%**) |
| Detalhe | 27.531 / 232.911 (**11,8%**) | 29.729 / 232.911 (**12,8%**) |

As folhas específicas também tiveram cobertura abaixo do total em vários estados. `loja-card.css` ficou entre **85,3% e 87,0%**; `m4-tokens.css`, em **99,8%**; e `p6-navigation.css`, em **21,6%**. A folha reduzida `bootstrap-icons-loja.css` ficou entre **21,7% e 42,5%**, dependendo da rota e viewport. CSS inline da home teve **47,4%–58,1%**; na categoria, **55,5%–58,0%**; e no detalhe, **55,5%–68,3%**. Essas diferenças reforçam que a cobertura varia com layout e estado.

### Conclusão e próximo passo

A cobertura interativa do Bootstrap aumentou de **7,7%–9,7%** na amostra de renderização inicial para **9,2%–12,8%** após rolagem e interações testadas. Ainda não é seguro remover regras: a amostra cobre somente três páginas, não todos os templates públicos, breakpoints, estados de autenticação, promoções, notificações, menus, carrinho e combinações de filtros. Não houve alteração de código de produção. Antes de qualquer poda, deve-se mapear classes dinâmicas nos templates/JavaScript, ampliar a amostra a todos os tipos de página e adicionar comparação visual/funcional; manter o CSS atual é a decisão de menor risco nesta rodada.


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

A alteração é restrita às páginas que herdam a base da loja, incluindo cliente e carrinho; não altera os assets administrativos nem de impressão. A equivalência visual foi testada nas principais rotas públicas e estados selecionados, mas páginas de conta que exigem sessão real não foram homologadas visualmente. O commit foi enviado para `main`; isso não publica a mudança no site. O comportamento público e a transferência real do novo arquivo dependem de deploy e smoke test posterior.


## 21/12/2026 — Correção do bloqueio de inicialização do deploy

### Diagnóstico e correção

Os deploys automáticos dos commits `a7cb966` e `955d0c3` tiveram build Docker concluído, mas não iniciaram a aplicação porque o `flask db upgrade` falhou ao avançar de `20261211_codigos_produto` para `20261217_campos_sinarm_cliente_arma`. Os logs do Render confirmaram a operação `UPDATE alembic_version ...` e o erro PostgreSQL `value too long for type character varying(32)`: o ID tinha 35 caracteres, acima do limite da coluna padrão do Alembic.

O identificador foi reduzido para `20261217_sinarm_fields` (22 caracteres), preservando a revisão anterior e todas as operações `upgrade()`/`downgrade()` da migration. A falha registrada ocorreu ao atualizar a versão depois da execução da migration; no PostgreSQL, a execução transacional falha com o update, evitando deixar a revisão marcada parcialmente aplicada. Foi adicionado teste que verifica que todos os IDs de revisão do repositório cabem no limite de 32 caracteres. Nenhuma alteração manual ou destrutiva no banco de produção foi feita.

### Estado da publicação e smoke test

A correção foi enviada no commit `f0cbeef` e o deploy automático `dep-dckm4rs9v7es73c6k29g` está **live**. O log do Render confirmou a atualização de `20261211_codigos_produto` para `20261217_sinarm_fields` sem o erro de truncamento. No domínio público `https://loja.m4tatica.com.br`, home, categoria e detalhe de produto responderam HTTP 200 e referenciaram `/static/vendor/bootstrap/bootstrap-store.min.css`; o arquivo respondeu HTTP 200 como `text/css`, com 80.042 bytes e SHA-256 `249b4f4287d2c94d7e68a5aa51cffeefe5f8471f03a2559db4ed3620b8802700`, idêntico ao arquivo versionado. No host do serviço `https://precificador-m4.onrender.com`, a raiz segue o fluxo administrativo de `/dashboard` para `/login` (não é a rota da vitrine); o mesmo asset estático respondeu HTTP 200 com hash idêntico. Assim, a otimização está publicada e o smoke HTTP das rotas públicas e do asset passou.


## 21/12/2026 — Reavaliação sintética de LCP, CLS e INP após otimizações

### Método

Foram coletadas **24 navegações válidas**, três por combinação de quatro rotas (início, categoria, produto e Catálogo de Atendimento) com viewports **390 × 844** e **1440 × 900 px**. As rotas responderam HTTP 200. Foi usada instrumentação `web-vitals@4` em Chromium headless, contexto/cache isolado, movimento reduzido, latência emulada de 40 ms, download de 10 Mbps, upload de 5 Mbps e throttling de CPU 1,5×. A navegação aguardou `networkidle`, 1,2 s de estabilização, uma interação benigna e mais 1 s antes da leitura. No Catálogo, a interação foi digitar e limpar o campo de busca, sem submeter formulário. Uma navegação de desktop do Catálogo excedeu o timeout de `networkidle` e foi substituída por uma repetição válida; a tentativa incompleta não entrou na amostra final.

### Resultados — mediana (faixa das três amostras)

| Rota | Viewport | LCP (ms) | CLS | INP sintético (ms) |
|---|---|---:|---:|---:|
| Início | 390 × 844 | 2.116 (1.728–2.920) | 0,000034 (0,000034–0,000034) | 32 (24–40) |
| Início | 1440 × 900 | 4.176 (1.512–4.468) | 0,000003 (0,000003–0,000003) | 24 (24–40) |
| Categoria | 390 × 844 | 2.244 (1.668–3.892) | 0,000051 (0,000051–0,000051) | 24 (24–24) |
| Categoria | 1440 × 900 | 1.768 (1.460–5.340) | 0,000005 (0,000005–0,000005) | 16 (16–16) |
| Produto | 390 × 844 | 1.844 (1.656–16.764) | 0,000043 (0,000043–0,000043) | 24 (24–24) |
| Produto | 1440 × 900 | 1.728 (1.664–6.136) | 0,000003 (0,000003–0,000003) | 16 (16–16) |
| Catálogo | 390 × 844 | 5.276 (3.296–6.352) | 0,000168 (0,000168–0,000678) | 16 (16–24) |
| Catálogo | 1440 × 900 | 5.744 (3.320–7.412) | 0,001116 (0,000195–0,001312) | 40 (24–48) |

### Leitura e limites

Pelos limites usuais de CWV, CLS (≤ 0,1) e os INPs sintéticos observados (16–48 ms; abaixo de 200 ms) ficaram em faixa boa nas amostras. Cinco das oito medianas de LCP ficaram abaixo de 2.500 ms. O Catálogo permaneceu acima desse limite em mobile e desktop (5.276/5.744 ms); a home desktop também excedeu (4.176 ms). Houve ampla variação entre repetições, incluindo um LCP de 16.764 ms no detalhe mobile e 6.136 ms no detalhe desktop.

Em comparação descritiva com a rodada sintética anterior, as medianas de LCP caíram na home mobile (7.316 → 2.116 ms), categoria mobile (16.724 → 2.244 ms), detalhe mobile (4.952 → 1.844 ms), home desktop (10.240 → 4.176 ms), categoria desktop (2.320 → 1.768 ms) e detalhe desktop (2.076 → 1.728 ms). No Catálogo subiram (mobile 3.580 → 5.276 ms; desktop 3.404 → 5.744 ms). A medição anterior foi feita antes de um conjunto de otimizações de imagem, prioridade LCP, consultas e CSS; portanto, não se atribui causalidade isolada à redução de CSS. A interação diferente no Catálogo limita a comparação do INP; a variabilidade de rede e as faixas observadas limitam a comparação do LCP.

Esta rodada é **laboratório sintético local**, não CrUX/RUM, não representa o percentil 75 de usuários reais e não substitui testes em dispositivos/rede de campo. O INP observado descreve somente as interações automatizadas selecionadas. Nenhum código da aplicação foi alterado nesta coleta.


## 21/12/2026 — Investigação causal de LCP no Catálogo de Atendimento

### Método e escopo

Foram realizadas 12 navegações públicas via Chromium/CDP: Catálogo mobile e desktop, home desktop e detalhe mobile, três repetições por combinação. O perfil emulado foi 40 ms de latência, 10 Mbps de download, 5 Mbps de upload e CPU 1,5×; todas as rotas retornaram HTTP 200. A decomposição separa TTFB do documento, atraso até iniciar a imagem LCP, duração do recurso e atraso entre o fim do recurso e a pintura LCP. Uma segunda coleta focada em seis navegações do Catálogo confirmou o comportamento intermitente e capturou estilos ancestrais e screenshots temporais.

### Decomposição causal — medianas das três amostras (ms)

| Rota | Viewport | LCP | TTFB do documento | Atraso até iniciar recurso LCP | Duração do recurso LCP | Atraso de renderização pós-recurso |
|---|---|---:|---:|---:|---:|---:|
| Catálogo | 390 × 844 | 3.748 | 3.362 | 36 | 58 | 167 |
| Catálogo | 1440 × 900 | 6.964 | 3.836 | 95 | 54 | 2.979 |
| Home | 1440 × 900 | 5.936 | 5.288 | 21 | 87 | 296 |
| Detalhe de produto | 390 × 844 | 2.016 | 1.443 | 21 | 73 | 487 |

As medianas dos componentes são calculadas separadamente e, por isso, não necessariamente somam a mediana do LCP. No Catálogo desktop houve forte dispersão entre as três amostras: atraso pós-recurso de 2.979 ms, 4.120 ms e 156 ms.

### Elementos LCP e downloads

No Catálogo mobile/desktop, o candidato LCP foi a foto do primeiro destaque, Pistola Taurus TX38TPC, servida por `/catalogo/image-proxy/...jpg?w=280&q=82`. O `<img>` está eager, mas com prioridade `auto`; os três primeiros cards SSR são eager e os demais lazy. A imagem tem aproximadamente 3,7 KB codificados e iniciou normalmente 35–203 ms após a resposta do documento, terminando em 51–54 ms na maioria das amostras; uma repetição mobile teve duração de 1.309 ms.

Na home desktop, o LCP foi o banner `fire-eagle-dark300-m4tatica.webp?w=1200&q=82`, eager/high; o atraso de início ficou em 19–26 ms e a duração em 82–1.724 ms. No detalhe mobile, foi a imagem principal `...jpg?w=800&q=82`, eager/high, com cerca de 27 KB codificados, atraso de início de 20–44 ms e duração de 65–74 ms. Nessas duas rotas, o TTFB do documento é maior que os intervalos de descoberta da imagem.

### Causa comprovada do LCP alto no Catálogo desktop

Em duas das três amostras desktop lentas, a imagem LCP já havia terminado de baixar, mas a folha de estilos `/static/vendor/bootstrap-icons/bootstrap-icons-loja.css`, incluída em `app/catalogo/templates/catalogo/base.html:18` como `<link rel="stylesheet">` no `<head>`, continuava pendente. O link não possui carregamento diferido nem atributo `media`, portanto é render-blocking. A folha contém somente definições/subconjunto de ícones Bootstrap e `@font-face` com `font-display: swap`; não fornece o estilo essencial da imagem ou dos cards.

Na primeira amostra, o CSS iniciou em 3.854 ms e terminou em 6.865 ms (transferência comprimida de 1.320 bytes); o LCP ocorreu em 6.964 ms, cerca de 99 ms depois. Na segunda, o CSS iniciou em 4.273 ms e terminou em 8.815 ms; a foto LCP já terminara em 4.788 ms, e o LCP ocorreu em 8.908 ms, cerca de 93 ms após o CSS. A correlação temporal confirma que a espera da folha bloqueadora explica o atraso de renderização de aproximadamente 3–4 s, não o tamanho da imagem. Na amostra rápida, em que o CSS não figurou entre os recursos lentos, o atraso de renderização foi 156 ms.

A inspeção temporal não mostrou `opacity`, `visibility`, `animation`, `transform` ou overlay ocultando os ancestrais do card; os cards já estavam visíveis nos screenshots em DOMContentLoaded. O observador de long tasks não encontrou bloqueio recorrente de JavaScript (uma tarefa de 55 ms em três navegações). Esses dados são coerentes com a folha de estilos bloqueadora como causa principal da diferença intermitente de pintura.

### TTFB e limites de atribuição

O TTFB/serverWait elevado atravessa as quatro combinações investigadas: medianas de 3.362 ms no Catálogo mobile, 3.836 ms no Catálogo desktop, 5.288 ms na home desktop e 1.443 ms no detalhe mobile. Assim, o download da imagem não explica a demora antes da resposta HTML. O serviço Render consultado estava no plano Free, região Oregon, com uma instância; o deploy `dep-dckmi8m0tbcc73e2fc90` ficou live às 18:01:24Z e as coletas diagnósticas ocorreram depois, entre 18:07Z e 18:14Z. Não foi possível confirmar cold start: os logs pesquisáveis não expuseram request logs e as métricas HTTP vieram vazias. As páginas públicas passam por Cloudflare e o HTML foi observado como `DYNAMIC`; os dados disponíveis não isolam espera de CDN, origem/worker Flask, banco ou cache de estáticos.

A rota SSR do Catálogo executa consultas de calibres, destaques, lançamentos e promoções (`app/catalogo/routes.py:242–320`), que merecem medição de tempo individual, mas não há profiling SQL que prove contribuição específica. Como home e detalhe também têm TTFB alto, não se atribui o problema do documento somente às consultas do Catálogo.

### Situação ao fim da investigação

Ao fim da investigação, ainda não havia alteração de código. A recomendação foi remover `bootstrap-icons-loja.css` do caminho crítico de pintura, preservando fallback sem JavaScript, e repetir medições desktop/mobile. Essa correção foi aplicada na etapa seguinte; a investigação de TTFB Flask/SQL e cache permanece separada, sem atribuição causal adicional.

### Correção aplicada: carregamento não bloqueante dos ícones

Em `app/catalogo/templates/catalogo/base.html`, o link de `bootstrap-icons-loja.css` no `<head>` foi convertido de stylesheet render-blocking para `rel="preload"`/`as="style"`, com prioridade baixa e promoção a `rel="stylesheet"` após o download. O documento mantém um link stylesheet dentro de `<noscript>` para usuários sem JavaScript. A CSP vigente permite o handler inline usado pelo padrão; a folha reduzida contém ícones e fonte com `font-display: swap`, não estilos críticos dos cards ou da imagem LCP.

Foi ampliado `tests/test_pagespeed_regressions.py` para exigir preload de baixa prioridade, promoção após o carregamento e fallback sem JavaScript, prevenindo regressão para um stylesheet bloqueante. Validação local: `pytest -q tests/test_pagespeed_regressions.py` — 68 testes passaram; `pytest -q` — 224 testes passaram; `git diff --check` passou sem erros. A suíte completa apresentou um aviso já existente do Flask-Limiter sobre armazenamento em memória no contexto de teste.

O commit `f05b3e8` foi publicado em `main`; o deploy Render `dep-dckn4ok9v7es73c8jei0` ficou live em 2026-12-21 18:40:37Z. O smoke test em `https://loja.m4tatica.com.br/catalogo/` retornou HTTP 200, título correto e ícones carregados; a folha de ícones retornou HTTP 200 nas seis amostras. O teste adicional com JavaScript desabilitado também retornou 200 e confirmou o stylesheet de `<noscript>` e o pseudo-elemento do ícone Bootstrap.

Após o deploy, foram feitas seis navegações públicas com Chromium, perfil emulado de 40 ms RTT, 10 Mbps de download, 5 Mbps de upload e CPU 1,5×, em três repetições por viewport (390×844 mobile e 1440×900 desktop), com cache desabilitado. LCP mobile: 3.668, 3.788 e 10.352 ms (mediana 3.788 ms); LCP desktop: 2.808, 4.660 e 10.168 ms (mediana 4.660 ms, ante 6.964 ms na coleta causal anterior, redução indicativa de 33,1%). Na terceira amostra mobile, o LCP ocorreu em 10.352 ms enquanto o CSS de ícones só terminou em 14.217 ms (3.865 ms depois), confirmando que a folha já não bloqueia a pintura. Os TTFB medianos desta rodada foram 3.444 ms mobile e 4.469 ms desktop; portanto a alteração não resolve a espera do documento, e o LCP mobile permaneceu próximo da mediana anterior de 3.748 ms. As rodadas são amostras independentes, não um experimento A/B controlado; os valores de LCP continuam sujeitos à dispersão de TTFB. O console mostrou apenas o aviso CSP Report-Only já existente sobre `upgrade-insecure-requests`, sem erros JavaScript da página.

Conclusão: a correção do caminho crítico está implantada e o comportamento não bloqueante foi observado em produção; a causa interna do TTFB permanece não isolada e deve ser investigada separadamente, sem atribuição automática a banco, Cloudflare ou cold start.

## 21/12/2026 — Instrumentação inicial de TTFB por requisição

### Implementação

Foi criado `app/telemetry.py` e integrada à fábrica Flask em `app/__init__.py`. A medição começa antes da inicialização dos hooks das extensões e o hook de telemetria é registrado primeiro para executar por último no ciclo `after_request`, após compressão e cabeçalhos. Cada evento estruturado `request_telemetry` registra um ID aleatório local, método, endpoint e regra Flask normalizada, status, duração total, contagem e duração agregada de execuções SQL, tempos/status/erros por rótulo de chamadas HTTP externas e o tempo residual (`other_ms`). Não inclui path com valores, query string, endereço IP, usuário, statement SQL, parâmetros, URL externa, headers, payloads nem mensagens de exceção. A primeira inspeção de logs revelou emissão duplicada pelo handler padrão do Flask além dos handlers já configurados; `configure_logging` agora remove esse handler padrão, preservando os handlers explícitos e evitando duplicação desnecessária.

Os listeners SQLAlchemy são instalados uma única vez no tipo Engine e acumulam apenas número/duração do cursor por requisição. O wrapper `timed_external_request` mede as chamadas `requests` identificadas para image CDN, Melhor Envio, Brevo, Groq/LLM, OCR.Space, ViaCEP e ReceitaWS. Rótulos de serviço são constantes no código; fora de um contexto de requisição, chamadas não geram evento de telemetria HTTP.

Para limitar volume de logs, requisições abaixo do limiar são amostradas por `M4_REQUEST_METRICS_SAMPLE_RATE` (padrão 0,1); todas as acima do limiar `M4_SLOW_REQUEST_MS` (padrão 1.500 ms) geram evento. A coleta ocorre no lado Flask até o fim dos hooks de resposta; não expõe métricas em cabeçalho `Server-Timing` nem no corpo da resposta. A escrita de logs é síncrona e tem algum custo, reduzido pela amostragem; a própria operação de log não está incluída em `duration_ms`.

### Cobertura e validação

Foi adicionado `tests/test_request_telemetry.py` para verificar agregação de SQL e chamada HTTP simulada, garantir que identificadores, query string, token e dado de payload sintético não aparecem no log e evitar regressão do handler duplicado. Os testes direcionados de telemetria, OCR, páginas/performance e checkout passaram (92 testes); `pytest -q` passou com 225 testes após a correção dos handlers, incluindo o teste de telemetria. `compileall` e `git diff --check` passaram; permanece um aviso do Flask-Limiter sobre armazenamento de limites em memória durante os testes.

### Limites para interpretação

`sql_ms` mede o tempo dentro da execução do cursor, não espera para obter conexão do pool, materialização/conversão ORM ou lógica posterior; esses custos permanecem em `other_ms`. `other_ms` também agrega serialização, renderização, lógica Flask e dependências não cobertas pelo wrapper (por exemplo, SDKs de storage, SMTP e outros clientes sem `requests`). Portanto a telemetria separa SQL executado e integrações HTTP selecionadas, mas não prova sozinha qual subetapa do residual é responsável. Não registra microtempos por consulta para evitar volume e exposição de SQL; se os agregados indicarem SQL dominante, a próxima etapa pode adicionar profiling temporário por amostra com identificador de consulta não sensível.

### Primeira observação em produção

O commit `383e051` ficou live no Render em 2026-12-21 19:38:09Z. Após requisições públicas controladas, os logs confirmaram eventos por endpoint. Em uma navegação de `catalogo.index`, o tempo Flask foi 2.990,7 ms, com 7 execuções de cursor somando 2.449,9 ms (~82% do total instrumentado) e `other_ms` de 540,8 ms. Uma amostra de `carrinho.index` levou 3.206,8 ms (7 consultas; SQL 2.106,5 ms; residual 1.100,2 ms), e uma de `sitemap_at_root` levou 2.104,1 ms (3 consultas; SQL 1.160,7 ms). Uma solicitação inicial de login teve 2.251,6 ms, dos quais 1.988,6 ms em seis execuções de cursor; requisições subsequentes tiveram duração menor. São observações pontuais e não percentis nem prova de qual consulta específica é lenta, mas indicam que SQL executado contribui de forma importante em algumas rotas e merece profiling por consulta como próximo passo.

O teste público teve respostas HTTP 200 em home, Catálogo e detalhe durante a rodada inicial, mas uma checagem posterior isolada do Catálogo retornou 502 do Cloudflare sem evento Flask correspondente no intervalo consultado. O episódio é indeterminado e não permite atribuir causa ao proxy, à origem ou ao app; repetir smoke test e correlacionar horário/edge logs se voltar a ocorrer.

O código da instrumentação e registro foi commitado/pushado como `383e051`; a limpeza adicional do handler duplicado e a inclusão dos resultados de produção permanecem em alterações locais nesta atualização do registro. Depois de publicadas, a próxima ação é acompanhar amostras por rota e, com o dado inicial de SQL elevado no Catálogo, identificar as consultas dominantes com profiling temporário controlado. Ainda não se atribui causa a cold start, Cloudflare ou consulta individual.


### Atualização da investigação do HTTP 500 e disponibilidade (21/12/2026)

A checagem pública de `https://loja.m4tatica.com.br/catalogo/` que retornou HTTP 500 por volta de 19:45:32Z chegou à aplicação: os logs do Render, às 19:45:28Z, registram falha ao criar conexão SQLAlchemy/psycopg com `psycopg.errors.ConnectionTimeout: connection timeout expired`. A linha do tempo relaciona temporalmente a resposta 500 ao timeout de conexão ao banco; não há evidência de falha na instrumentação como causa. A falha é de estabelecimento de conexão, antes de qualquer conclusão sobre uma consulta lenta específica.

A instância `srv-d31ha6vfte5s73cak8sg-c8lw2` voltou a emitir o mesmo erro de conexão por volta de 19:46:26Z. O histórico do serviço registra `server_failed` com saída não zero em 19:44:54Z (código 3), 19:45:36Z e 19:46:31Z (código 1); os logs também mostram que a instância deixou de apresentar porta HTTP aberta. O deploy `dep-dcko2hs9v7es738lpg6g` (commit `571c809`) consta como concluído com sucesso às 19:44:20Z, mas isso não equivale a disponibilidade estável da aplicação. Uma nova checagem pública do Catálogo terminou em timeout de leitura do cliente, então não se repetiu tráfego enquanto a instância apresentava falhas.

O serviço Render não está suspenso, mas a configuração consultada não tem health-check path e as métricas de contagem de instâncias/requisições/latência retornaram séries vazias para a janela. A listagem de Postgres do workspace não encontrou banco gerenciado pelo Render; portanto, a telemetria disponível não identifica nem comprova o estado do provedor externo usado pela aplicação. A causa imediata do HTTP 500 está identificada como timeout ao conectar ao PostgreSQL; a causa subjacente (indisponibilidade do provedor, rede/egress, endpoint ou outra condição de conectividade) permanece indeterminada e requer verificação do provedor/ambiente de banco.

Como a aplicação não manteve disponibilidade suficiente após o deploy, não foi possível confirmar em regime estável a unicidade dos eventos `request_telemetry` depois de remover o handler padrão do Flask. O registro anterior que indicava a limpeza como ainda local ficou superado: a correção está no commit publicado `571c809`. Não se considerou concluído o smoke test final nem se declarou o serviço saudável; o 502 anterior de 19:40:59Z também continua sem causa determinada. Próximos passos: verificar conectividade e estado do banco no provedor externo, aguardar estabilidade do serviço, então repetir um smoke test único e conferir que cada evento de telemetria aparece uma vez. As medições de SQL anteriores continuam sendo um sinal para profiling posterior, mas não explicam o timeout de conexão observado neste incidente.


## 22/12/2026 — Homologação isolada do Precificador M4 na VM Oracle

### Arquitetura e implantação

Foi preparado na VM Oracle `m4tatica` (Ubuntu 24.04.5, ARM64/aarch64, 2 vCPU e 11 GiB RAM) um ambiente de homologação separado para o Precificador M4. O código foi implantado em `/opt/precificador-m4-homolog` no commit `e24c1b36c25828eb24406a2e414a34a9c9a85061`; as dependências Python foram instaladas em venv ARM64. Também foram instalados Poppler e Tesseract com os idiomas inglês e português.

A aplicação roda como serviço `precificador-m4-homolog.service`, habilitado para inicialização e ativo na verificação final, com usuário de sistema próprio, um worker Gunicorn e bind exclusivamente em `127.0.0.1:18080`. O arquivo de ambiente é restrito ao root (`0600`) e contém chave Flask exclusiva e configuração do banco de homologação; nenhum segredo foi incluído neste registro.

Foi criado o cluster PostgreSQL 16 `m4homol`, com diretório de dados `/var/lib/postgresql/16/m4homol`, porta `5433` e listener somente em `127.0.0.1`. Ele hospeda apenas o banco e role `precificador_m4_homol`. A migração Alembic chegou à revisão `20261217_sinarm_fields`. Trata-se de outro cluster/processo PostgreSQL, com diretório e porta distintos do cluster preservado `16/main` na porta `5432`.

### Preservação do ambiente existente

A verificação final encontrou `16/main` e `16/m4homol` online em diretórios separados. O cluster `main` respondeu `SELECT 1` e continua contendo `inteligencia_cnpj`, `m4_atendimento` e `whatsapp_ia`; a aplicação Inteligência CNPJ e o volume `/dados/cnpj` não foram alterados. A homologação usa banco recém-criado, sem importar dump, dados de clientes ou conteúdo de produção.

Não foram alterados Caddy, DNS, Cloudflare, firewall, rotas públicas, variáveis ou banco do Render. A aplicação de homologação e os dois clusters estão escutando somente em loopback; não existe, nesta etapa, URL pública nem acesso pelo navegador do usuário. Nenhuma requisição pública foi feita como parte desta validação.

### Validação

No checkout de desenvolvimento, atualizado até `e24c1b3`, a suíte completa apresentou 225 testes aprovados e um aviso preexistente do Flask-Limiter sobre armazenamento de limites em memória. Na VM ARM64, a execução resultou em 223 testes aprovados e dois testes de governança do frontend não executados com sucesso porque o executável `node` não está instalado: `test_active_alerts_and_pdv_scripts_are_included_and_parse` e `test_prioritized_image_templates_render_reserved_slots_and_lazy_images`. Ambos dependem de Node para analisar scripts/templates; Node não é requisito do runtime Flask e não foi instalado no host.

Smoke tests GET locais retornaram HTTP 200 em `/catalogo/` (57.470 bytes), `/login` (3.693 bytes) e `/sitemap.xml` (355 bytes). Para `/login` e `/sitemap.xml`, os tempos totais de loopback foram aproximadamente 11,3 ms e 6,7 ms. Em duas observações locais do Catálogo, a telemetria Flask registrou 94,4 ms (11 execuções de cursor; 11,2 ms em SQL) e 12,7 ms (8 execuções; 5,6 ms em SQL). No conjunto das quatro requisições observadas, cada `request_id` apareceu uma vez nos logs, sem duplicação visível. São medições de uma instância local com banco vazio e não são comparáveis diretamente ao TTFB público ou a cargas de produção.

### Limitações e resultado

A chave Groq foi definida com um marcador não funcional de homologação. Portanto, não há integração real de LLM ativa; OCR por serviços externos e qualquer fluxo que exija credenciais reais não foram validados. A base vazia também significa que fluxos de catálogo/dados existentes precisam de dados sintéticos antes de testes funcionais mais amplos. Nenhum dado nem segredo de produção foi usado.

Resultado: a aplicação está implantada e respondeu aos smoke tests básicos em ambiente privado, isolado do banco da Inteligência CNPJ. Isso não representa migração de produção, nem validação de ponta a ponta com dados ou integrações reais. Para inspeção pelo navegador, será necessário autorizar e configurar um acesso privado (por exemplo, restrito ao Tailscale); não foi criada exposição pública.

O serviço Render `precificador-m4` está configurado para auto-deploy da branch `main`. O evento do Render para o commit `e24c1b3` registra build/deploy concluído como `succeeded` em 2026-12-21 21:00:53Z; esse estado do deploy, por si só, não confirma disponibilidade estável da aplicação. Para cumprir o escopo de homologação sem alterar produção, este registro será commitado em branch separada, fora da `main` monitorada pelo Render.


## 22/12/2026 — Publicação pública isolada da homologação via Cloudflare Tunnel

### Escopo e isolamento

Conforme autorização explícita do usuário para disponibilizar publicamente a homologação, foi publicado somente `https://homologacao.m4tatica.com.br` na conta Cloudflare que controla a zona `m4tatica.com.br`. O hostname não possui política Cloudflare Access e, portanto, é acessível publicamente; a base usada pela aplicação é vazia e isolada, sem importação de dados de produção, e integrações externas reais permanecem desativadas. A exposição está limitada ao aplicativo de homologação em `127.0.0.1:18080`.

Foi criado o Tunnel Cloudflare independente `precificador-m4-homolog`, ID `0a61ebc1-a148-40b0-8838-0ad2172e3ad4`, na conta da zona M4. O Tunnel não compartilha conta/configuração com o Tunnel existente de `regente.app`. A rota de aplicativo publicado aponta `homologacao.m4tatica.com.br` para `http://127.0.0.1:18080`; o Cloudflare criou o CNAME `homologacao.m4tatica.com.br` → `0a61ebc1-a148-40b0-8838-0ad2172e3ad4.cfargotunnel.com`.

### Serviço na VM

Para não interferir no serviço `cloudflared.service` já existente, foi instalada uma unidade systemd separada `cloudflared-m4-homolog.service`, executada pelo usuário de sistema `cloudflared-m4homolog` e habilitada para inicialização. Ela executa `/usr/local/bin/cloudflared tunnel run --token-file /etc/cloudflared-m4homolog/token`. O token fica fora do repositório, em arquivo `root:cloudflared-m4homolog` com modo `0640` dentro de diretório restrito; nenhum segredo foi registrado neste histórico. A unidade nova ficou ativa e conectada com uma réplica saudável (`cloudflared 2026.12.2`, Linux ARM64). O serviço `cloudflared.service` existente permaneceu ativo e não foi alterado nem reiniciado.

Não foram abertas portas de entrada, nem modificados Caddy, firewall, PostgreSQL, serviço da Inteligência CNPJ, DNS de produção ou as configurações do Tunnel `regente.app`. Os hostnames atuais foram preservados: `app.m4tatica.com.br` continua apontando para `precificador-m4.onrender.com` em DNS-only e `loja.m4tatica.com.br` continua apontando para `loja-m4.onrender.com` com proxy Cloudflare. Uma eventual migração futura de `app`/`loja` é um trabalho separado e não foi iniciada nesta etapa.

### Smoke test HTTPS público

Após a criação da rota, foram executados GETs sem autenticação ou gravações de dados:

- `/catalogo/` — HTTP/2 200, 57.470 bytes, título “Catálogo de Atendimento — M4 Tática”; TTFB observado de 2,60 s.
- `/login` — HTTP/2 200, 3.693 bytes; TTFB observado de 2,04 s. O cookie de sessão veio com os atributos `Secure`, `HttpOnly` e `SameSite=Lax`.
- `/sitemap.xml` — HTTP/2 200, `application/xml`, 355 bytes; TTFB observado de 2,05 s.

As respostas também incluíram CSP, HSTS (`max-age=31536000; includeSubDomains`) e `X-Content-Type-Options: nosniff`. Os TTFBs são amostras pontuais através da borda/Tunnel e não devem ser comparados diretamente ao TTFB local nem tratados como benchmark estável. Não foi feito POST, login com usuário/senha nem ensaio de fluxos que alterem dados. O comportamento básico de HTTPS/cookie funcionou e não foi necessário alterar código da aplicação ou introduzir `ProxyFix` nesta publicação.

### Entrega e produção

A alteração deste trabalho no repositório é documental; nenhum código da aplicação foi modificado. O registro será commitado e enviado somente para `homologacao/oracle-vm-2026-12-22`, que está fora da branch `main` monitorada pelo auto-deploy do Render. A `main` remota permanece no commit `e24c1b36c25828eb24406a2e414a34a9c9a85061`; este envio não solicita nem inicia deploy de produção.

Referências técnicas oficiais: [Cloudflare Tunnel — roteamento para um Tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/routing-to-tunnel/), [Cloudflare Tunnel — aplicações públicas e privadas](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/) e [comandos úteis do cloudflared](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/local-management/tunnel-useful-commands/).


## 22/12/2026 — Cópia integral da base Aiven para a homologação M4

### Escopo e consistência da cópia

Conforme autorização expressa do usuário, foi copiado o banco Aiven `defaultdb` (PostgreSQL 17.12, aproximadamente 37 MB) para o Precificador M4 de homologação. O destino é exclusivamente o cluster PostgreSQL 16 `m4homol`, porta 5433, no banco `precificador_m4_homol`; a origem foi consultada em modo somente leitura.

Como a origem recebeu uma alteração enquanto a primeira transferência estava em andamento, a carga preliminar de staging — cuja contagem diferia em uma linha da origem — não foi ativada e foi removida ao final. A cópia definitiva foi repetida usando um snapshot PostgreSQL exportado em transação `REPEATABLE READ READ ONLY`; as métricas foram consultadas dentro do mesmo snapshot antes de encerrar a transação. O `pg_dump` 17.12 foi instalado e utilizado somente no Sandbox, e o SQL foi transmitido diretamente por Tailscale para a VM, sem manter dump em arquivo. Não foram instalados pacotes nem iniciado Docker na VM.

No mesmo snapshot, origem e destino apresentaram a revisão Alembic `20261217_sinarm_fields`, 46 tabelas públicas e 58.562 linhas públicas no total. A base restaurada possui 138 índices, 44 sequências e 2 linhas em `users`; o tamanho observado no destino foi aproximadamente 32 MB. O `pg_dump`/restore terminou com status 0 e `ON_ERROR_STOP=1`, sem erro SQL.

### Isolamento, propriedade e rollback

Os objetos de aplicação restaurados foram atribuídos à role local `precificador_m4_homol`; a base e o schema `public` pertencem a essa role. A checagem sob a própria role conseguiu ler a tabela `users` sem exibir conteúdo. As extensões do PostgreSQL permaneceram sob seus proprietários de sistema.

Durante a ativação, apenas `precificador-m4-homolog.service` foi parado e iniciado novamente. O banco importado recebeu o nome ativo `precificador_m4_homol`. O banco vazio original foi preservado, sem alterações, como `precificador_m4_homol_empty_20261222` para rollback. A base preliminar de staging foi apagada após a validação, evitando manter uma cópia redundante dos dados.

O cluster `16/main`, porta 5432, permaneceu online e sem alterações; foram confirmados os bancos `inteligencia_cnpj`, `m4_atendimento` e `whatsapp_ia`. Não foram alterados o serviço da Inteligência CNPJ, o volume `/dados/cnpj`, os clusters, a configuração Aiven de origem, a produção no Render, o Tunnel `regente.app`, os hostnames `app.m4tatica.com.br` e `loja.m4tatica.com.br`, nem o Tunnel público independente da homologação.

### Validação após a ativação

- `precificador-m4-homolog.service` — ativo após a troca; nenhuma linha de erro de prioridade `err` apareceu no journal do serviço nos cinco minutos da verificação.
- Contagens no banco ativo — revisão correta, 46 tabelas, 58.562 linhas públicas e 2 usuários; leitura de `users` pela role dedicada aprovada.
- Smoke tests GET, sem envio de credenciais ou POST: `/catalogo/` HTTP 200 (100.371 bytes), `/login` HTTP 200 (4.060 bytes) e `/sitemap.xml` HTTP 200 (62.273 bytes). Nenhum conteúdo de registros foi copiado para este histórico.
- A sessão Tailscale da VM permaneceu ativa conforme solicitado.

### Observação de segurança e entrega

A cópia contém dados reais da origem. O hostname `https://homologacao.m4tatica.com.br` continua público, conforme autorização anterior; esta operação não acrescentou camada Cloudflare Access nem alterou as regras de autenticação do aplicativo. Recomenda-se revisar a exposição das rotas antes de compartilhar o endereço. A credencial Aiven não foi registrada nem rotacionada nesta tarefa; sua rotação deve ser coordenada com a aplicação que utiliza a origem.

Esta atualização é documental e será enviada somente para `homologacao/oracle-vm-2026-12-22`. A `main` e o deploy de produção não foram alterados.

## 22/12/2026 — Correção da visualização de fotos e abertura de documentos

### Diagnóstico e implementação

- A tela de edição lê a galeria `Produto.fotos` e mostra a foto marcada como principal; o endpoint AJAX de visualização consultava somente o campo legado `Produto.foto_url`. A visualização agora carrega a galeria, prefere a foto principal, usa a primeira foto como fallback e mantém compatibilidade com o campo legado.
- A rota de abertura de documentos redirecionava o navegador para uma URL pré-assinada do R2, produzindo a página intermediária “Redirecionando...”. A rota agora transmite o objeto privado em fluxo, sem expor o link assinado, usa `Cache-Control: private, no-store` e exige login. PDF e imagens raster são exibidos inline; os demais tipos são anexos. Um CSP sandbox específico protege esse endpoint sem alterar a política global das outras páginas.
- O acesso ao R2 é isolado nos testes por um mock sintético; nenhum documento real do cliente 21 foi aberto ou baixado.

### Validação e entrega

Foram adicionados testes de regressão para seleção da foto principal, fallbacks da galeria/campo legado, entrega de PDF inline, HTML como anexo, headers privados/seguros e exigência de login. `python -m compileall`, `git diff --check` e `pytest -q` passaram; a suíte totalizou 231 testes aprovados. Houve somente o aviso já conhecido de armazenamento de rate limit em memória no ambiente de teste.

### Deploy inicial e diagnóstico do smoke test

O commit `ce66162` foi implantado na VM Oracle em `/opt/precificador-m4-homolog`, com backup dos três módulos de runtime em `/var/backups/precificador-m4-homolog/20261222-ce66162/predeploy-code.tar.gz`. Somente `precificador-m4-homolog.service` foi reiniciado; não houve migração nem alteração de banco ou serviços vizinhos. Após o restart, o serviço permaneceu ativo e `/login`, `/catalogo/` e `/sitemap.xml` responderam HTTP 200 em `https://homologacao.m4tatica.com.br`.

O smoke autenticado identificou uma falha remanescente na foto: o endpoint de visualização passou a escolher a principal da galeria, mas ainda a enviava pelo proxy, que respondeu 302 para o placeholder. A mesma imagem pública servida por `https://cdn.m4tatica.com.br` respondeu HTTP 200 (`image/webp`). Isso confirmou que imagens públicas (`loja/` e `produtos/`) deveriam usar o CDN diretamente, mantendo o proxy para imagens privadas/legadas. O arquivo real do cliente 21 não foi acessado ou baixado.

### Correção complementar, deploy e validação final

A rota agora converte chaves públicas com prefixos `loja/` e `produtos/` em URL direta via `gerar_link_r2()`; outras chaves continuam no proxy e URLs sem chave mantêm fallback seguro. Foram incluídos testes de regressão para ambos os caminhos. `pytest -q` passou com 233 testes; `python -m compileall -q app tests` e `git diff --check` também passaram. Permaneceu apenas o aviso conhecido de rate limit armazenado em memória no ambiente de testes.

A correção foi commitada como `34c5972` e enviada somente para `homologacao/oracle-vm-2026-12-22`. A versão implantada na VM foi transferida como archive com SHA-256 `135879f242a85ff809d57f1b1d16ede0241a1d874100e3126b7a7b4358747626`, conferido local/remoto. Antes da instalação foi criado `/var/backups/precificador-m4-homolog/20261222-34c5972/predeploy-code.tar.gz`; somente `app/produtos/routes/main.py` foi atualizado, compilado no virtualenv e o serviço `precificador-m4-homolog.service` reiniciado. O serviço ficou ativo. Não houve migração, alteração no banco ou restart de serviços vizinhos.

No smoke final em `https://homologacao.m4tatica.com.br`, `/login`, `/catalogo/` e `/sitemap.xml` responderam HTTP 200. O login de teste autorizado foi concluído e `/produtos/1/visualizar` respondeu HTTP 200 em JSON com a foto principal em `https://cdn.m4tatica.com.br/produtos/fotos/1/3b20ccdc244c4c2a8f4eb5b2b4f83748.webp`; a imagem respondeu HTTP 200, `image/webp`, 12.358 bytes. A rota autenticada `/clientes/documentos/999999999/abrir` respondeu HTTP 404 para ID inexistente; nenhum documento real do cliente 21 foi aberto ou baixado. Tailscale permaneceu ativo e o peer `oracle-openlivery` online. `main` e `origin/main` continuaram em `e24c1b36c25828eb24406a2e414a34a9c9a85061`; o push não atingiu produção.

### Deploy em produção — 22/12/2026

Com autorização explícita do usuário, `main` foi avançada por fast-forward de `e24c1b36c25828eb24406a2e414a34a9c9a85061` para `9c5def8e29136d43d6fc36b3746aba5fd81daf9d`, sem force-push. O serviço Render `precificador-m4` (`srv-d31ha6vfte5s73cak8sg`), conectado ao repositório `precificador-m4`, monitora `main` com deploy automático por commit. O deploy `dep-dcl8k060tbcc73evuueg` do commit `9c5def8` concluiu build e publicação com sucesso; o Render reportou o serviço live em `https://app.m4tatica.com.br`. Não foi executado comando manual para alterar ou migrar o banco.

Durante a troca da instância, uma primeira navegação após o login retornou HTTP 502; após o Render concluir a publicação, o teste foi repetido e passou. Em produção, `/login`, `/catalogo/`, `/sitemap.xml` e a raiz de `https://loja.m4tatica.com.br` responderam HTTP 200. O login autorizado concluiu com HTTP 200; `/produtos/1/visualizar` respondeu HTTP 200 em JSON, e a foto servida diretamente pelo CDN retornou HTTP 200 (`image/webp`, 12.358 bytes). `/clientes/documentos/999999999/abrir` respondeu HTTP 404 para ID inexistente. Nenhum documento real do cliente 21 foi aberto ou baixado.

### Correção da abertura de CRAF e controle do scheduler — 22/12/2026

A rota `/clientes/armas/<arma_id>/abrir` redirecionava ao link pré-assinado do R2. Ela agora exige sessão autenticada e transmite o objeto privado em fluxo pela aplicação, sem cabeçalho `Location`; aplica `Content-Disposition` seguro, `Cache-Control: private, no-store`, `X-Content-Type-Options: nosniff` e CSP sandbox. A política CSP que já protegia `clientes.abrir_documento` também cobre `clientes.abrir_craf`. O tipo MIME usa o metadado do objeto e, quando genérico, tenta inferir pela extensão antes de recorrer a `application/octet-stream`.

Foram adicionados testes com cliente, arma e conteúdo inteiramente sintéticos: transmissão sem redirect, PDF inline e fallback MIME, conteúdo não-PDF como anexo, fechamento do corpo e exigência de login. Nenhum objeto real ou documento do cliente 21 foi aberto. O app iniciava o APScheduler incondicionalmente, com jobs de alertas e correção diária de sequências; foi criada a chave opcional `DISABLE_BACKGROUND_SCHEDULER=1` para desativá-lo apenas em uma instância que a definir, preservando o padrão existente nos demais ambientes. Essa chave será usada no canário para evitar execução duplicada.

Validação local em `homologacao/oracle-vm-2026-12-22`: testes direcionados, 12 passaram; suíte completa, 237 passaram (um aviso já conhecido do Flask-Limiter sobre storage em memória nos testes); `python -m compileall -q app tests` e `git diff --check` passaram. Nesta etapa não houve alteração em `main`, deploy Render, DNS ou tráfego de produção. A preparação do canário separado na VM, com banco distinto de produção, scheduler desativado e sem cutover, será registrada após sua execução.

Canário técnico finalizado na VM em `/opt/precificador-m4-canary`, como `precificador-m4-canary.service`, escutando apenas em `127.0.0.1:18081`. Usa usuário Unix, ambiente Python, role e banco PostgreSQL próprios (`precificador_m4_canary`) no cluster isolado `16-m4homol:5433`; migrations estão em `20261217_sinarm_fields` e a tabela `clientes` está vazia (0 registros). O ambiente `/etc/precificador-m4-canary.env` é `root:root` modo 600 e contém somente credenciais/valores técnicos isolados, sem credenciais reais de R2, pagamento ou e-mail; a chave Groq é placeholder para satisfazer a importação. O `DISABLE_BACKGROUND_SCHEDULER=1` foi confirmado no journal.

Smoke tests do canário: `/login` HTTP 200 e rota CRAF para ID inexistente, sem sessão, HTTP 302 para login. O serviço de homologação continua ativo em `127.0.0.1:18080`; ambos os listeners permanecem restritos a loopback. O canário está ativo, mas `systemctl is-enabled` informa `disabled`, portanto não iniciará automaticamente após reboot. Nenhum documento ou objeto real foi acessado; não houve alteração em Caddy, Cloudflare/Tunnel, DNS, tráfego público ou serviços vizinhos. `app.m4tatica.com.br` não foi migrado; qualquer cutover continua pendente de autorização específica.

### Deploy da correção de CRAF em produção — 22/12/2026

Com autorização explícita, `main` avançou por fast-forward de `9c5def8e29136d43d6fc36b3746aba5fd81daf9d` para `203c11060d17bccb150220f1007b29fcc2c0bba4`, commit `fix: stream CRAF documents through authenticated route`. O Render confirmou o serviço `precificador-m4` monitorando `main` com auto-deploy; deploy `dep-dcla34dckfvc73b1e30g` concluiu `live` em 22/12/2026. Smoke tests em `app.m4tatica.com.br`: `/login`, `/catalogo/` e `/sitemap.xml` HTTP 200; rota CRAF com ID inexistente e sem sessão HTTP 302 com `Location: /login?...`. A raiz de `loja.m4tatica.com.br` respondeu HTTP 200. Nenhum documento real foi aberto ou baixado. Não houve alteração de DNS, Caddy ou túnel e nenhum cutover para a VM; produção continua no Render. O commit documental posterior do registro permanece somente na branch de homologação.

### Snapshot da homologação e preparação do banco M4 de produção na VM — 22/12/2026

Por escolha do usuário, a origem do banco separado de produção foi um snapshot lógico da base populada de homologação. O inventário foi somente leitura: 46 tabelas no schema público, revisão Alembic `20261217_sinarm_fields` e tamanho aproximado de 35,6 MB. Contagens de referência: `clientes` 994, `produtos` 376, `users` 2, `produto_historico` 50.124 e `produto_fotos` 418. Nenhum dado pessoal foi incluído neste registro.

Criado e validado dump PostgreSQL custom-format em `/var/backups/precificador-m4-production-prep/precificador_m4_homol_snapshot_20261222T163205Z.dump` (`root:root`, modo 600; 2.495.404 bytes; 458 entradas; SHA-256 `ebb5709f5aa3e7f2f40691011d731a5449d9d4d44030a3320daf9aa6e555a88c`). O dump foi restaurado em transação única, sem importar owner/ACL de origem, para o database novo `precificador_m4_prod`, com role própria de aplicação e privilégios sem superuser, criação de databases ou criação de roles. A role e a conexão estão em `/etc/precificador-m4-prod-db.env` (`root:root`, modo 600); nenhum segredo foi registrado ou exposto.

Validação somente leitura no destino confirmou 46 tabelas, revisão `20261217_sinarm_fields`, extensão `pg_trgm` e contagens iguais às de origem para clientes, produtos, usuários, histórico e fotos. O destino está no cluster M4 `16/m4homol:5433`, separado do database de homologação, do canário e do cluster `16/main:5432` usado pelo Inteligência CNPJ. A base de homologação não foi modificada pela cópia.

Este marco prepara apenas o banco: ainda não existe serviço de aplicação M4 de produção apontado para ele. Homologação e canário permaneceram como estavam; não houve alteração em DNS, Caddy, Cloudflare/Tunnel, tráfego público ou arquitetura do Inteligência CNPJ. Permanecem pendentes a instância Flask/Gunicorn de produção com usuário Unix, env e systemd próprios, secrets reais de integrações, decisão do scheduler e validações locais antes de qualquer exposição pública ou cutover.


### Instância Flask/Gunicorn de produção isolada na VM — 22/12/2026

Criada a instância em `/opt/precificador-m4-prod`, com usuário e grupo Unix próprios `m4prod`, árvore de código somente leitura para a aplicação e cópia própria do virtualenv. O código corresponde ao commit aprovado `203c11060d17bccb150220f1007b29fcc2c0bba4`; foi usado o archive filtrado previamente validado (SHA-256 `6e25b03f9964c6259789220759a9d2dadfb02d6f1614ca5407572bde3a9825df`), sem copiar backups, arquivos de upload ou documentos de clientes.

Criada a unit `precificador-m4-prod.service` com ambiente e usuário separados, hardening systemd, um worker Gunicorn e bind exclusivo `127.0.0.1:18082`. O env `/etc/precificador-m4-prod.env` e as credenciais DB `/etc/precificador-m4-prod-db.env` são `root:root`, modo 600; a chave de sessão foi gerada para esta instância. `M4_AMBIENTE=ADMIN` mantém o painel administrativo, e `DISABLE_BACKGROUND_SCHEDULER=1` evita executar tarefas automáticas nesta fase. A unit está `active`, mas `disabled` no boot até a revisão de prontidão.

A inicialização executou `flask db upgrade`; a revisão permaneceu `20261217_sinarm_fields`. Smoke tests exclusivamente locais: GET `/login` HTTP 200; login de teste autorizado `admin/admin` redirecionou (HTTP 302) e `/dashboard` autenticado respondeu HTTP 200. Não foram exibidos dados pessoais nem acessados documentos ou objetos de clientes. Um aviso inicial de permissão do control server do Gunicorn foi resolvido com diretório `.gunicorn` próprio, gravável somente por `m4prod`; não houve novo erro após o restart.

Homologação e canário continuaram ativos em seus listeners de loopback 18080 e 18081; Caddy e os serviços cloudflared existentes permaneceram ativos e sem alteração. Nenhum DNS, Caddy, Tunnel, rota pública ou tráfego foi configurado para a nova instância. A aplicação de produção ainda não está pronta para exposição: credenciais reais de R2, e-mail, pagamentos e IA não foram configuradas; `GROQ_API_KEY` é apenas placeholder, e o scheduler segue desativado. Qualquer integração/cutover público continua pendente de configuração e autorização próprias.


## 22/12/2026 — Credenciais de integração na instância isolada de produção

### Configuração e validação

- O env `/etc/precificador-m4-prod.env` foi atualizado e permanece `root:root`, modo `600`. Foram configurados os valores de ambiente de R2 para o bucket `m4-clientes-docs` e a chave Brevo. Nenhum valor secreto foi incluído neste registro.
- A chave Brevo herdada no snapshot foi esvaziada somente na linha `integ_brevo_api_key` do banco `precificador_m4_prod`, para que a aplicação use `BREVO_API_KEY` do env protegido. A homologação não foi alterada. A verificação de conta da API Brevo respondeu HTTP 200; nenhum e-mail foi enviado.
- A credencial R2 passou por `HEAD` somente no bucket configurado e respondeu HTTP 200. Nenhum objeto foi lido, escrito ou apagado.
- A conta Groq não está no plano Free, conforme confirmado pelo usuário. O modelo inicialmente indicado não estava disponível na lista da chave. A chave real foi removida do env de produção, `GROQ_API_KEY` voltou a um placeholder inerte para manter a inicialização e os campos de modelo foram removidos. Houve apenas consulta GET à lista de modelos; nenhuma inferência foi executada. Groq permanece pendente até decisão de custo/plano.
- A chave Pagar.me permanece vazia na base de produção; não houve teste de checkout, cobrança ou chamada de pagamento.

### Reinício e smoke tests

Foi reiniciada somente `precificador-m4-prod.service`. O serviço permaneceu ativo e desabilitado no boot, com bind exclusivamente em `127.0.0.1:18082`; `DISABLE_BACKGROUND_SCHEDULER=1` e `M4_AMBIENTE=ADMIN` foram preservados. Não houve erro de prioridade `err` no journal nos dois minutos da validação.

Smoke tests locais: GET `/login` HTTP 200; login autorizado `admin/admin` respondeu HTTP 302 e `/dashboard` autenticado respondeu HTTP 200. Uma tentativa automatizada inicial não preservou corretamente o cookie/CSRF no cliente HTTP e recebeu HTTP 400; a tentativa seguinte, após a janela do limitador, preservou token e sessão em memória e passou. Nenhuma configuração de CSRF/autenticação foi alterada.

### Isolamento e limites

Não foram feitas migrações do banco, alterações de código, DNS, Caddy, Cloudflare/Tunnel, rota pública ou cutover; nenhum tráfego foi direcionado à VM. Homologação, canário e a arquitetura do Inteligência CNPJ permaneceram intactos. Nenhum documento ou objeto real de cliente foi acessado.


## 22/12/2026 — Backup local recorrente da base de produção

Auditoria somente de leitura confirmou que `precificador_m4_prod` e sua role dedicada pertencem ao cluster PostgreSQL `16/m4homol` (porta 5433), separados dos bancos/roles de homologação e canário. O cluster `16/main` na porta 5432 permaneceu intacto. O firewall está ativo com política de entrada padrão deny, liberando SSH e a interface Tailscale; a aplicação de produção continua escutando somente em `127.0.0.1:18082`.

Como não havia rotina recorrente da M4, foi criado o backup diário local da base de produção. O script `/usr/local/sbin/backup-precificador-m4-prod` lê o env DB protegido em memória, valida host/porta/banco/role esperados, gera dump PostgreSQL custom compactado, valida a estrutura com `pg_restore --list`, grava por rename atômico e remove arquivos com mais de 14 dias. O serviço one-shot systemd roda isolado com hardening e o timer `precificador-m4-prod-backup.timer` está enabled/active: execução diária às 02:00 UTC, com atraso aleatório de até 10 minutos e `Persistent=true`.

O diretório `/var/backups/precificador-m4-prod` é `root:root 0700`; o primeiro arquivo `precificador_m4_prod_20261222T174155Z.dump` ficou `root:root 0600`, com 2.493.431 bytes. A execução do serviço terminou com sucesso e o arquivo passou na validação estrutural `pg_restore --list`. Não foi feito restore de teste nem leitura de dados; a recuperação completa permanece pendente.

Esta cópia é local ao volume da VM e não substitui backup off-site. Não foi usado o bucket R2 de documentos; definir um destino externo dedicado, com retenção e criptografia apropriadas, e executar um restore drill são etapas futuras. Não houve mudança na unit da aplicação, no banco ativo, em DNS, Caddy, Cloudflare/Tunnel ou tráfego público; o serviço de produção permanece sem habilitação no boot e em loopback.


### Complemento — restore drill concluído em 22/12/2026

A pendência de restauração mencionada acima foi concluída depois da entrada inicial: o dump foi restaurado em `precificador_m4_restore_verify_20261222`, banco temporário isolado no cluster 5433. A restauração terminou com sucesso; foram verificados 46 tabelas não sistêmicas e tamanho de 32 MB, sem consultar valores de negócio nem documentos. O banco temporário e a cópia de trabalho do dump foram removidos, e foi confirmado que o nome temporário não permaneceu no cluster. A única lacuna de proteção de cópia que segue aberta é o destino off-site dedicado.


## 22/12/2026 — Cópia off-site diária da base de produção no R2

Com autorização explícita do usuário, foi criado o bucket privado dedicado `m4-prod-db-backups` no endpoint R2 já configurado. O bucket não recebeu domínio público nem política de acesso público; o bucket `m4-clientes-docs` não foi usado. Foi aplicada e relida a lifecycle rule que expira objetos sob `database/` após 14 dias e aborta uploads multipart incompletos após sete dias. A API de criptografia reportou `AES256`; a documentação oficial do Cloudflare confirma criptografia automática dos objetos em repouso e TLS em trânsito.

O uploader `/usr/local/sbin/upload-precificador-m4-prod-backup-to-r2` foi instalado como `root:root 0700`; a rotina `/usr/local/sbin/backup-precificador-m4-prod` foi atualizada. Ela aceita somente arquivos `.dump` da base `precificador_m4_prod` no diretório local de backup, faz upload para o prefixo dedicado, valida tamanho e metadados e baixa o objeto por stream para conferir o SHA-256 integral. Se upload/validação falhar, o arquivo local é mantido e a retenção local não roda. Após sucesso, o timer já existente continua responsável pela execução diária às 02:00 UTC, com atraso aleatório até 10 minutos e retenção local de 14 dias.

O primeiro objeto remoto `database/precificador_m4_prod_20261222T175311Z.dump` foi confirmado com 2.493.431 bytes e SHA-256 de ponta a ponta correspondente ao dump local. A listagem final mostrou apenas esse objeto no prefixo dedicado. O serviço de backup terminou com `Result=success`; o timer permaneceu enabled/active. A aplicação permaneceu active, `disabled` no boot e em `127.0.0.1:18082`; não houve reinício do app, alteração de banco, DNS, Caddy, Tunnel ou tráfego público. Nenhum arquivo/documento do object storage foi transferido.

A credencial R2 já existente conseguiu listar buckets, criar este bucket e configurar lifecycle; nenhuma credencial nova foi solicitada ou armazenada. Essa chave tem permissões de gestão de buckets além do acesso a objetos. Para reduzir blast radius em uma etapa futura, recomenda-se separar a chave da aplicação (limitada aos documentos) da chave do backup; essa rotação não foi feita neste escopo. A página oficial de preços informa franquias mensais, mas o uso total da conta não foi verificado e pode afetar cobrança.


## 22/12/2026 — Hardening adicional da unit de produção

Criado `/etc/systemd/system/precificador-m4-prod.service.d/10-hardening.conf` com `ProtectHome=true`, `ProtectKernelTunables=true`, `ProtectKernelModules=true`, `ProtectControlGroups=true` e `LockPersonality=true`. A árvore aprovada da aplicação não contém referências a diretórios home; os diretórios persistentes explicitamente permitidos continuam sendo os mesmos. A verificação `systemd-analyze verify` passou.

Foi reiniciada somente `precificador-m4-prod.service` para aplicar as diretivas. O primeiro `curl` ocorreu durante a inicialização e falhou por conexão recusada antes de o Gunicorn abrir a porta; em seguida o status/journal confirmou a unit `active`, sem restarts, a etapa `flask db upgrade` concluiu com status 0, e o listener ficou em `127.0.0.1:18082`. O smoke test repetido após a inicialização retornou HTTP 200 em `/login`; zero erros de prioridade `err` no journal nos três minutos observados. Scheduler permanece desativado.

`precificador-m4-prod.service` continua intencionalmente `disabled` no boot. Seu `ExecStartPre` roda `flask db upgrade` em cada inicialização; habilitar boot automático faria a migração ocorrer em reinicializações da VM, portanto isso fica pendente até separar migração de schema do ciclo de start e aprovar o comportamento. O cluster `postgresql.service` está enabled; `16/m4homol` está configurado `auto` no `start.conf`. Não houve mudança de DNS, Caddy, Tunnel, banco além da migração já automática sem alteração de revisão, ou tráfego público.


## 23/12/2026 — Migrações manuais e habilitação da aplicação no boot

A revisão Alembic consultada antes da mudança era `20261217_sinarm_fields`, igual ao head único da instalação em `/opt/precificador-m4-prod`. Foi criada a unit manual `precificador-m4-prod-migrate.service`, do tipo `oneshot`, com conflito e ordenação anterior à unit da aplicação. Ela permanece `static`, sem habilitação no boot. O drop-in `20-manual-migrations.conf` limpa `ExecStartPre` de `precificador-m4-prod.service`, de modo que o start normal e reinicializações futuras não executem `flask db upgrade`.

Antes da alteração foram guardadas cópias da unit e dos drop-ins em `/var/backups/precificador-m4-prod/systemd-pre-migrations-20261223T124050Z`, sob diretório `root:root` modo `700`. `systemd-analyze verify` aceitou as duas units. A verificação também reportou avisos preexistentes de permissões executáveis em units do agente de monitoramento Oracle, sem relação com a M4.

A migração manual terminou com `Result=success` e código de saída zero. A revisão do banco continuou em `20261217_sinarm_fields`, igual ao head. A unit de conflito parou a aplicação durante a operação; em seguida ela foi iniciada sem `ExecStartPre`. O serviço voltou a `active`, `/login` respondeu HTTP 200 e não houve erro de prioridade `err` no journal da aplicação durante a validação.

Após essas verificações, `precificador-m4-prod.service` foi habilitado no boot sem reiniciar a VM. A aplicação continua vinculada somente a `127.0.0.1:18082`; o scheduler permanece desativado. `postgresql.service` está enabled e active, com os clusters `16/m4homol` na porta 5433 e `16/main` na 5432 online. A unit de migração continua manual.

A tentativa inicial de SSH falhou porque o comando apontava para um socket Tailscale antigo. A sessão ativa foi confirmada pelo socket `/run/tailscale/tailscaled.sock`, o peer `oracle-openlivery` respondeu e a confirmação adicional de SSH foi aprovada pelo usuário. Nenhuma mudança foi feita em código, banco de homologação, cluster `16/main`, DNS, Caddy, Cloudflare/Tunnel ou tráfego público. Não houve reboot nem cutover.

## 23/12/2026 — Ensaio de boot e recuperação dos serviços da VM

Com autorização explícita, a VM `m4tatica` foi reiniciada uma vez para validar o boot das units. O Tailscale ficou `enabled` e `active`, o peer Oracle caiu e voltou à rede, e o boot atual começou às 13:11:55 UTC. Não foi repetido o reboot.

Após a inicialização, `precificador-m4-prod.service` ficou `enabled` e `active`, sem `ExecStartPre`; o journal deste boot não contém execução de `precificador-m4-prod-migrate.service`, que segue `static`. A revisão da base de produção permaneceu `20261217_sinarm_fields` (head), `/login` respondeu HTTP 200 e o bind continuou em `127.0.0.1:18082`. Não houve erro de prioridade `err` no journal do app neste boot.

Os clusters PostgreSQL `16/m4homol` e `16/main` ficaram online. Caddy, os dois serviços cloudflared, Inteligência CNPJ, WhatsApp IA, homologação e o timer de backup também voltaram a `active`. A primeira leitura de estado capturou homologação ainda em `activating`; após a inicialização, ela ficou `active` e `/login` em `127.0.0.1:18080` respondeu HTTP 200.

O canário estava `active` antes do reboot, mas permanece intencionalmente `disabled` no boot. Após o reboot, confirmou-se que sua revisão e seu head eram `20261217_sinarm_fields`; ele foi iniciado manualmente para restaurar o estado anterior. O serviço ficou `active` em `127.0.0.1:18081`, `/login` respondeu HTTP 200 e o scheduler continuou desativado. A checagem consolidada final confirmou os três listeners M4 em loopback, os serviços co-hospedados ativos e o Tailscale respondendo.

Não houve alteração de código, DNS, Caddy, configuração dos Tunnels ou tráfego público. Nenhum cutover foi feito. O primeiro relatório automatizado de pós-boot marcou falha apenas por ter amostrado homologação durante a inicialização e antes da restauração manual do canário; a checagem posterior, após a recuperação, passou.


## 23/12/2026 — Ensaio interno da loja no canário M4

Com autorização explícita, foi alterada somente a variável `M4_AMBIENTE` em `/etc/precificador-m4-canary.env`, de `ADMIN` para `LOJA_PUBLICA`. A unit exclusiva `precificador-m4-canary.service` foi reiniciada; permaneceu `active` e vinculada a `127.0.0.1:18081` (PID 4642 no teste). Produção (`precificador-m4-prod.service`), homologação e serviços co-hospedados não foram alterados.

O smoke test foi executado diretamente em loopback, sem Caddy, Cloudflare Tunnel ou DNS: `GET /` com `Host: loja.m4tatica.com.br` retornou HTTP 200 (`text/html; charset=utf-8`) e o título `Armas de Fogo, Pistolas e Munições | M4 Tática - Loja Oficial`. A página da loja funcionou na raiz do canário. Este resultado valida somente o processo canário interno; não representa cutover nem valida roteamento público.

Nenhuma alteração foi feita em produção, homologação, Caddy, Cloudflare/Tunnel, DNS ou tráfego público. Nenhum commit ou push foi realizado. A configuração `LOJA_PUBLICA` permanece aplicada somente ao canário até nova orientação.


## 23/12/2026 — Unidade própria de loja M4 de produção (ainda sem publicação)

Após validação funcional do canário pelo usuário, foi criada a unit `precificador-m4-store.service` em `/etc/systemd/system/`. Ela executa o código de produção `/opt/precificador-m4-prod` em processo separado, com `M4_AMBIENTE=LOJA_PUBLICA`, `DISABLE_BACKGROUND_SCHEDULER=1`, sem etapa de migração automática, e escuta somente `127.0.0.1:18083`. Reutiliza o envfile root-only da aplicação M4 de produção (`/etc/precificador-m4-prod.env`), sem copiar ou imprimir credenciais; a unit requer apenas o cluster M4 `postgresql@16-m4homol.service`. A nova unit passou em `systemd-analyze verify`, ficou `active` e foi habilitada para iniciar no boot. A unit administrativa M4 `precificador-m4-prod.service` permaneceu ativa em `127.0.0.1:18082`, sem alteração de PID durante a preparação.

O smoke test interno, direto em loopback e com `Host: loja.m4tatica.com.br`, retornou HTTP 200 (`text/html; charset=utf-8`) e o título oficial da loja. As verificações sem sessão retornaram 302 em `/sistema-interno/dashboard`, 200 em `/sistema-interno/login` e 302 em `/admin-loja/`; isso é uma checagem pontual, não uma auditoria completa de autorização de todas as rotas.

O journal do serviço novo reportou o aviso já conhecido do Flask-Limiter sobre armazenamento de rate limit em memória; revisar essa configuração antes de abertura pública. O Caddy, qualquer Tunnel, DNS e o tráfego público não foram alterados. Nenhum recurso do Inteligência CNPJ/`regente.app` foi consultado ou modificado. A instância permanece sem acesso público até preparar e validar um ingresso M4 isolado.


### Retificação de escopo

Na entrada acima, “Nenhum recurso do Inteligência CNPJ/`regente.app` foi consultado ou modificado” deve ser lido como referente a esta preparação da nova unit M4. Nesta etapa, as inspeções limitaram-se às unidades e listeners M4; nenhum recurso do CNPJ/`regente.app` foi alterado. O serviço/tunnel do CNPJ e o Caddy não foram modificados.
