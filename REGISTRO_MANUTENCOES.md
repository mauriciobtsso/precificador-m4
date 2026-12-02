

## 02/12/2026 — Primeira etapa da classificação legal no cadastro administrativo

Implementada a primeira etapa para registrar classificação legal validada sem inferência automática:

- `Produto` recebeu `classificacao_legal`, com valores controlados `nao_classificado`, `permitido`, `restrito` e `proibido`.
- Foram adicionados fonte normativa, referência/link oficial, data da revisão e observação da validação.
- Produtos existentes e novos permanecem como `nao_classificado` por padrão; nenhum produto foi classificado automaticamente.
- Criada a migração reversível `20261202_classificacao_legal_produto.py`, com índice por classificação e valor padrão temporário para registros existentes.
- A aba técnica do cadastro administrativo agora exibe um bloco de classificação legal validada com aviso explícito para não classificar apenas pelo texto do calibre.
- A classificação, fonte, referência, data e observação entram no histórico de alterações do produto.
- A duplicação de produto copia os dados de classificação para revisão antes do novo salvamento.
- A listagem administrativa ganhou filtro por classificação legal e etiquetas somente para produtos classificados como permitido, restrito ou proibido.
- Foram adicionados testes para persistência da classificação, data/fonte, padrão não classificado e filtro administrativo.

Validações executadas:

- `py_compile` dos modelos, rotas, migração e testes: aprovado.
- Parsing AST dos arquivos Python: aprovado.
- `git diff --check`: aprovado.
- Verificação estrutural da migração e da revisão anterior: aprovada.
- A suíte pytest não pôde iniciar neste sandbox porque as dependências completas da aplicação não estão instaladas (`ModuleNotFoundError: No module named 'sqlalchemy'`). O executor pytest foi instalado apenas no ambiente do sandbox; nenhum arquivo de dependência do projeto foi alterado.

Não foram alterados preços, estoque, disponibilidade pública, classificação jurídica de produtos existentes ou integração com atendimento. A etapa de filtros públicos e regras versionadas por combinação técnica permanece separada para a próxima implementação.
