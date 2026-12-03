"""Adicionar índices trigram para a busca textual do catálogo.

Revision ID: 20261203_indices_busca_catalogo
Revises: 20261202_classificacao_legal
"""

from alembic import op


revision = "20261203_indices_busca_catalogo"
down_revision = "20261202_classificacao_legal"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")
    for nome, tabela, coluna in (
        ("idx_produtos_descricao_trgm", "produtos", "descricao"),
        ("idx_produtos_tags_trgm", "produtos", "tags_palavras_chave"),
        ("idx_produtos_descricao_comercial_trgm", "produtos", "descricao_comercial"),
        ("idx_categoria_produto_nome_trgm", "categoria_produto", "nome"),
        ("idx_marca_produto_nome_trgm", "marca_produto", "nome"),
        ("idx_calibre_produto_nome_trgm", "calibre_produto", "nome"),
    ):
        op.execute(
            f"CREATE INDEX IF NOT EXISTS {nome} ON {tabela} "
            f"USING gin ({coluna} gin_trgm_ops);"
        )


def downgrade():
    for nome in (
        "idx_produtos_descricao_trgm",
        "idx_produtos_tags_trgm",
        "idx_produtos_descricao_comercial_trgm",
        "idx_categoria_produto_nome_trgm",
        "idx_marca_produto_nome_trgm",
        "idx_calibre_produto_nome_trgm",
    ):
        op.execute(f"DROP INDEX IF EXISTS {nome};")
