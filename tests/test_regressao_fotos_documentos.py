from types import SimpleNamespace

import pytest

from app import db
from app.clientes.models import Arma, Cliente, Documento
from app.produtos.routes.main import _foto_url_para_visualizacao, _imagem_url_para_visualizacao
import app.clientes.routes.documentos as documentos_routes
import app.clientes.routes.armas as armas_routes


def test_visualizacao_prefere_foto_principal_da_galeria():
    produto = SimpleNamespace(
        foto_url="https://cdn.exemplo.test/legada.jpg",
        fotos=[
            SimpleNamespace(url="https://cdn.exemplo.test/outra.jpg", eh_principal=False),
            SimpleNamespace(url="https://cdn.exemplo.test/principal.jpg", eh_principal=True),
        ],
    )

    assert _foto_url_para_visualizacao(produto) == "https://cdn.exemplo.test/principal.jpg"


def test_visualizacao_usa_primeira_foto_se_galeria_nao_marcou_principal():
    produto = SimpleNamespace(
        foto_url="https://cdn.exemplo.test/legada.jpg",
        fotos=[
            SimpleNamespace(url="https://cdn.exemplo.test/primeira.jpg", eh_principal=False),
            SimpleNamespace(url="https://cdn.exemplo.test/segunda.jpg", eh_principal=False),
        ],
    )

    assert _foto_url_para_visualizacao(produto) == "https://cdn.exemplo.test/primeira.jpg"


def test_visualizacao_mantem_fallback_para_foto_legada():
    produto = SimpleNamespace(foto_url="https://cdn.exemplo.test/legada.jpg", fotos=[])

    assert _foto_url_para_visualizacao(produto) == "https://cdn.exemplo.test/legada.jpg"


def test_visualizacao_usa_cdn_direto_para_foto_publica(app):
    with app.test_request_context():
        url = _imagem_url_para_visualizacao(
            "https://cdn.m4tatica.com.br/produtos/teste/foto.webp"
        )

    assert url == "https://cdn.m4tatica.com.br/produtos/teste/foto.webp"


def test_visualizacao_mantem_proxy_para_foto_privada_ou_legada(app):
    with app.test_request_context():
        url = _imagem_url_para_visualizacao(
            "https://storage.exemplo.test/clientes/privado/foto.jpg"
        )

    assert "imagem-proxy" in url
    assert "clientes/privado/foto.jpg" in url


@pytest.mark.parametrize(
    ("mime_type", "disposicao"),
    [("application/pdf", "inline"), ("text/html", "attachment")],
)
def test_abrir_documento_transmite_sem_redirecionar_e_aplica_headers_seguros(
    client, app, monkeypatch, mime_type, disposicao
):
    class CorpoSintetico:
        fechado = False

        def iter_chunks(self, chunk_size):
            assert chunk_size == 64 * 1024
            yield b"arquivo sintetico"

        def close(self):
            self.fechado = True

    corpo = CorpoSintetico()

    class R2Sintetico:
        def get_object(self, *, Bucket, Key):
            assert Bucket == "m4-clientes-docs"
            assert Key == "clientes/teste/documento-sintetico.pdf"
            return {"Body": corpo, "ContentType": mime_type}

    monkeypatch.setattr(documentos_routes, "get_s3", lambda: R2Sintetico())

    with app.app_context():
        cliente = Cliente(nome="Cliente Sintético - teste de documento")
        db.session.add(cliente)
        db.session.flush()
        documento = Documento(
            cliente_id=cliente.id,
            tipo="Teste",
            caminho_arquivo="clientes/teste/documento-sintetico.pdf",
            nome_original="documento-sintetico.pdf",
            mime_type=mime_type,
        )
        db.session.add(documento)
        db.session.commit()
        cliente_id, documento_id = cliente.id, documento.id

    try:
        resposta = client.get(f"/clientes/documentos/{documento_id}/abrir")

        assert resposta.status_code == 200
        assert resposta.data == b"arquivo sintetico"
        assert resposta.mimetype == mime_type
        assert resposta.headers["Content-Disposition"] == f'{disposicao}; filename="documento-sintetico.pdf"'
        assert resposta.headers["Cache-Control"] == "private, no-store"
        assert resposta.headers["X-Content-Type-Options"] == "nosniff"
        assert resposta.headers["Content-Security-Policy"] == (
            "sandbox; default-src 'none'; base-uri 'none'; "
            "form-action 'none'; frame-ancestors 'none'"
        )
        assert "Location" not in resposta.headers
        assert corpo.fechado
    finally:
        with app.app_context():
            documento = db.session.get(Documento, documento_id)
            cliente = db.session.get(Cliente, cliente_id)
            if documento:
                db.session.delete(documento)
            if cliente:
                db.session.delete(cliente)
            db.session.commit()


def test_abrir_documento_exige_login(client, app):
    anterior = app.config.get("LOGIN_DISABLED", False)
    app.config["LOGIN_DISABLED"] = False
    try:
        resposta = client.get("/clientes/documentos/999999/abrir")
        assert resposta.status_code == 302
        assert "/login" in resposta.headers["Location"]
    finally:
        app.config["LOGIN_DISABLED"] = anterior


@pytest.mark.parametrize(
    ("mime_type", "disposicao", "mime_esperado"),
    [
        ("application/pdf", "inline", "application/pdf"),
        ("application/octet-stream", "inline", "application/pdf"),
        ("text/html", "attachment", "text/html"),
    ],
)
def test_abrir_craf_transmite_sem_redirecionar_e_aplica_headers_seguros(
    client, app, monkeypatch, mime_type, disposicao, mime_esperado
):
    class CorpoSintetico:
        fechado = False

        def iter_chunks(self, chunk_size):
            assert chunk_size == 64 * 1024
            yield b"CRAF sintetico; nenhum documento real"

        def close(self):
            self.fechado = True

    corpo = CorpoSintetico()

    class R2Sintetico:
        def get_object(self, *, Bucket, Key):
            assert Bucket == "m4-clientes-docs"
            assert Key == "clientes/teste/craf-sintetico.pdf"
            return {"Body": corpo, "ContentType": mime_type}

    monkeypatch.setattr(armas_routes, "get_s3", lambda: R2Sintetico())

    with app.app_context():
        cliente = Cliente(nome="Cliente Sintético - teste de CRAF")
        db.session.add(cliente)
        db.session.flush()
        arma = Arma(
            cliente_id=cliente.id,
            caminho_craf="clientes/teste/craf-sintetico.pdf",
        )
        db.session.add(arma)
        db.session.commit()
        cliente_id, arma_id = cliente.id, arma.id

    try:
        resposta = client.get(f"/clientes/armas/{arma_id}/abrir")

        assert resposta.status_code == 200
        assert resposta.data == b"CRAF sintetico; nenhum documento real"
        assert resposta.mimetype == mime_esperado
        assert resposta.headers["Content-Disposition"] == (
            f'{disposicao}; filename="craf-sintetico.pdf"'
        )
        assert resposta.headers["Cache-Control"] == "private, no-store"
        assert resposta.headers["X-Content-Type-Options"] == "nosniff"
        assert resposta.headers["Content-Security-Policy"] == (
            "sandbox; default-src 'none'; base-uri 'none'; "
            "form-action 'none'; frame-ancestors 'none'"
        )
        assert "Location" not in resposta.headers
        assert corpo.fechado
    finally:
        with app.app_context():
            arma = db.session.get(Arma, arma_id)
            cliente = db.session.get(Cliente, cliente_id)
            if arma:
                db.session.delete(arma)
            if cliente:
                db.session.delete(cliente)
            db.session.commit()


def test_abrir_craf_exige_login(client, app):
    anterior = app.config.get("LOGIN_DISABLED", False)
    app.config["LOGIN_DISABLED"] = False
    try:
        resposta = client.get("/clientes/armas/999999999/abrir")
        assert resposta.status_code == 302
        assert "/login" in resposta.headers["Location"]
    finally:
        app.config["LOGIN_DISABLED"] = anterior
