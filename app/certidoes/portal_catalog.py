from __future__ import annotations

import re
from typing import Any

PORTAIS = {
    "stm": {"nome": "STM", "descricao": "Certidão negativa militar", "url": "https://www.stm.jus.br/servicos-ao-cidadao/atendimentoaocidadao/certidao-negativa?view=default"},
    "mppi": {"nome": "MPPI", "descricao": "Certidão negativa estadual", "url": "https://www.mppi.mp.br/consulta-publica/certidao_negativa/index"},
    "mpf": {"nome": "MPF", "descricao": "Certidão negativa federal", "url": "https://aplicativos.mpf.mp.br/ouvidoria/app/cidadao/certidao"},
    "tjpi": {"nome": "TJPI", "descricao": "Certidão unificada", "url": "https://europa.tjpi.jus.br/certidao/unificada"},
    "tse": {"nome": "TSE", "descricao": "Certidão eleitoral", "url": "https://www.tse.jus.br/servicos-eleitorais/autoatendimento-eleitoral#/"},
    "cjf": {"nome": "CJF", "descricao": "Certidão negativa federal", "url": "https://www.cjf.jus.br/cjf/certidao-negativa"},
    "pc_pi": {"nome": "PC-PI", "descricao": "Solicitação de certidão policial", "url": "https://portal.pi.gov.br/pc/formulario-solicitacao-certidao/"},
}


def _digits(value: Any) -> str:
    return re.sub(r"\D", "", str(value or ""))


def cliente_payload(cliente) -> dict[str, Any]:
    endereco = next((item for item in (cliente.enderecos or []) if item.tipo == "residencial"), None)
    contatos = {str(item.tipo or "").lower(): item.valor for item in (cliente.contatos or []) if item.valor}
    return {
        "id": cliente.id,
        "nome": cliente.nome or "",
        "nome_completo": cliente.nome or "",
        "cpf": _digits(cliente.documento),
        "documento": cliente.documento or "",
        "rg": cliente.rg or "",
        "rg_emissor": cliente.rg_emissor or "",
        "data_nascimento": cliente.data_nascimento.isoformat() if cliente.data_nascimento else "",
        "estado_civil": cliente.estado_civil or "",
        "profissao": cliente.profissao or "",
        "nome_pai": cliente.nome_pai or "",
        "nome_mae": cliente.nome_mae or "",
        "email": contatos.get("email", ""),
        "telefone": contatos.get("telefone") or contatos.get("celular") or "",
        "celular": contatos.get("celular", ""),
        "cep": _digits(getattr(endereco, "cep", "")),
        "logradouro": getattr(endereco, "logradouro", "") or "",
        "endereco": getattr(endereco, "logradouro", "") or "",
        "numero": getattr(endereco, "numero", "") or "",
        "complemento": getattr(endereco, "complemento", "") or "",
        "bairro": getattr(endereco, "bairro", "") or "",
        "cidade": getattr(endereco, "cidade", "") or "",
        "estado": getattr(endereco, "estado", "") or "",
        "uf": getattr(endereco, "estado", "") or "",
        "naturalidade": getattr(cliente, "naturalidade", None) or "",
        "nacionalidade": _nacionalidade(getattr(cliente, "nacionalidade", None)),
        "rg_data_emissao": _rg_data_emissao(cliente),
        "documento_identificacao_url": _documento_identificacao_url(cliente),
    }


def _nacionalidade(valor) -> str:
    texto = str(valor or "").strip()
    return "Brasileira" if texto.upper() in {"", "BRA", "BR", "BRASIL", "BRASILEIRO", "BRASILEIRA"} else texto


def _rg_data_emissao(cliente) -> str:
    data = getattr(cliente, "rg_data_emissao", None)
    if not data:
        rgs = [d for d in (getattr(cliente, "documentos", None) or [])
               if "RG" in (d.categoria or d.tipo or "").strip().upper() and d.data_emissao]
        data = max((d.data_emissao for d in rgs), default=None)
    return data.isoformat() if data else ""


def _documento_identificacao_url(cliente) -> str:
    try:
        from flask import url_for
        from app.clientes.routes.documentos import documento_identificacao
        if not documento_identificacao(cliente):
            return ""
        return url_for("clientes.documento_identificacao_arquivo", cliente_id=cliente.id, _external=True)
    except Exception:
        return ""
