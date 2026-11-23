"""Preenche descrições comerciais ausentes nas categorias.

Revision ID: 20261123_cat_desc
Revises: 20261117_merge_decl_mun
"""
from alembic import op
import sqlalchemy as sa

revision = "20261123_cat_desc"
down_revision = "20261117_merge_decl_mun"
branch_labels = None
depends_on = None


def _descricao(nome):
    nome_lower = (nome or "categoria").strip().lower()
    return (
        f"Encontre opções de {nome_lower} selecionadas pela M4 Tática, "
        "com informações claras para escolher com segurança."
    )[:255]


def upgrade():
    conn = op.get_bind()
    categorias = conn.execute(
        sa.text(
            "SELECT id, nome FROM categoria_produto "
            "WHERE descricao IS NULL OR TRIM(descricao) = ''"
        )
    ).mappings().all()
    for categoria in categorias:
        conn.execute(
            sa.text("UPDATE categoria_produto SET descricao = :descricao WHERE id = :id"),
            {"id": categoria["id"], "descricao": _descricao(categoria["nome"])},
        )


def downgrade():
    # Não apaga descrições: a migração não consegue distinguir valores antigos
    # de textos criados por esta atualização com segurança.
    pass
