"""Adicionar data de emissão do RG ao cliente.

Revision ID: 20261209_cliente_rg_data_emissao
Revises: 20261203_indices_busca_catalogo
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_cliente_rg_data_emissao"
down_revision = "20261203_indices_busca_catalogo"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("clientes", sa.Column("rg_data_emissao", sa.Date(), nullable=True))


def downgrade():
    op.drop_column("clientes", "rg_data_emissao")
