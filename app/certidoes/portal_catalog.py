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
    enderecos = list(cliente.enderecos or [])
    endereco = next((item for item in enderecos if item.tipo == "residencial"), None)
    endereco_prof = next((item for item in enderecos if item.tipo == "profissional"), None)
    contatos = {str(item.tipo or "").lower(): item.valor for item in (cliente.contatos or []) if item.valor}
    armas = list(getattr(cliente, "armas", None) or [])
    return {
        "id": cliente.id,
        "nome": cliente.nome or "",
        "nome_completo": cliente.nome or "",
        "cpf": _digits(cliente.documento),
        "documento": cliente.documento or "",
        "sexo": cliente.sexo or "",
        "rg": cliente.rg or "",
        "rg_emissor": cliente.rg_emissor or "",
        "data_nascimento": cliente.data_nascimento.isoformat() if cliente.data_nascimento else "",
        "estado_civil": cliente.estado_civil or "",
        "profissao": cliente.profissao or "",
        "nome_pai": cliente.nome_pai or "",
        "nome_mae": cliente.nome_mae or "",
        "email": contatos.get("email", ""),
        "telefone": contatos.get("telefone") or contatos.get("celular") or "",
        "telefone_fixo": contatos.get("telefone", ""),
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
        "pais_nascimento": getattr(cliente, "pais_nascimento", None) or "",
        "uf_nascimento": getattr(cliente, "uf_nascimento", None) or "",
        "municipio_nascimento": getattr(cliente, "municipio_nascimento", None) or "",
        "uf_rg_emissao": getattr(cliente, "uf_rg_emissao", None) or "",
        "titulo_eleitoral": getattr(cliente, "titulo_eleitoral", None) or "",
        "aposentado": bool(getattr(cliente, "aposentado", False)),
        "categoria_sinarm": getattr(cliente, "categoria_sinarm", None) or "",
        "procurador_ativo": bool(getattr(cliente, "procurador_ativo", False)),
        "procurador_nome": getattr(cliente, "procurador_nome", None) or "",
        "procurador_cpf": _digits(getattr(cliente, "procurador_cpf", None)),
        "procurador_email": getattr(cliente, "procurador_email", None) or "",
        "cnpj_emp": _digits(getattr(cliente, "cnpj_emp", None)),
        "razao_social_prof": getattr(cliente, "razao_social_prof", None) or "",
        "cep_prof": _digits(getattr(endereco_prof, "cep", "")),
        "endereco_prof": getattr(endereco_prof, "logradouro", "") or "",
        "numero_prof": getattr(endereco_prof, "numero", "") or "",
        "complemento_prof": getattr(endereco_prof, "complemento", "") or "",
        "bairro_prof": getattr(endereco_prof, "bairro", "") or "",
        "cidade_prof": getattr(endereco_prof, "cidade", "") or "",
        "estado_prof": getattr(endereco_prof, "estado", "") or "",
        "telefone_comercial": contatos.get("telefone_comercial", ""),
        "texto_necessidade": getattr(cliente, "texto_necessidade", None) or "",
        "texto_armazenamento_seguro": getattr(cliente, "texto_armazenamento_seguro", None) or "",
        "armas": [{
            "id": getattr(a, "id", None),
            "tipo": getattr(a, "tipo", None) or "",
            "funcionamento": getattr(a, "funcionamento", None) or "",
            "marca": getattr(a, "marca", None) or "",
            "modelo": getattr(a, "modelo", None) or "",
            "calibre": getattr(a, "calibre", None) or "",
            "numero_serie": getattr(a, "numero_serie", None) or "",
            "quantidade_canos": getattr(a, "quantidade_canos", None) or "",
            "capacidade_tiros": getattr(a, "capacidade_tiros", None) or "",
            "quantidade_raias": getattr(a, "quantidade_raias", None) or "",
            "numero_nota_fiscal": getattr(a, "numero_nota_fiscal", None) or "",
            "cnpj_revendedor": _digits(getattr(a, "cnpj_revendedor", None)),
            "razao_social_revendedor": getattr(a, "razao_social_revendedor", None) or "",
            "pais_fabricacao": getattr(a, "pais_fabricacao", None) or "",
            "comprimento_cano": getattr(a, "comprimento_cano", None) or "",
            "unidade_comprimento_cano": getattr(a, "unidade_comprimento_cano", None) or "",
            "tipo_alma": getattr(a, "tipo_alma", None) or "",
            "sentido_raias": getattr(a, "sentido_raias", None) or "",
            "acabamento": getattr(a, "acabamento", None) or "",
            "data_aquisicao": a.data_aquisicao.isoformat() if getattr(a, "data_aquisicao", None) else "",
            "data_nota_fiscal": a.data_nota_fiscal.isoformat() if getattr(a, "data_nota_fiscal", None) else "",
        } for a in armas],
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
