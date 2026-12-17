"""Adiciona campos auxiliares para preenchimento SINARM.

Revision ID: 20261217_campos_sinarm_cliente_arma
Revises: 20261211_codigos_produto
"""
from alembic import op
import sqlalchemy as sa

revision = "20261217_campos_sinarm_cliente_arma"
down_revision = "20261211_codigos_produto"
branch_labels = None
depends_on = None


CLIENTE_COLUMNS = [
    ("pais_nascimento", sa.String(length=100)),
    ("uf_nascimento", sa.String(length=2)),
    ("municipio_nascimento", sa.String(length=100)),
    ("uf_rg_emissao", sa.String(length=2)),
    ("titulo_eleitoral", sa.String(length=30)),
    ("categoria_sinarm", sa.String(length=100)),
    ("procurador_nome", sa.String(length=150)),
    ("procurador_cpf", sa.String(length=20)),
    ("procurador_email", sa.String(length=150)),
    ("cnpj_emp", sa.String(length=20)),
    ("razao_social_prof", sa.String(length=150)),
    ("texto_necessidade", sa.Text()),
    ("texto_armazenamento_seguro", sa.Text()),
]
ARMA_COLUMNS = [
    ("quantidade_canos", sa.String(length=20)),
    ("capacidade_tiros", sa.String(length=20)),
    ("quantidade_raias", sa.String(length=20)),
    ("numero_nota_fiscal", sa.String(length=100)),
    ("cnpj_revendedor", sa.String(length=20)),
    ("razao_social_revendedor", sa.String(length=150)),
    ("pais_fabricacao", sa.String(length=100)),
    ("comprimento_cano", sa.String(length=30)),
    ("unidade_comprimento_cano", sa.String(length=20)),
    ("tipo_alma", sa.String(length=50)),
    ("sentido_raias", sa.String(length=50)),
    ("acabamento", sa.String(length=100)),
    ("data_nota_fiscal", sa.Date()),
]


def upgrade():
    for name, column_type in CLIENTE_COLUMNS:
        op.add_column("clientes", sa.Column(name, column_type, nullable=True))
    op.add_column(
        "clientes",
        sa.Column("aposentado", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "clientes",
        sa.Column("procurador_ativo", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    for name, column_type in ARMA_COLUMNS:
        op.add_column("armas", sa.Column(name, column_type, nullable=True))


def downgrade():
    for name, _column_type in reversed(ARMA_COLUMNS):
        op.drop_column("armas", name)
    op.drop_column("clientes", "procurador_ativo")
    op.drop_column("clientes", "aposentado")
    for name, _column_type in reversed(CLIENTE_COLUMNS):
        op.drop_column("clientes", name)
