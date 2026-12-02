"""Adiciona classificação legal validada aos produtos.

Revision ID: 20261202_classificacao_legal
Revises: 20261123_cat_desc
"""

from alembic import op
import sqlalchemy as sa


revision = "20261202_classificacao_legal"
down_revision = "20261123_cat_desc"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("produtos", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "classificacao_legal",
                sa.String(length=20),
                nullable=False,
                server_default="nao_classificado",
            )
        )
        batch_op.add_column(sa.Column("classificacao_legal_fonte", sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column("classificacao_legal_referencia", sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column("classificacao_legal_data_revisao", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("classificacao_legal_observacao", sa.Text(), nullable=True))
        batch_op.create_index("idx_produto_classificacao_legal", ["classificacao_legal"], unique=False)
        batch_op.alter_column("classificacao_legal", server_default=None)


def downgrade():
    with op.batch_alter_table("produtos", schema=None) as batch_op:
        batch_op.drop_index("idx_produto_classificacao_legal")
        batch_op.drop_column("classificacao_legal_observacao")
        batch_op.drop_column("classificacao_legal_data_revisao")
        batch_op.drop_column("classificacao_legal_referencia")
        batch_op.drop_column("classificacao_legal_fonte")
        batch_op.drop_column("classificacao_legal")
