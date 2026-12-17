from scripts.check_frontend_governance import TemplateAudit, ratchet_baseline, regressions


def audit(source):
    parser = TemplateAudit(source, "tests/fixture.html")
    parser.feed(source)
    return parser.finish()


def test_audit_detects_images_without_dimensions_unlabelled_controls_and_unpinned_cdn():
    findings = audit(
        '''
        <form>
          <input id="nome" type="text">
          <img src="/static/produto.jpg" alt="Produto">
          <script src="https://cdn.jsdelivr.net/npm/exemplo/dist/app.js"></script>
        </form>
        '''
    )

    assert findings["img-dimensions"] == 1
    assert findings["form-control-label"] == 1
    assert findings["cdn-version"] == 1
    assert findings["cdn-sri"] == 1
    assert findings["cdn-crossorigin"] == 1
    assert findings["cdn-referrerpolicy"] == 1


def test_audit_accepts_intrinsic_dimensions_labels_and_versioned_sri_assets():
    integrity = "sha384-" + "A" * 48
    findings = audit(
        f'''
        <form>
          <label for="nome">Nome</label>
          <input id="nome" type="text">
          <label>Observação <textarea></textarea></label>
          <input aria-label="Busca" type="search">
          <img src="/static/produto.jpg" alt="Produto" width="640" height="480">
          <script src="https://cdn.jsdelivr.net/npm/exemplo@1.2.3/dist/app.js"
                  integrity="{integrity}" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
        </form>
        '''
    )

    assert not findings


def test_audit_accepts_explicit_aspect_ratio_as_image_reservation():
    findings = audit('<img src="/static/banner.webp" style="aspect-ratio: 16 / 9" alt="Banner">')
    assert "img-dimensions" not in findings


def test_regressions_compare_per_file_and_rule_and_allow_reductions():
    baseline = {
        "semantic:app/templates/home.html": {"img-dimensions": 2, "cdn-sri": 1},
        "eslint:app/static/js/home.js": {"no-undef": 1},
    }
    current = {
        "semantic:app/templates/home.html": {"img-dimensions": 1, "cdn-sri": 2},
        "eslint:app/static/js/new.js": {"no-undef": 1},
    }

    assert regressions(baseline, current) == [
        ("eslint:app/static/js/new.js", "no-undef", 0, 1),
        ("semantic:app/templates/home.html", "cdn-sri", 1, 2),
    ]


def test_ratchet_baseline_accepts_equal_or_lower_limits_and_removes_zero_entries():
    baseline = {
        "semantic:app/templates/home.html": {"img-dimensions": 2, "cdn-sri": 1},
        "eslint:app/static/js/home.js": {"no-undef": 1},
    }
    current = {
        "semantic:app/templates/home.html": {"img-dimensions": 1, "cdn-sri": 1},
    }

    reduced, problems = ratchet_baseline(baseline, current)

    assert problems == []
    assert reduced == current


def test_ratchet_baseline_rejects_any_increase_without_returning_new_limits():
    baseline = {"semantic:app/templates/home.html": {"img-dimensions": 1}}
    current = {
        "semantic:app/templates/home.html": {"img-dimensions": 1, "cdn-sri": 1},
    }

    reduced, problems = ratchet_baseline(baseline, current)

    assert reduced is None
    assert problems == [
        ("semantic:app/templates/home.html", "cdn-sri", 0, 1),
    ]



def test_active_alerts_and_pdv_scripts_are_included_and_parse():
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    cases = [
        (
            "app/static/js/alertas.js",
            "app/alertas/templates/alertas.html",
            "filename='js/alertas.js'",
        ),
        (
            "app/vendas/static/vendas/pdv_script.js",
            "app/vendas/templates/vendas/pdv_form.html",
            "filename='vendas/pdv_script.js'",
        ),
    ]

    for script, template, include in cases:
        assert include in (root / template).read_text(encoding="utf-8")
        result = subprocess.run(
            ["node", "--check", script],
            cwd=root,
            text=True,
            capture_output=True,
            check=False,
        )
        assert result.returncode == 0, f"{script}: {result.stderr}"

    alertas_js = (root / "app/static/js/alertas.js").read_text(encoding="utf-8")
    alertas_css = (root / "app/static/css/alertas.css").read_text(encoding="utf-8")
    pdv_js = (root / "app/vendas/static/vendas/pdv_script.js").read_text(encoding="utf-8")
    assert ".notificacao-item.lida" not in alertas_js
    assert ".notificacao-item.lida" in alertas_css
    assert "```" not in pdv_js
    assert "{% extends" not in pdv_js


def test_prioritized_active_templates_have_no_unlabelled_controls():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    templates = [
        "app/loja/templates/loja/cliente/documentos.html",
        "app/loja/templates/loja/cliente/enderecos.html",
        "app/vendas/templates/vendas/form.html",
        "app/clientes/templates/clientes/abas/armas.html",
        "app/clientes/templates/clientes/abas/armas_editar.html",
    ]

    for relative_path in templates:
        source = (root / relative_path).read_text(encoding="utf-8")
        findings = audit(source)
        assert findings.get("form-control-label", 0) == 0, relative_path


def test_prioritized_image_templates_render_reserved_slots_and_lazy_images():
    import re
    import subprocess
    from pathlib import Path
    from types import SimpleNamespace

    from jinja2 import Environment

    root = Path(__file__).resolve().parents[1]
    index_path = "app/catalogo/templates/catalogo/index.html"
    catalog_product_path = "app/catalogo/templates/catalogo/produto.html"
    store_product_path = "app/loja/templates/loja/produto_detalhe.html"
    image_style = 'style="aspect-ratio: auto 1 / 1;"'
    environment = Environment(autoescape=True)
    environment.globals.update(
        convert_image_url=lambda url, *_: url or "/static/img/placeholder.jpg",
        convert_thumb_url=lambda url, *_: url or "/static/img/placeholder.jpg",
        gerar_link=lambda url: url or "/static/img/placeholder.jpg",
        imagem_otimizada=lambda url, width: f"{url}?w={width}",
        url_for=lambda *_args, **_kwargs: "/",
    )
    item = SimpleNamespace(
        nome="Produto teste",
        nome_comercial="Produto teste",
        foto_url="/static/img/produto.webp",
        slug="produto-teste",
    )
    context = {
        "p": item,
        "produto": item,
        "foto": SimpleNamespace(url=item.foto_url),
        "loop": SimpleNamespace(index=1, index0=0, first=True),
        "thumb": item.foto_url,
        "fallback": item.foto_url,
        "foto_full": item.foto_url,
        "foto_thumb": item.foto_url,
        "foto_inicial_full": item.foto_url,
        "nome_display": item.nome,
        "fotos_catalogo": [SimpleNamespace(url=item.foto_url)],
        "fotos_loja": [SimpleNamespace(url=item.foto_url)],
        "url_detalhe_original": item.foto_url,
        "youtube_id": "dQw4w9WgXcQ",
        "video": SimpleNamespace(titulo="Vídeo", url=item.foto_url),
        "tour360_frames": [item.foto_url],
    }

    for relative_path in (index_path, catalog_product_path, store_product_path):
        source = (root / relative_path).read_text(encoding="utf-8")
        assert audit(source).get("img-dimensions", 0) == 0, relative_path
        source_markup = source.split("{% block extra_js %}", 1)[0]
        image_tags = re.findall(r"<img\b[^>]*>", source_markup)
        rendered_tags = [
            environment.from_string(tag).render(**context)
            for tag in image_tags
            if image_style in tag
        ]
        assert rendered_tags, f"{relative_path}: nenhuma imagem responsiva foi renderizada"
        assert audit("".join(rendered_tags)).get("img-dimensions", 0) == 0, relative_path

    index = (root / index_path).read_text(encoding="utf-8")
    assert 'loading="lazy"' in index
    catalog_base = (root / "app/catalogo/templates/catalogo/base.html").read_text(encoding="utf-8")
    catalog_product = (root / catalog_product_path).read_text(encoding="utf-8")
    store_product = (root / store_product_path).read_text(encoding="utf-8")
    assert "aspect-ratio: 1;" in catalog_base
    assert "height: 220px;" in catalog_base and "height: 230px;" in catalog_base
    assert "object-fit: contain;" in catalog_base
    assert "aspect-ratio: 1;" in catalog_product
    assert "height: 300px;" in catalog_product
    assert ".cat-gallery-main { height: 420px; }" in catalog_product
    assert "object-fit: contain;" in catalog_product
    assert 'sizes="(max-width: 991px) 100vw, 58vw"' in store_product
    assert "object-fit: contain;" in store_product
    assert ".produto-lightbox-dialog { height: 84vh; }" in store_product

    renderer = re.search(r"function renderCardGrid\(produtos\) \{[\s\S]*?\n    \}", index)
    assert renderer, "renderCardGrid não encontrado"
    javascript = "\n".join(
        (
            "const PROD_URL = '/produto/';",
            "function fmtPreco(value) { return String(value); }",
            renderer.group(0),
            "process.stdout.write(renderCardGrid([{slug:'teste',foto:'/produto.webp',nome:'Teste',preco:0}]));",
        )
    )
    result = subprocess.run(
        ["node", "-e", javascript],
        cwd=root,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert image_style in result.stdout
    assert 'loading="lazy"' in result.stdout
    assert 'data-src="/produto.webp"' in result.stdout


def test_armas_edit_templates_render_unique_ids_and_matching_labels():
    from collections import Counter
    from html.parser import HTMLParser
    from pathlib import Path
    from types import SimpleNamespace

    from jinja2 import Environment, FileSystemLoader

    root = Path(__file__).resolve().parents[1]

    class IdAndNameAudit(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.ids = []
            self.label_targets = []
            self.names = []

        def handle_starttag(self, tag, attrs):
            values = dict(attrs)
            if values.get("id"):
                self.ids.append(values["id"])
            if tag == "label" and values.get("for"):
                self.label_targets.append(values["for"])
            if values.get("name"):
                self.names.append(values["name"])

    def arma(arma_id):
        return SimpleNamespace(
            id=arma_id,
            tipo="Pistola",
            funcionamento="SEMIAUTOMATICA",
            marca="Marca",
            modelo="Modelo",
            calibre="9mm",
            numero_serie=f"SERIE-{arma_id}",
            emissor_craf="SIGMA",
            numero_sigma=f"SIGMA-{arma_id}",
            categoria_adquirente="CAC",
            data_validade_craf=None,
            validade_indeterminada=False,
            caminho_craf=None,
        )

    environment = Environment(loader=FileSystemLoader(root / "app/clientes/templates"), autoescape=True)
    environment.globals.update(url_for=lambda *args, **kwargs: "#", csrf_token=lambda: "token")
    armas = [arma(101), arma(202)]
    cliente = SimpleNamespace(id=7, armas=armas)
    template_contexts = [
        (
            "app/clientes/templates/clientes/abas/armas.html",
            {
                "cliente": cliente,
                "TIPOS_ARMA": [],
                "FUNCIONAMENTO_ARMA": [],
                "EMISSORES_CRAF": [],
                "CATEGORIAS_ADQUIRENTE": [],
            },
        ),
        (
            "app/clientes/templates/clientes/abas/armas_editar.html",
            {
                "cliente": cliente,
                "arma": armas[0],
                "tipos_arma": [],
                "funcionamento_arma": [],
                "emissores_craf": [],
                "categorias_adquirente": [],
            },
        ),
    ]
    preserved_names = {
        "tipo",
        "funcionamento",
        "marca",
        "modelo",
        "calibre",
        "numero_serie",
        "emissor_craf",
        "numero_sigma",
        "categoria_adquirente",
        "data_validade_craf",
        "validade_indeterminada",
    }

    for relative_path, context in template_contexts:
        source = (root / relative_path).read_text(encoding="utf-8")
        rendered = environment.from_string(source).render(**context)
        assert audit(rendered).get("form-control-label", 0) == 0, relative_path

        markup = IdAndNameAudit()
        markup.feed(rendered)
        duplicates = [element_id for element_id, count in Counter(markup.ids).items() if count > 1]
        assert not duplicates, f"{relative_path}: IDs repetidos {duplicates}"
        assert set(markup.label_targets).issubset(markup.ids), relative_path
        assert preserved_names.issubset(markup.names), relative_path


def test_reviewed_cdn_assets_have_exact_base64_sha384_and_referrer_policy():
    import base64
    from collections import Counter
    from html.parser import HTMLParser
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    expected_assets = {
        "https://cdn.jsdelivr.net/npm/imask@7.6.1/dist/imask.min.js": (
            "sha384-UO8YwPv//GjwHj93ZlwXcDNjv3BSxdBFUB2jtiOuL3d/a0kS9E8sYvHjTBkQI8u8",
            2,
        ),
        "https://cdn.jsdelivr.net/npm/marked@12.0.2/marked.min.js": (
            "sha384-/TQbtLCAerC3jgaim+N78RZSDYV7ryeoBCVqTuzRrFec2akfBkHS7ACQ3PQhvMVi",
            1,
        ),
        "https://code.jquery.com/jquery-3.6.0.min.js": (
            "sha384-vtXRMe3mGCbOeY7l30aIg8H9p3GdeSe4IFlP6G8JMa7o7lXvnz3GFKzPxzJdPfGK",
            2,
        ),
        "https://cdn.jsdelivr.net/npm/select2@4.1.0-rc.0/dist/css/select2.min.css": (
            "sha384-OXVF05DQEe311p6ohU11NwlnX08FzMCsyoXzGOaL+83dKAb3qS17yZJxESl8YrJQ",
            1,
        ),
        "https://cdn.jsdelivr.net/npm/select2-bootstrap-5-theme@1.3.0/dist/select2-bootstrap-5-theme.min.css": (
            "sha384-IrMr0LFnIMa9H6HhC5VVqVuWNEIwspnRLKQc0SUyPj4Cy4s02DiWDZEoJOo5WNK6",
            1,
        ),
        "https://cdn.jsdelivr.net/npm/select2@4.1.0-rc.0/dist/js/select2.min.js": (
            "sha384-d3UHjPdzJkZuk5H3qKYMLRyWLAQBJbby2yr2Q58hXXtAGF8RSNO9jpLDlKKPv5v3",
            1,
        ),
        "https://cdnjs.cloudflare.com/ajax/libs/jquery.mask/1.14.16/jquery.mask.min.js": (
            "sha384-6LwNpGeYDjlORU0Q5rfxEC8SQO6/FTh/VecUcvFvNx1gLMdX5dm8y1Y739D3lFSW",
            1,
        ),
        "https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js": (
            "sha384-vsrfeLOOY6KuIYKDlmVH5UiBmgIdB1oEf7p01YgWHuqmOHfZr374+odEv96n9tNC",
            2,
        ),
    }
    # dashboard.html has no current route reference but is retained as a legacy variant.
    reviewed_templates = (
        "app/carrinho/templates/carrinho/checkout.html",
        "app/clientes/templates/clientes/form_cliente.html",
        "app/loja/templates/loja/comparador.html",
        "app/loja_admin/templates/loja_admin/base_admin.html",
        "app/produtos/templates/produtos/form/produto_form.html",
        "app/templates/base.html",
        "app/templates/dashboard.html",
        "app/templates/dashboard_v2.html",
        "app/templates/pedidos/novo.html",
    )

    class ExternalResourceParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.resources = []

        def handle_starttag(self, tag, attrs):
            attributes = {name: value or "" for name, value in attrs}
            if tag == "script":
                url = attributes.get("src", "")
            elif tag == "link" and "stylesheet" in attributes.get("rel", "").lower().split():
                url = attributes.get("href", "")
            else:
                return
            if url.startswith(("https://", "http://")):
                self.resources.append((url, attributes))

    resources = []
    for template in reviewed_templates:
        parser = ExternalResourceParser()
        parser.feed((root / template).read_text(encoding="utf-8"))
        resources.extend(parser.resources)

    assert Counter(url for url, _ in resources) == Counter(
        {url: count for url, (_, count) in expected_assets.items()}
    )
    for url, attributes in resources:
        integrity, _ = expected_assets[url]
        assert attributes.get("integrity") == integrity
        assert attributes.get("crossorigin", "").lower() == "anonymous"
        assert attributes.get("referrerpolicy", "").lower() == "strict-origin-when-cross-origin"
        assert len(base64.b64decode(integrity.removeprefix("sha384-"), validate=True)) == 48


def test_customer_and_product_forms_do_not_reload_base_jquery():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    base = (root / "app/templates/base.html").read_text(encoding="utf-8")
    customer = (root / "app/clientes/templates/clientes/form_cliente.html").read_text(encoding="utf-8")
    customer_edit = (root / "app/clientes/templates/clientes/editar.html").read_text(encoding="utf-8")
    product = (root / "app/produtos/templates/produtos/form/produto_form.html").read_text(encoding="utf-8")

    assert base.count("jquery-3.6.0.min.js") == 1
    assert "jquery-3.6.4.min.js" not in customer
    assert "document.addEventListener(\"DOMContentLoaded\"" in customer
    assert "{% include \"clientes/form_cliente.html\" %}" in customer_edit
    assert '{% extends "base.html" %}' in customer_edit
    assert '{% extends "base.html" %}' in product
    assert "jquery-3.6.0.min.js" not in product
