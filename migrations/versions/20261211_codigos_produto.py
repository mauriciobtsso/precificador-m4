"""Adiciona SKU e Código Interno aos produtos.

Revision ID: 20261211_codigos_produto
Revises: 20261209_cliente_rg_data_emissao
"""
from alembic import op
import sqlalchemy as sa

revision = "20261211_codigos_produto"
down_revision = "20261209_cliente_rg_data_emissao"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("produtos", sa.Column("sku", sa.String(length=6), nullable=True))
    op.add_column("produtos", sa.Column("codigo_interno", sa.String(length=40), nullable=True))
    op.create_index("ix_produtos_sku", "produtos", ["sku"], unique=True)
    op.create_index("ix_produtos_codigo_interno", "produtos", ["codigo_interno"], unique=True)


def downgrade():
    op.drop_index("ix_produtos_codigo_interno", table_name="produtos")
    op.drop_index("ix_produtos_sku", table_name="produtos")
    op.drop_column("produtos", "codigo_interno")
    op.drop_column("produtos", "sku")
