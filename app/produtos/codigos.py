"""Geração e validação dos códigos auxiliares de produtos.

A regra matemática do sistema externo não foi fornecida. Este módulo preserva
os formatos observados e garante unicidade no banco para a aplicação M4.
"""
import re
import secrets

from app import db
from sqlalchemy import or_, true

SKU_RE = re.compile(r"^\d{6}$")
CODIGO_INTERNO_RE = re.compile(r"^[0-9A-F]{1}(?:\.[0-9A-F]{3}){5}$")


def gerar_sku():
    """Retorna um SKU de seis dígitos, incluindo zeros à esquerda."""
    return f"{secrets.randbelow(1_000_000):06d}"


def gerar_codigo_interno():
    """Retorna 16 dígitos hexadecimais em grupos 1.3.3.3.3.3."""
    valor = secrets.token_hex(8).upper()
    tamanhos = (1, 3, 3, 3, 3, 3)
    grupos = []
    inicio = 0
    for tamanho in tamanhos:
        grupos.append(valor[inicio:inicio + tamanho])
        inicio += tamanho
    return ".".join(grupos)


def gerar_codigos_unicos(produto_id=None, tentativas=100):
    """Gera um par que não conflita com outro produto já persistido."""
    from app.produtos.models import Produto

    for _ in range(tentativas):
        sku = gerar_sku()
        codigo_interno = gerar_codigo_interno()
        conflito = Produto.query.filter(
            or_(Produto.sku == sku, Produto.codigo_interno == codigo_interno),
            Produto.id != produto_id if produto_id else true(),
        ).first()
        if conflito is None:
            return sku, codigo_interno
    raise RuntimeError("Não foi possível gerar códigos únicos para o produto.")


def validar_sku(valor):
    return bool(valor and SKU_RE.fullmatch(valor))


def validar_codigo_interno(valor):
    return bool(valor and CODIGO_INTERNO_RE.fullmatch(valor))
