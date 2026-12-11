from app.produtos.models import Produto
from app.produtos.categorias.models import CategoriaProduto
from app.produtos.configs.models import TipoProduto
from app import db
from pathlib import Path
import re

from app.produtos.codigos import gerar_codigo_interno, gerar_sku


def test_listar_produtos_vazio(client):
    resp = client.get("/produtos/")
    assert resp.status_code == 200
    text = resp.get_data(as_text=True)
    assert "Nenhum produto cadastrado" in text or "produtos" in text.lower()


def test_criar_editar_excluir_produto(client, app):
    with app.app_context():
        categoria = CategoriaProduto(nome="Categoria Teste")
        tipo = TipoProduto(nome="Tipo Teste")
        db.session.add_all([categoria, tipo])
        db.session.commit()
        categoria_id = categoria.id
        tipo_id = tipo.id

    payload = {
        "codigo": "TEST123",
        "nome": "Produto Teste",
        "categoria_id": str(categoria_id),
        "tipo_id": str(tipo_id),
        "classificacao_legal": "permitido",
        "classificacao_legal_fonte": "Decreto nº 11.615/2023, art. 12",
        "classificacao_legal_referencia": "https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2023/decreto/d11615.htm",
        "classificacao_legal_data_revisao": "2026-12-02",
        "classificacao_legal_observacao": "Revisão administrativa de teste.",
        "preco_fornecedor": "1000",
        "desconto_fornecedor": "0",
        "margem": "20",
        "ipi": "10",
        "ipi_tipo": "%",
        "difal": "5",
        "frete": "50",
        "imposto_venda": "0",
    }

    # Criar
    resp = client.post("/produtos/novo", data=payload, follow_redirects=True)
    assert resp.status_code == 200
    assert "Produto salvo com sucesso" in resp.get_data(as_text=True)

    with app.app_context():
        produto = Produto.query.filter_by(codigo="TEST123").first()
        assert produto is not None
        assert produto.classificacao_legal == "permitido"
        assert produto.classificacao_legal_fonte.startswith("Decreto")
        assert produto.classificacao_legal_data_revisao.isoformat() == "2026-12-02"
        assert re.fullmatch(r"\d{6}", produto.sku)
        assert re.fullmatch(r"[0-9A-F]\.(?:[0-9A-F]{3}\.){4}[0-9A-F]{3}", produto.codigo_interno)
        sku_original = produto.sku
        codigo_interno_original = produto.codigo_interno
        produto_id = produto.id

    # Editar
    payload["nome"] = "Produto Alterado"
    payload["preco_fornecedor"] = "1200"
    payload["margem"] = "25"
    payload["ipi"] = "12"
    payload["frete"] = "70"
    resp = client.post(f"/produtos/{produto_id}/editar", data=payload, follow_redirects=True)
    assert resp.status_code == 200
    assert "Produto salvo com sucesso" in resp.get_data(as_text=True)

    with app.app_context():
        produto = db.session.get(Produto, produto_id)
        assert produto.sku == sku_original
        assert produto.codigo_interno == codigo_interno_original

    # Excluir — a rota atual aceita POST, como o formulário administrativo.
    resp = client.post(f"/produtos/{produto_id}/excluir", follow_redirects=True)
    assert resp.status_code == 200
    assert "foi excluído com sucesso" in resp.get_data(as_text=True)


def test_formulario_oferece_salvar_permanecer_e_salvar_voltar():
    root = Path(__file__).resolve().parents[1]
    footer = (root / "app/produtos/templates/produtos/form/includes/_footer.html").read_text(encoding="utf-8")
    route = (root / "app/produtos/routes/main.py").read_text(encoding="utf-8")
    form = (root / "app/produtos/templates/produtos/form/produto_form.html").read_text(encoding="utf-8")

    assert 'name="__acao__" value="ficar"' in footer
    assert 'name="__acao__" value="lista"' in footer
    assert 'name="__aba_ativa"' in footer
    assert 'if acao == "lista"' in route
    assert 'salvo=1' in route
    assert 'params.get("salvo") === "1"' in form
    assert 'produtoAbaAtiva' in form


def test_geradores_preservam_formatos():
    assert re.fullmatch(r"\d{6}", gerar_sku())
    assert re.fullmatch(r"[0-9A-F]\.(?:[0-9A-F]{3}\.){4}[0-9A-F]{3}", gerar_codigo_interno())


def test_endpoint_gerar_codigos(client):
    resposta = client.get("/produtos/gerar-codigos")
    assert resposta.status_code == 200
    dados = resposta.get_json()
    assert re.fullmatch(r"\d{6}", dados["sku"])
    assert re.fullmatch(r"[0-9A-F]\.(?:[0-9A-F]{3}\.){4}[0-9A-F]{3}", dados["codigo_interno"])


def test_classificacao_legal_padrao_e_filtro_administrativo(client, app):
    with app.app_context():
        categoria = CategoriaProduto(nome="Categoria Classificação")
        tipo = TipoProduto(nome="Tipo Classificação")
        db.session.add_all([categoria, tipo])
        db.session.flush()
        sem_classificacao = Produto(
            codigo="SEM-CLASSIFICACAO",
            nome="Produto sem classificação",
            categoria_id=categoria.id,
            tipo_id=tipo.id,
            preco_fornecedor=100,
        )
        restrito = Produto(
            codigo="RESTRITO-CLASSIFICACAO",
            nome="Produto restrito",
            categoria_id=categoria.id,
            tipo_id=tipo.id,
            classificacao_legal="restrito",
            preco_fornecedor=100,
        )
        db.session.add_all([sem_classificacao, restrito])
        db.session.commit()

    resposta = client.get("/produtos/", query_string={"classificacao_legal": "restrito"})
    assert resposta.status_code == 200
    pagina = resposta.get_data(as_text=True)
    assert "Produto restrito" in pagina
    assert "Produto sem classificação" not in pagina

    with app.app_context():
        produto = Produto.query.filter_by(codigo="SEM-CLASSIFICACAO").one()
        assert produto.classificacao_legal == "nao_classificado"
