from decimal import Decimal
from uuid import uuid4

from flask import current_app
from sqlalchemy import event, inspect

from app import db
from app.loja.routes import buscar_produtos
from app.produtos.categorias.models import CategoriaProduto
from app.produtos.configs.models import CalibreProduto, MarcaProduto
from app.produtos.models import Produto


def test_comparator_search_loads_category_and_caliber_without_per_item_queries(app):
    tag = uuid4().hex[:10]
    produtos = []
    for index in range(3):
        categoria = CategoriaProduto(nome=f"Categoria Perf {tag} {index}")
        calibre = CalibreProduto(nome=f"Calibre Perf {tag} {index}")
        produtos.append(
            Produto(
                codigo=f"PERF-{tag}-{index}",
                nome=f"Produto Performance {tag} {index}",
                slug=f"produto-performance-{tag}-{index}",
                visivel_loja=True,
                categoria=categoria,
                calibre_rel=calibre,
                preco_a_vista=Decimal("100.00"),
            )
        )
    db.session.add_all(produtos)
    db.session.commit()
    db.session.expire_all()

    statements = []

    def registrar_select(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().lower().startswith("select"):
            statements.append(statement)

    engine = db.engine
    event.listen(engine, "before_cursor_execute", registrar_select)
    try:
        with current_app.test_request_context(
            "/api/produtos/buscar", query_string={"q": f"Produto Performance {tag}"}
        ):
            response = buscar_produtos()
            payload = response.get_json()
    finally:
        event.remove(engine, "before_cursor_execute", registrar_select)

    assert len(payload["produtos"]) == 3
    assert len(statements) == 1
    assert {item["categoria"] for item in payload["produtos"]} == {
        f"Categoria Perf {tag} {index}" for index in range(3)
    }
    assert {item["calibre"] for item in payload["produtos"]} == {
        f"Calibre Perf {tag} {index}" for index in range(3)
    }


def test_category_facets_count_products_without_loading_relationship_collections(app):
    tag = uuid4().hex[:10]
    categoria_a = CategoriaProduto(nome=f"Categoria Faceta A {tag}")
    categoria_b = CategoriaProduto(nome=f"Categoria Faceta B {tag}")
    marca_a = MarcaProduto(nome=f"Marca Faceta A {tag}")
    marca_b = MarcaProduto(nome=f"Marca Faceta B {tag}")
    calibre_a = CalibreProduto(nome=f"Calibre Faceta A {tag}")
    calibre_b = CalibreProduto(nome=f"Calibre Faceta B {tag}")
    db.session.add_all([categoria_a, categoria_b, marca_a, marca_b, calibre_a, calibre_b])
    db.session.flush()

    db.session.add_all(
        [
            Produto(
                codigo=f"FAC-{tag}-1", nome=f"Produto Faceta {tag} 1",
                categoria=categoria_a, marca_rel=marca_a, calibre_rel=calibre_a,
            ),
            Produto(
                codigo=f"FAC-{tag}-2", nome=f"Produto Faceta {tag} 2",
                categoria=categoria_a, marca_rel=marca_b, calibre_rel=calibre_b,
            ),
            Produto(
                codigo=f"FAC-{tag}-3", nome=f"Produto Faceta {tag} 3",
                categoria=categoria_b, marca_rel=marca_a, calibre_rel=calibre_a,
            ),
        ]
    )
    db.session.commit()

    from app.loja.routes import _carregar_facetas_categoria

    marcas, calibres = _carregar_facetas_categoria(categoria_a.id, [categoria_a.id])
    db.session.expire_all()

    contagens = {marca.nome: total for marca, total in marcas}
    assert contagens == {marca_a.nome: 2, marca_b.nome: 1}
    assert {calibre.nome for calibre in calibres} == {calibre_a.nome, calibre_b.nome}
    assert "produtos" in inspect(marcas[0][0]).unloaded
    assert all("produtos" in inspect(calibre).unloaded for calibre in calibres)
