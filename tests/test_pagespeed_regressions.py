import json
from pathlib import Path

import pytest
from flask import Flask, session

from app.loja.routes import _index_cache_key, normalizar_foto_loja
from app.catalogo.image_url_helper import convert_resized_url, convert_thumb_url
from app.utils import image_proxy
from app.utils.image_proxy import _resize_image
from app.produtos.models import ProdutoVideo, ProdutoTour360, produto_acessorios
from app.produtos.routes.fotos import _video_extension
from app.utils.youtube import normalizar_video_publico, youtube_embed_url, youtube_video_id


ROOT = Path(__file__).resolve().parents[1]
LOJA_TEMPLATES = ROOT / "app" / "loja" / "templates" / "loja"


def test_responsive_image_helper_points_to_local_proxy_with_dimensions():
    result = convert_resized_url(
        "https://cdn.m4tatica.com.br/produtos/fotos/1/item.jpg", 160
    )
    assert result == "/catalogo/image-proxy/produtos/fotos/1/item.jpg?w=160&q=82"


def test_catalog_thumbnail_helper_resizes_original_without_cdn_variant_suffix():
    expected = "/catalogo/image-proxy/produtos/fotos/1/item.jpg?w=280&q=82"
    assert convert_thumb_url("https://cdn.m4tatica.com.br/produtos/fotos/1/item.jpg", "t280") == expected
    assert convert_thumb_url("https://cdn.m4tatica.com.br/produtos/fotos/1/item_t280.jpg", "t280") == expected


def test_resize_image_preserves_ratio_and_outputs_webp():
    from io import BytesIO
    from PIL import Image

    source = Image.new("RGB", (1200, 600), "white")
    source_buffer = BytesIO()
    source.save(source_buffer, format="JPEG")

    result = _resize_image(source_buffer.getvalue(), 280, "webp")
    with Image.open(BytesIO(result)) as resized:
        assert resized.format == "WEBP"
        assert resized.size == (280, 140)


def test_public_image_proxy_serves_resized_webp_and_cache_headers(client, monkeypatch):
    from io import BytesIO
    from PIL import Image

    source = Image.new("RGB", (1200, 900), "white")
    source_buffer = BytesIO()
    source.save(source_buffer, format="JPEG")
    monkeypatch.setattr(
        image_proxy,
        "_download_image_from_cdn",
        lambda image_path: source_buffer.getvalue(),
    )

    response = client.get(
        "/catalogo/image-proxy/produtos/fotos/teste-pagespeed.jpg?w=160&q=82",
        headers={"Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8"},
    )
    assert response.status_code == 200
    assert response.mimetype == "image/webp"
    assert "Accept" in response.headers["Vary"].split(", ")
    assert "public" in response.headers["Cache-Control"]
    with Image.open(BytesIO(response.data)) as resized:
        assert resized.size == (160, 120)


def test_store_templates_do_not_emit_broken_image_proxy_urls():
    templates = "\n".join(path.read_text(encoding="utf-8") for path in LOJA_TEMPLATES.glob("*.html"))
    assert "wsrv.nl" not in templates
    assert "logo-social.png" not in templates
    assert 'srcset="{{ url_card_mobile }} 160w, {{ url_card }} 280w"' in templates
    card = (LOJA_TEMPLATES / "_card_produto.html").read_text(encoding="utf-8")
    assert 'loading="eager" fetchpriority="high"' in card
    assert 'loading="lazy"' in card


def test_category_preloads_and_prioritizes_only_the_first_product_row_images():
    category = (LOJA_TEMPLATES / "categoria.html").read_text(encoding="utf-8")
    base = (LOJA_TEMPLATES / "base.html").read_text(encoding="utf-8")
    assert "{% block critical_preloads %}" in base
    assert "{% block critical_preloads %}" in category
    assert "for produto in produtos[:3]" in category
    assert 'imagesrcset="{{ url_160 }} 160w, {{ url_280 }} 280w"' in category
    assert 'imagesizes="(max-width: 767px) 50vw, 280px" fetchpriority="high"' in category
    assert "imagem_prioritaria = loop.index0 < 3" in category


def test_store_does_not_preload_logo_as_a_high_priority_image_on_every_route():
    base = (LOJA_TEMPLATES / "base.html").read_text(encoding="utf-8")
    assert 'as="image" href="{{ url_for(\'static\', filename=\'img/logo.webp\') }}" fetchpriority="high"' not in base
    assert "banner_preload_original" in base


def test_store_login_uses_no_missing_auth_background_asset():
    login = (LOJA_TEMPLATES / "auth" / "login.html").read_text(encoding="utf-8")
    assert "bg-auth.jpg" not in login
    assert "radial-gradient" in login


def test_category_pagination_wraps_at_mobile_widths():
    category = (LOJA_TEMPLATES / "categoria.html").read_text(encoding="utf-8")
    assert 'class="pagination justify-content-center flex-wrap"' in category
    assert "@media (max-width: 575.98px)" in category
    assert ".pagination { flex-wrap: wrap; }" in category


def test_detail_layout_keeps_related_rows_in_container_and_adjusts_mobile_gutter():
    detail = (LOJA_TEMPLATES / "produto_detalhe.html").read_text(encoding="utf-8")
    assert ".detail-container > .row.g-5 { --bs-gutter-x: 1.5rem; }" in detail
    assert '<div class="container detail-related-container">' in detail


def test_detail_page_uses_responsive_image_delivery():
    detail = (LOJA_TEMPLATES / "produto_detalhe.html").read_text(encoding="utf-8")
    assert "imagem_otimizada(url_detalhe_original, 800)" in detail
    assert "imagem_otimizada(url_detalhe_original, 1200)" in detail
    assert 'sizes="(max-width: 991px) 100vw, 58vw"' in detail
    assert 'width="160" height="120" loading="lazy" decoding="async"' in detail
    assert 'width="480" height="360" loading="lazy" decoding="async"' in detail
    assert 'width="800" height="600" draggable="false" decoding="async"' in detail


def test_detail_page_installment_modal_has_explicit_aria_relationships():
    detail = (LOJA_TEMPLATES / "produto_detalhe.html").read_text(encoding="utf-8")
    assert 'data-bs-target="#modalParcelas"' in detail
    assert 'aria-controls="modalParcelas"' in detail
    assert 'id="modalParcelas"' in detail
    assert 'aria-labelledby="modalParcelasLabel"' in detail
    assert 'id="modalParcelasLabel"' in detail


def test_detail_page_gallery_has_phase_one_interactions():
    detail = (LOJA_TEMPLATES / "produto_detalhe.html").read_text(encoding="utf-8")
    for marker in (
        'id="produtoGaleriaPrincipal"',
        'id="produtoGaleriaContador"',
        'id="produtoLightbox"',
        'id="produtoLightboxImagem"',
        'id="produtoGaleriaAnterior"',
        'id="produtoGaleriaProxima"',
        'produto-galeria-main-action',
        'produtoLightboxFechar',
        'ArrowLeft',
        'ArrowRight',
        'deltaX',
    ):
        assert marker in detail


def test_detail_page_gallery_phase_two_has_video_and_advanced_zoom_controls():
    detail = (LOJA_TEMPLATES / "produto_detalhe.html").read_text(encoding="utf-8")
    for marker in (
        "produto-galeria-videos",
        "produtoGaleriaVideosTitulo",
        "produtoLightboxZoomMenos",
        "produtoLightboxZoomMais",
        "produtoLightboxZoomReset",
        "deltaY < 0",
        "is-dragging",
        "pointermove",
        "playsinline",
    ):
        assert marker in detail


def test_youtube_links_are_normalized_and_embedded_without_accepting_external_urls():
    watch = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    assert youtube_video_id(watch) == "dQw4w9WgXcQ"
    assert youtube_video_id("https://youtu.be/dQw4w9WgXcQ?t=10") == "dQw4w9WgXcQ"
    assert normalizar_video_publico("https://www.youtube.com/shorts/dQw4w9WgXcQ") == watch
    assert youtube_embed_url(watch).startswith("https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?")
    assert normalizar_video_publico("https://evil.example/video.mp4") is None
    assert normalizar_video_publico("https://evil.example/produtos/videos/video.mp4") is None


def test_store_youtube_player_is_lazy_and_uses_nocookie_embed():
    detail = (LOJA_TEMPLATES / "produto_detalhe.html").read_text(encoding="utf-8")
    for marker in (
        "youtube_embed_url(video.url)",
        "produto-youtube-lazy",
        "data-youtube-embed",
        "botao.replaceWith(iframe)",
        "iframe.loading = 'lazy'",
    ):
        assert marker in detail
    assert "youtube_embed_url" in detail
    assert "Reproduzir no YouTube</span>" not in detail
    assert 'class="fas fa-play"' in detail


def test_admin_video_controls_wrap_without_horizontal_overflow():
    form = (ROOT / "app/produtos/templates/produtos/form/abas/_geral.html").read_text(encoding="utf-8")
    for marker in (
        "galeria-video-cabecalho",
        "galeria-video-acoes",
        "flex-wrap: wrap",
        "min-width: 0",
        "Cole aqui o link do YouTube",
    ):
        assert marker in form
    assert "style=\"min-width:260px\"" not in form


def test_product_general_form_labels_are_associated_with_controls():
    form = (ROOT / "app/produtos/templates/produtos/form/abas/_geral.html").read_text(encoding="utf-8")
    for field_id in (
        "codigo",
        "sku",
        "codigo_interno",
        "nome",
        "tipo_id",
        "id_municao",
        "categoria_id",
        "marca_id",
        "calibre_id",
        "funcionamento_id",
        "descricao",
    ):
        assert f'for="{field_id}"' in form
    assert 'autocomplete="off"' in form
    assert 'inputmode="numeric"' in form


def test_product_ecommerce_form_labels_are_associated_with_controls():
    form = (ROOT / "app/produtos/templates/produtos/form/abas/_ecommerce.html").read_text(encoding="utf-8")
    for field_id in (
        "visivel_loja",
        "destaque_home",
        "eh_lancamento",
        "requer_documentacao",
        "meta_title",
        "seo_description_input",
        "peso",
        "comprimento",
        "largura",
        "altura",
        "nome_comercial",
        "slug_input_ecommerce",
        "descricao_comercial",
        "editor_loja_m4",
    ):
        assert f'for="{field_id}"' in form
        assert f'id="{field_id}"' in form


def test_product_prices_form_labels_are_associated_with_controls():
    form = (ROOT / "app/produtos/templates/produtos/form/abas/_precos.html").read_text(encoding="utf-8")
    for field_id in (
        "in_promo_preco",
        "in_promo_inicio",
        "in_promo_fim",
        "in_preco_fornecedor",
        "in_desconto",
        "in_frete",
        "in_margem",
        "in_lucro_alvo",
        "in_preco_final",
        "in_ipi",
        "in_difal",
        "in_imposto_venda",
        "out_custo_total",
        "out_preco_a_vista",
        "out_lucro_liquido",
    ):
        assert f'for="{field_id}"' in form
        assert f'id="{field_id}"' in form


def test_product_technical_form_labels_are_associated_with_controls():
    form = (ROOT / "app/produtos/templates/produtos/form/abas/_tecnicos.html").read_text(encoding="utf-8")
    for field_id in (
        "in_numero_serie",
        "in_tipo_produto",
        "in_calibre",
        "in_funcionamento",
        "in_capacidade",
        "in_origem",
        "in_comprimento_cano",
        "in_comprimento_total",
        "in_peso_balistico",
        "in_acabamento",
        "in_registro_sigma",
        "in_numero_cr",
        "in_validade_registro",
        "in_observacoes_tecnicas",
        "in_classificacao_legal",
        "in_classificacao_legal_data_revisao",
        "in_classificacao_legal_fonte",
        "in_classificacao_legal_referencia",
        "in_classificacao_legal_observacao",
    ):
        assert f'for="{field_id}"' in form
        assert f'id="{field_id}"' in form
    assert 'aria-label="Nome da especificação técnica"' in form
    assert 'aria-label="Valor da especificação técnica"' in form
    assert 'aria-label="Remover especificação técnica"' in form


def test_authentication_forms_have_labels_and_mobile_friendly_autocomplete():
    admin_login = (ROOT / "app/templates/login.html").read_text(encoding="utf-8")
    forgot_password = (ROOT / "app/templates/esqueci_senha.html").read_text(encoding="utf-8")
    store_login = (ROOT / "app/loja/templates/loja/auth/login.html").read_text(encoding="utf-8")

    for field_id, autocomplete in (
        ("username", "username"),
        ("password", "current-password"),
    ):
        assert f'for="{field_id}"' in admin_login
        assert f'id="{field_id}"' in admin_login
        assert f'autocomplete="{autocomplete}"' in admin_login
    assert 'enterkeyhint="go"' in admin_login

    assert 'for="usuario"' in forgot_password
    assert 'id="usuario"' in forgot_password
    assert 'autocomplete="username"' in forgot_password
    assert 'enterkeyhint="go"' in forgot_password

    for field_id, autocomplete in (
        ("login_email", "email"),
        ("login_password", "current-password"),
    ):
        assert f'for="{field_id}"' in store_login
        assert f'id="{field_id}"' in store_login
        assert f'autocomplete="{autocomplete}"' in store_login
    assert 'inputmode="email"' in store_login


def test_new_customer_form_preserves_labels_and_uses_semantic_input_attributes():
    form = (ROOT / "app/clientes/templates/clientes/novo.html").read_text(encoding="utf-8")
    for field_id in (
        "documento",
        "nome",
        "rg",
        "rg_emissor",
        "rg_data_emissao",
        "naturalidade",
        "razao_social",
        "sexo",
        "data_nascimento",
        "cep",
        "endereco",
        "numero",
        "complemento",
        "bairro",
        "cidade",
        "estado",
        "email",
        "telefone",
        "celular",
    ):
        assert f'for="{field_id}"' in form
        assert f'id="{field_id}"' in form
    assert 'autocomplete="name"' in form
    assert 'autocomplete="postal-code"' in form
    assert 'autocomplete="email"' in form
    assert 'inputmode="email"' in form
    assert 'type="tel"' in form
    assert 'inputmode="tel"' in form


def test_customer_documents_and_detail_forms_have_accessible_controls():
    documents_new = (ROOT / "app/clientes/templates/clientes/abas/documentos_novo.html").read_text(encoding="utf-8")
    documents_edit = (ROOT / "app/clientes/templates/clientes/abas/documentos_editar.html").read_text(encoding="utf-8")
    cnh = (ROOT / "app/clientes/templates/clientes/abas/cnh.html").read_text(encoding="utf-8")
    cr = (ROOT / "app/clientes/templates/clientes/abas/cr.html").read_text(encoding="utf-8")
    rg = (ROOT / "app/clientes/templates/clientes/abas/rg.html").read_text(encoding="utf-8")
    detail = (ROOT / "app/clientes/templates/clientes/detalhe.html").read_text(encoding="utf-8")

    for field_id in (
        "categoria",
        "emissor",
        "numero_documento",
        "data_emissao",
        "data_validade",
        "validade_indeterminada",
        "observacoes",
        "arquivoNovoDoc",
    ):
        assert f'for="{field_id}"' in documents_new
        assert f'id="{field_id}"' in documents_new
    for marker in (
        "editar_categoria_{{ doc.id }}",
        "editar_emissor_{{ doc.id }}",
        "editar_numero_documento_{{ doc.id }}",
        "editar_data_emissao_{{ doc.id }}",
        "editar_data_validade_{{ doc.id }}",
        "editar_validade_indeterminada_{{ doc.id }}",
        "editar_observacoes_{{ doc.id }}",
    ):
        assert f'for="{marker}"' in documents_edit
        assert f'id="{marker}"' in documents_edit
    assert 'for="arquivoEditar{{ doc.id }}"' in documents_edit

    for source, field_ids in (
        (cnh, ("uploadCnh", "cnhNome", "cnhCpf", "cnhRegistro", "cnhCategoria", "cnhValidade")),
        (cr, ("uploadCr", "crNumero", "crNome", "crCpf", "crValidade")),
        (rg, ("uploadRg", "rgNome", "rgCpf", "rgNumero", "rgOrgao")),
    ):
        for field_id in field_ids:
            assert f'for="{field_id}"' in source
            assert f'id="{field_id}"' in source
    assert 'for="email_login_cliente"' in detail
    assert 'autocomplete="email"' in detail
    assert 'for="senhaTemp"' in detail and 'for="senhaTempTroca"' in detail
    assert detail.count('autocomplete="new-password"') >= 2


def test_store_admin_orders_filter_has_associated_label():
    template = (ROOT / "app/loja_admin/templates/loja_admin/pedidos/lista.html").read_text(encoding="utf-8")
    assert 'for="filtro_status_pedido"' in template
    assert 'id="filtro_status_pedido"' in template


def test_checkout_form_has_associated_labels_and_payment_tab_states():
    checkout = (ROOT / "app/carrinho/templates/carrinho/checkout.html").read_text(encoding="utf-8")
    for field_id in (
        "checkout_nome",
        "checkout_email",
        "checkout_documento",
        "checkout_telefone",
        "cep_checkout",
        "rua",
        "checkout_numero",
        "bairro",
        "cidade",
        "uf",
    ):
        assert f'for="{field_id}"' in checkout
        assert f'id="{field_id}"' in checkout
    assert 'autocomplete="name"' in checkout
    assert 'autocomplete="email"' in checkout
    assert 'autocomplete="postal-code"' in checkout
    assert 'inputmode="email"' in checkout
    assert 'inputmode="tel"' in checkout
    assert 'aria-controls="pay-pix"' in checkout
    assert 'aria-controls="pay-card"' in checkout
    assert 'aria-labelledby="frete_opcoes_label"' in checkout


def test_product_detail_shipping_cep_has_accessible_name_and_announced_result():
    detail = (ROOT / "app/loja/templates/loja/produto_detalhe.html").read_text(encoding="utf-8")
    assert 'for="cep_detalhe"' in detail
    assert 'id="cep_detalhe"' in detail
    assert 'autocomplete="postal-code"' in detail
    assert 'id="resultado_frete_detalhe" class="mt-2" role="status" aria-live="polite"' in detail


def test_mobile_menu_button_has_visible_keyboard_focus():
    base = (ROOT / "app/loja/templates/loja/base.html").read_text(encoding="utf-8")
    assert 'aria-label="Abrir Menu"' in base
    assert 'mobile-menu-toggle:focus-visible' in base
    assert 'outline: 3px solid var(--m4-gold)' in base


def test_store_bootstrap_components_expose_focus_and_aria_relationships():
    base = (ROOT / "app/loja/templates/loja/base.html").read_text(encoding="utf-8")
    documents = (ROOT / "app/loja/templates/loja/cliente/documentos.html").read_text(encoding="utf-8")
    addresses = (ROOT / "app/loja/templates/loja/cliente/enderecos.html").read_text(encoding="utf-8")
    assert 'data-bs-target="#navMobileMenu"' in base
    assert 'aria-controls="navMobileMenu"' in base
    assert 'id="navMobileMenu"' in base
    assert 'aria-labelledby="modalUploadLabel"' in documents
    assert 'id="modalUploadLabel"' in documents
    assert 'aria-label="Fechar aviso"' in documents
    assert 'aria-label="Fechar"' in documents
    assert 'aria-controls="modalNovoEndereco"' in addresses
    assert 'aria-labelledby="modalNovoEnderecoLabel"' in addresses
    assert 'id="modalNovoEnderecoLabel"' in addresses
    assert 'aria-label="Fechar aviso"' in addresses
    assert 'aria-label="Fechar"' in addresses
    assert 'aria-controls="menuDocumento{{ doc.id }}"' in documents
    assert 'aria-labelledby="acoesDocumento{{ doc.id }}"' in documents
    assert 'aria-controls="menuArma{{ arma_loop.id }}"' in documents
    assert 'aria-labelledby="acoesArma{{ arma_loop.id }}"' in documents
    assert 'aria-controls="menuEndereco{{ end.id }}"' in addresses
    assert 'aria-labelledby="acoesEndereco{{ end.id }}"' in addresses
    for panel_id, tab_id in (("docPanel", "doc-tab"), ("armaPanel", "arma-tab")):
        assert f'aria-controls="{panel_id}"' in documents
        assert f'aria-labelledby="{tab_id}"' in documents
        assert 'tabindex="0"' in documents


def test_admin_components_have_explicit_states_and_accessible_buttons():
    base = (ROOT / "app/templates/base.html").read_text(encoding="utf-8")
    dashboard = (ROOT / "app/templates/dashboard.html").read_text(encoding="utf-8")
    admin_base = (ROOT / "app/loja_admin/templates/loja_admin/base_admin.html").read_text(encoding="utf-8")
    integrations = (ROOT / "app/loja_admin/templates/loja_admin/integracoes.html").read_text(encoding="utf-8")
    for submenu in ("submenuProdutos", "submenuCompras", "submenuEstoque"):
        assert f'aria-controls="{submenu}"' in base
        assert f'id="{submenu}"' in base
        assert 'aria-expanded=' in base
    assert 'aria-label="Alternar tema"' in dashboard
    assert 'id="toggleTheme"' in dashboard
    assert dashboard.count('aria-label="Alternar tema"') == 2
    assert 'aria-controls="dashboardUserMenuItems"' in dashboard
    assert 'aria-labelledby="dashboardUserMenu"' in dashboard
    assert 'aria-label="Fechar aviso"' in base
    assert 'aria-label="Fechar aviso"' in admin_base
    assert integrations.count('aria-label="Mostrar ou ocultar') == 4
    assert 'aria-label="Fechar aviso"' in integrations


def test_icon_action_buttons_have_accessible_names():
    dashboard = (ROOT / "app/templates/dashboard.html").read_text(encoding="utf-8")
    notifications = (ROOT / "app/templates/notificacoes_v2.html").read_text(encoding="utf-8")
    notifications_source = (ROOT / "app/static/js/notificacoes_v2.js").read_text(encoding="utf-8")
    installment = (ROOT / "app/templates/parcelamento.html").read_text(encoding="utf-8")
    assert 'id="btnAtualizarTimeline"' in dashboard
    assert 'aria-label="Atualizar atividades recentes"' in dashboard
    assert 'id="btnReload"' in notifications
    assert 'aria-label="Atualizar notificações"' in notifications
    assert 'aria-label", "Marcar notificação como lida"' in notifications_source
    assert 'aria-label="Copiar parcelamento para o WhatsApp"' in installment


def test_dashboard_api_loader_uses_fetch_with_cancellation_and_status_check():
    source = (ROOT / "app/static/js/dashboard.js").read_text(encoding="utf-8")
    assert "new AbortController()" in source
    assert "fetch(url, { signal: signal })" in source
    assert "if (!response.ok)" in source
    assert 'getJSON("/dashboard/api/resumo", signal)' in source
    assert 'getJSON("/dashboard/api/timeline", signal)' in source
    assert "new XMLHttpRequest()" not in source


def test_dashboard_v2_search_is_a_safe_static_module():
    template = (ROOT / "app/templates/dashboard_v2.html").read_text(encoding="utf-8")
    source = (ROOT / "app/static/js/dashboard_v2_search.js").read_text(encoding="utf-8")
    assert "dashboard_v2_search.js" in template
    assert "new AbortController()" in source
    assert "fetch(url, { signal: requestController.signal })" in source
    assert "if (!response.ok)" in source
    assert '"/dashboard/api/search?q="' in source
    assert "textContent" in source
    assert "innerHTML" not in source
    assert "XMLHttpRequest" not in template


def test_notifications_v2_is_a_safe_cancellable_static_module():
    template = (ROOT / "app/templates/notificacoes_v2.html").read_text(encoding="utf-8")
    source = (ROOT / "app/static/js/notificacoes_v2.js").read_text(encoding="utf-8")
    assert "notificacoes_v2.js" in template
    assert "new AbortController()" in source
    assert 'fetch("/notificacoes/api?" + params.toString(), { signal: signal })' in source
    assert 'method: "POST"' in source
    assert '"/notificacoes/api/" + encodeURIComponent(id) + "/lida"' in source
    assert "if (!response.ok)" in source
    assert "replaceChildren" in source
    assert "textContent" in source
    assert "innerHTML" not in source
    assert "XMLHttpRequest" not in template


def test_product_comparator_actions_have_accessible_names():
    comparator = (LOJA_TEMPLATES / "comparador.html").read_text(encoding="utf-8")
    assert 'id="btn-comparar"' in comparator
    assert 'type="button"' in comparator
    assert 'aria-label="Gerar análise comparativa"' in comparator
    assert 'aria-label="Remover ${p.nome} do comparador"' in comparator
    assert '<span aria-hidden="true">&times;</span>' in comparator


def test_notification_filters_have_associated_labels():
    notifications = (ROOT / "app/templates/notificacoes_v2.html").read_text(encoding="utf-8")
    for field_id in (
        "filtro-notificacao-tipo",
        "filtro-notificacao-nivel",
        "filtro-notificacao-status",
        "filtro-notificacao-busca",
    ):
        assert f'for="{field_id}"' in notifications
        assert f'id="{field_id}"' in notifications
    assert 'autocomplete="off"' in notifications


def test_detail_page_gallery_phase_three_has_tour360_and_accessories():
    detail = (LOJA_TEMPLATES / "produto_detalhe.html").read_text(encoding="utf-8")
    for marker in (
        "produto-tour360",
        "produtoTour360Stage",
        "produtoTour360Imagem",
        "produtoTour360Anterior",
        "produtoTour360Proximo",
        "data-tour360-frames",
        "Arraste para girar",
        "acessoriosTitulo",
        "Acessórios compatíveis",
    ):
        assert marker in detail
    assert hasattr(ProdutoTour360, "frames")
    assert produto_acessorios.name == "produto_acessorios"


def test_video_upload_accepts_only_supported_media_types():
    from types import SimpleNamespace

    assert _video_extension(SimpleNamespace(mimetype="video/mp4", filename="demo.mp4")) == ("video/mp4", ".mp4")
    assert _video_extension(SimpleNamespace(mimetype="video/webm", filename="demo.webm")) == ("video/webm", ".webm")
    assert _video_extension(SimpleNamespace(mimetype="application/octet-stream", filename="demo.mov")) == ("video/quicktime", ".mov")
    assert _video_extension(SimpleNamespace(mimetype="image/png", filename="demo.png")) == ("image/png", None)
    assert hasattr(ProdutoVideo, "url") and hasattr(ProdutoVideo, "produto_id")


def test_card_reserves_image_and_text_space_for_stable_layout():
    css = (ROOT / "app/static/css/loja-card.css").read_text(encoding="utf-8")
    card = (LOJA_TEMPLATES / "_card_produto.html").read_text(encoding="utf-8")
    assert ".m4-img-container" in css and "aspect-ratio: 1 / 1" in css
    assert ".m4-product-name" in css and "height: 42px" in css
    assert 'width="280"' in card and 'height="280"' in card


def test_home_seo_uses_expected_block_and_current_store_origin():
    home = (LOJA_TEMPLATES / "index.html").read_text(encoding="utf-8")
    assert "{% block seo_meta %}" in home
    assert "{% block meta_description %}" not in home
    assert "app.m4tatica.com.br/loja" not in home
    assert "loja_canonical_url(url_for('loja.index'))" in home
    assert "url_for('loja.index', _external=True)" not in home


def test_store_icon_subset_contains_all_icons_used_by_store_templates():
    import re

    sources = "\n".join(path.read_text(encoding="utf-8") for path in LOJA_TEMPLATES.glob("*.html"))
    sources += "\n" + (ROOT / "app/static/js/cart-handler.js").read_text(encoding="utf-8")
    used = set(re.findall(r"bi-[a-z0-9-]+", sources))
    subset = (ROOT / "app/static/vendor/bootstrap-icons/bootstrap-icons-loja.css").read_text(encoding="utf-8")
    missing = [name for name in sorted(used) if f".{name}::before" not in subset]
    assert not missing, f"Ícones ausentes na folha reduzida: {missing}"


def test_index_cache_key_varies_by_store_customer_session():
    app = Flask(__name__)
    app.secret_key = "test-secret"
    with app.test_request_context("/?q=pistola"):
        anonymous_key = _index_cache_key()
        session["loja_cliente_id"] = 42
        customer_key = _index_cache_key()
    assert anonymous_key != customer_key
    assert "cliente:anon" in anonymous_key
    assert "cliente:42" in customer_key
    assert "q=pistola" in customer_key


def test_normalize_store_photo_falls_back_to_local_placeholder():
    app = Flask(__name__)
    with app.test_request_context("/"):
        assert normalizar_foto_loja(None) == "/static/img/sem-foto.jpg"
        assert normalizar_foto_loja("") == "/static/img/sem-foto.jpg"


def test_security_configuration_is_present_in_app_factory():
    source = (ROOT / "app/__init__.py").read_text(encoding="utf-8")
    assert "content_security_policy=loja_csp" in source
    assert "strict_transport_security=True" in source
    assert "Cross-Origin-Opener-Policy" in source


def test_store_home_renders_optimized_html_and_security_headers(client):
    response = client.get("/loja/", base_url="https://loja.m4tatica.com.br")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'meta name="description"' in html
    assert 'bootstrap-icons-loja.css' in html
    assert "wsrv.nl" not in html
    assert "logo-social.png" not in html
    assert "Content-Security-Policy" in response.headers
    assert "Strict-Transport-Security" in response.headers
    assert response.headers["Cross-Origin-Opener-Policy"] == "same-origin-allow-popups"
    home_source = (LOJA_TEMPLATES / "index.html").read_text(encoding="utf-8")
    assert "imagem_otimizada(banner_link, 640)" in home_source
    assert "imagem_otimizada(banner_link, 1200)" in home_source
    assert "fetchpriority=\"high\"" in home_source


def test_catalog_detail_has_legacy_photo_gallery():
    detail = (ROOT / "app/catalogo/templates/catalogo/produto.html").read_text(encoding="utf-8")
    for marker in (
        "produto.fotos",
        "cat-gallery-thumbs",
        "cat-gallery-thumb",
        "galeriaAnterior",
        "galeriaProxima",
        "mostrarFotoCatalogo",
        "convert_thumb_url(foto.url, 't280')",
        "data-src=\"{{ foto_thumb }}\"",
        "convert_image_url(foto.url)",
        "data-fallback=\"{{ foto_full }}\"",
        "touchstart",
        "touchmove",
        "Math.abs(deltaX) >= 45",
    ):
        assert marker in detail
    assert "removeAttribute('srcset')" in detail
    assert "evento.keyCode === 37" in detail
    assert "miniatura.getAttribute('data-fallback')" in detail


def test_catalog_home_navigation_and_ipad_layout():
    base = (ROOT / "app/catalogo/templates/catalogo/base.html").read_text(encoding="utf-8")
    index = (ROOT / "app/catalogo/templates/catalogo/index.html").read_text(encoding="utf-8")
    assert "url_for('catalogo.index')" in base
    assert "url_for('loja.index')" in base
    assert "cat-btn-loja" in base
    assert "cat-chips {" in base
    assert "-webkit-flex-wrap: wrap" in base
    assert "@media (min-width: 720px)" in index
    assert "text-align: left" in index
    assert "height: 230px" in base


def test_catalog_header_wraps_controls_on_mobile():
    base = (ROOT / "app/catalogo/templates/catalogo/base.html").read_text(encoding="utf-8")
    assert "@media (max-width: 599px)" in base
    assert "flex-wrap: wrap;" in base
    assert "cat-btn-loja" in base


def test_catalog_uses_light_assets_and_legacy_lazy_loading():
    base = (ROOT / "app/catalogo/templates/catalogo/base.html").read_text(encoding="utf-8")
    index = (ROOT / "app/catalogo/templates/catalogo/index.html").read_text(encoding="utf-8")
    routes = (ROOT / "app/catalogo/routes.py").read_text(encoding="utf-8")
    assert "bootstrap-icons-loja.css" in base
    icon_preload = next(
        line for line in base.splitlines()
        if "bootstrap-icons-loja.css" in line and 'rel="preload"' in line
    )
    assert 'as="style"' in icon_preload
    assert 'fetchpriority="low"' in icon_preload
    assert "this.rel='stylesheet'" in icon_preload
    icon_noscript = base.split("<noscript>", 1)[1].split("</noscript>", 1)[0]
    assert 'rel="stylesheet"' in icon_noscript
    assert "bootstrap-icons-loja.css" in icon_noscript
    assert "bootstrap-icons.css'" not in base
    assert "catalogo-lazy-img" in index
    assert "carregarImagensProximas" in index
    assert "data-src" in index
    assert "convert_thumb_url(p.foto_url, 't280')" in index
    assert "convert_image_url(p.foto_url)" in index
    assert "if request.endpoint == 'catalogo.index'" in routes
    assert "Configuracao.query" not in routes


def test_catalog_offline_cache_supports_service_worker_and_legacy_ipad():
    base = (ROOT / "app/catalogo/templates/catalogo/base.html").read_text(encoding="utf-8")
    worker = (ROOT / "app/catalogo/service_worker.js").read_text(encoding="utf-8")
    manifest = (ROOT / "app/catalogo/appcache_manifest.txt").read_text(encoding="utf-8")
    routes = (ROOT / "app/catalogo/routes.py").read_text(encoding="utf-8")
    assert "catalogo.offline_manifest" in base
    assert "navigator.serviceWorker.register" in base
    assert "scope: '/catalogo/'" in base
    assert "m4-catalogo-v1" in worker
    assert "self.addEventListener('install'" in worker
    assert "self.addEventListener('fetch'" in worker
    assert "/catalogo/" in worker
    assert "CACHE MANIFEST" in manifest
    assert "NETWORK:" in manifest
    assert "FALLBACK:" in manifest
    assert "def service_worker" in routes
    assert "def offline_manifest" in routes


def test_catalog_offline_endpoints_return_expected_headers(client):
    worker = client.get("/catalogo/service-worker.js")
    assert worker.status_code == 200
    assert worker.mimetype == "application/javascript"
    assert "no-cache" in worker.headers["Cache-Control"]
    assert worker.headers["Service-Worker-Allowed"] == "/catalogo/"

    manifest = client.get("/catalogo/offline.manifest")
    assert manifest.status_code == 200
    assert manifest.mimetype == "text/cache-manifest"
    assert manifest.data.startswith(b"CACHE MANIFEST")


def test_store_web_manifest_uses_m4_brand_and_public_scope():
    manifest = json.loads(
        (ROOT / "app/static/img/site.webmanifest").read_text(encoding="utf-8")
    )
    base = (ROOT / "app/loja/templates/loja/base.html").read_text(encoding="utf-8")

    assert manifest["name"] == "M4 Tática — Loja Oficial"
    assert manifest["short_name"] == "M4 Tática"
    assert manifest["theme_color"] == "#111111"
    assert manifest["background_color"] == "#f8f9fa"
    assert manifest["start_url"] == "/loja/"
    assert manifest["scope"] == "/loja/"
    assert all(not icon["src"].startswith("/") for icon in manifest["icons"])
    assert "img/site.webmanifest" in base


def test_public_navigation_uses_progressive_view_transitions_only_on_read_pages():
    base = (ROOT / "app/loja/templates/loja/base.html").read_text(encoding="utf-8")
    navigation = (ROOT / "app/static/css/p6-navigation.css").read_text(encoding="utf-8")
    for endpoint in (
        "loja.index",
        "loja.categoria",
        "loja.detalhe_produto",
        "loja.links_uteis",
        "loja.perguntas_frequentes",
        "loja.fale_conosco",
        "loja.exibir_pagina",
    ):
        assert f"'{endpoint}'" in base
    assert "m4-view-transition-public" in base
    assert "p6-navigation.css" in base
    assert "@supports (view-transition-name: root)" in navigation
    assert "@view-transition" in navigation
    assert "navigation: auto" in navigation
    assert "prefers-reduced-motion: reduce" in navigation
    assert 'type="speculationrules"' in base
    assert '"eagerness": "moderate"' in base
    speculation = base.split('type="speculationrules"', 1)[1].split("</script>", 1)[0]
    assert "loja.login" not in speculation
    assert "carrinho.checkout" not in speculation
    assert "loja.minha_conta" not in speculation
    assert 'rel="prefetch"' not in base
    rum = (ROOT / "app/static/js/p6-rum.js").read_text(encoding="utf-8")
    assert "filename='js/p6-rum.js'" in base
    assert "PerformanceObserver" in rum
    assert "durationThreshold: 40" in rum
    assert "m4_inp_slow" in rum
    assert "metric_value" in rum
    assert "route" in rum
    assert "pagehide" in rum
    assert "sendBeacon" not in rum


def test_public_assets_use_cache_and_compression_policy(app, client):
    assert app.config["COMPRESS_ALGORITHM"] == ["br", "gzip"]
    assert app.config["COMPRESS_MIN_SIZE"] == 500
    response = client.get(
        "/static/js/p6-rum.js",
        headers={"Accept-Encoding": "br, gzip"},
    )
    assert response.status_code == 200
    cache_control = response.headers["Cache-Control"]
    assert "public" in cache_control
    assert "31536000" in cache_control
    assert response.headers.get("Content-Encoding") in {"br", "gzip"}
    base = (ROOT / "app/loja/templates/loja/base.html").read_text(encoding="utf-8")
    assert 'rel="preload" as="image"' in base
    assert "filename='img/logo.webp'" in base
    assert 'fetchpriority="high"' in base


def test_admin_configuration_pix_select_and_fields_have_accessible_associations():
    configuration = (ROOT / "app/admin/templates/admin/configuracoes.html").read_text(encoding="utf-8")
    for field_id, description_id in (
        ("admin-config-incluir-pix", "descricao-admin-incluir-pix"),
        ("admin-config-debito-percent", "descricao-admin-debito-percent"),
        ("admin-config-mensagem-whats", "descricao-admin-mensagem-whats"),
    ):
        assert f'id="{field_id}"' in configuration
        assert f'for="{field_id}"' in configuration
        assert f'aria-describedby="{description_id}"' in configuration
    assert configuration.count('type="submit"') >= 3
    assert 'name="chave" value="incluir_pix"' in configuration
    assert 'name="valor"' in configuration


def test_integration_candidate_fields_have_associated_labels_and_contract_names():
    integrations = (ROOT / "app/loja_admin/templates/loja_admin/integracoes.html").read_text(encoding="utf-8")
    fields = (
        "integ_melhorenvio_sandbox",
        "integ_pagarme_sandbox",
        "integ_pix_chave",
        "integ_pix_beneficiario",
        "integ_pix_cidade",
        "integ_smtp_host",
        "integ_smtp_port",
        "integ_smtp_user",
        "integ_smtp_from",
        "integ_whatsapp_numero",
    )
    for field_id in fields:
        assert f'id="{field_id}"' in integrations
        assert f'for="{field_id}"' in integrations
        assert f'name="{field_id}"' in integrations
    assert integrations.count('type="button"') >= 5


def test_cart_and_order_success_controls_have_accessible_states_and_labels():
    cart = (ROOT / "app/carrinho/templates/carrinho/index.html").read_text(encoding="utf-8")
    success = (ROOT / "app/carrinho/templates/carrinho/sucesso.html").read_text(encoding="utf-8")
    assert 'autocomplete="postal-code"' in cart
    assert 'id="frete_loading"' in cart and 'role="status"' in cart
    assert 'id="frete_erro"' in cart and 'role="alert"' in cart
    assert 'aria-hidden="true"' in cart
    assert 'for="pix_copy"' in success
    assert 'aria-label="Copiar código PIX"' in success
    assert 'onclick="window.print()"' in success


def test_public_registration_terms_and_residual_admin_fields_are_associated():
    signup = (ROOT / "app/loja/templates/loja/auth/cadastro.html").read_text(encoding="utf-8")
    quick = (ROOT / "app/templates/parcelamento_rapido.html").read_text(encoding="utf-8")
    rates = (ROOT / "app/templates/taxa_form.html").read_text(encoding="utf-8")
    assert 'for="terms"' in signup and 'id="terms"' in signup
    assert 'aria-describedby="terms-ajuda"' in signup and 'id="terms-ajuda"' in signup
    assert 'for="preco_base"' in quick and 'id="preco_base"' in quick
    for field_id in ("numero_parcelas", "juros"):
        assert f'for="{field_id}"' in rates
        assert f'id="{field_id}"' in rates


def test_phase4_parcelamento_does_not_duplicate_base_cdn_dependencies():
    base = (ROOT / "app/templates/base.html").read_text(encoding="utf-8")
    parcelamento = (ROOT / "app/templates/parcelamento_index.html").read_text(encoding="utf-8")
    assert "jquery-3.6.0.min.js" in base
    assert "select2@4.1.0-rc.0" in base
    assert "cdnjs.cloudflare.com/ajax/libs/jquery/3.6.4" not in parcelamento
    assert "cdnjs.cloudflare.com/ajax/libs/select2/4.1.0-rc.0" not in parcelamento


def test_phase4_admin_bases_use_local_bootstrap_and_fontawesome_assets():
    base = (ROOT / "app/templates/base.html").read_text(encoding="utf-8")
    auth = (ROOT / "app/templates/base_auth.html").read_text(encoding="utf-8")
    for source in (base, auth):
        assert "vendor/bootstrap/bootstrap.min.css" in source
        assert "vendor/fontawesome/css/all.min.css" in source
        assert "cdn.jsdelivr.net/npm/bootstrap@" not in source
        assert "cdnjs.cloudflare.com/ajax/libs/font-awesome/" not in source
    assert "vendor/bootstrap/bootstrap.bundle.min.js" in base
    assert "cdn.jsdelivr.net/npm/bootstrap@" not in base


def test_phase4_sales_print_template_uses_local_assets():
    print_template = (ROOT / "app/vendas/templates/vendas/print_documento.html").read_text(encoding="utf-8")
    assert "vendor/bootstrap/bootstrap.min.css" in print_template
    assert "vendor/fontawesome/css/all.min.css" in print_template
    assert "cdn.jsdelivr.net/npm/bootstrap@" not in print_template
    assert "cdnjs.cloudflare.com/ajax/libs/font-awesome/" not in print_template


def test_phase4_external_javascript_versions_are_pinned_with_sri():
    expectations = {
        ROOT / "app/templates/dashboard.html": ("chart.js@4.4.7/dist/chart.umd.min.js", "sha384-vsrfeLOOY6KuIYKDlmVH5UiBmgIdB1oEf7p01YgWHuqmOHfZr374+odEv96n9tNC"),
        ROOT / "app/templates/dashboard_v2.html": ("chart.js@4.4.7/dist/chart.umd.min.js", "sha384-vsrfeLOOY6KuIYKDlmVH5UiBmgIdB1oEf7p01YgWHuqmOHfZr374+odEv96n9tNC"),
        ROOT / "app/loja/templates/loja/comparador.html": ("marked@12.0.2/marked.min.js", "sha384-/TQbtLCAerC3jgaim+N78RZSDYV7ryeoBCVqTuzRrFec2akfBkHS7ACQ3PQhvMVi"),
        ROOT / "app/templates/pedidos/novo.html": ("imask@7.6.1/dist/imask.min.js", "sha384-UO8YwPv//GjwHj93ZlwXcDNjv3BSxdBFUB2jtiOuL3d/a0kS9E8sYvHjTBkQI8u8"),
        ROOT / "app/carrinho/templates/carrinho/checkout.html": ("imask@7.6.1/dist/imask.min.js", "sha384-UO8YwPv//GjwHj93ZlwXcDNjv3BSxdBFUB2jtiOuL3d/a0kS9E8sYvHjTBkQI8u8"),
    }
    for path, (versioned_url, integrity) in expectations.items():
        source = path.read_text(encoding="utf-8")
        assert versioned_url in source
        assert f'integrity="{integrity}"' in source
        assert 'crossorigin="anonymous"' in source
        assert 'referrerpolicy="strict-origin-when-cross-origin"' in source


def test_phase4_remaining_external_assets_are_pinned_or_localized():
    base = (ROOT / "app/templates/base.html").read_text(encoding="utf-8")
    loja_admin_base = (ROOT / "app/loja_admin/templates/loja_admin/base_admin.html").read_text(encoding="utf-8")
    loja_base = (ROOT / "app/loja/templates/loja/base.html").read_text(encoding="utf-8")
    jquery_sri = 'integrity="sha384-vtXRMe3mGCbOeY7l30aIg8H9p3GdeSe4IFlP6G8JMa7o7lXvnz3GFKzPxzJdPfGK"'
    assert base.count(jquery_sri) == 1
    assert jquery_sri in loja_admin_base
    assert 'integrity="sha384-OXVF05DQEe311p6ohU11NwlnX08FzMCsyoXzGOaL+83dKAb3qS17yZJxESl8YrJQ"' in base
    assert 'integrity="sha384-IrMr0LFnIMa9H6HhC5VVqVuWNEIwspnRLKQc0SUyPj4Cy4s02DiWDZEoJOo5WNK6"' in base
    assert 'integrity="sha384-d3UHjPdzJkZuk5H3qKYMLRyWLAQBJbby2yr2Q58hXXtAGF8RSNO9jpLDlKKPv5v3"' in base
    assert 'integrity="sha384-6LwNpGeYDjlORU0Q5rfxEC8SQO6/FTh/VecUcvFvNx1gLMdX5dm8y1Y739D3lFSW"' in base
    assert "img.icons8.com" not in loja_base
    for filename in ("visa.png", "mastercard.png", "pix.png"):
        assert f"img/payment/{filename}" in loja_base


def test_phase4_csp_script_and_style_origins_are_explicit():
    init_source = (ROOT / "app/__init__.py").read_text(encoding="utf-8")
    assert "'https://code.jquery.com'" in init_source
    assert "'https://cdn.jsdelivr.net'" in init_source
    assert "'https://cdnjs.cloudflare.com'" in init_source
    assert "'https://www.googletagmanager.com'" in init_source
    assert "'script-src': [\"'self'\", \"'unsafe-inline'\", 'https:']" not in init_source
    assert "'style-src': [\"'self'\", \"'unsafe-inline'\", 'https:']" not in init_source


def test_p7_archived_code_and_templates_are_not_kept_in_app_tree():
    legacy_paths = (
        "app/loja/routes_auth_old.py",
        "app/main/routes.py.bak",
        "app/main/routes_old.py.bk",
        "app/produtos/routes_old.rar",
        "app/templates/clientes/detalhe_old.html",
        "app/templates/clientes/form_old.html",
        "app/templates/clientes/lista_old.html",
        "app/templates/clientes/listar_old.html",
    )
    assert all(not (ROOT / path).exists() for path in legacy_paths)


def test_phase4_csp_exposes_enforcement_and_report_only_policies(client):
    response = client.get('/login')
    assert response.status_code == 200
    enforcement = response.headers['Content-Security-Policy']
    report_only = response.headers['Content-Security-Policy-Report-Only']
    assert "script-src 'self' 'unsafe-inline'" in enforcement
    assert "script-src 'self' 'unsafe-inline'" in report_only
    assert 'report-uri /csp-report' in report_only
    assert 'report-uri /csp-report' not in enforcement


def test_phase4_csp_report_endpoint_emits_structured_json(client, caplog):
    caplog.set_level("WARNING", logger="app")
    response = client.post(
        '/csp-report',
        json={
            'csp-report': {
                'document-uri': 'https://example.test/page?session=secret#fragment',
                'violated-directive': 'script-src-elem',
                'blocked-uri': 'https://blocked.example.test/script.js?token=secret',
                'line-number': 12,
            },
        },
        headers={'User-Agent': 'CSP-Test-Agent/1.0'},
    )
    assert response.status_code == 204
    assert response.data == b''
    events = [record.message for record in caplog.records if '"event":"csp_violation"' in record.message]
    assert events
    event = json.loads(events[-1])
    assert event['event'] == 'csp_violation'
    assert event['mode'] == 'report-only'
    assert event['document_uri'] == 'https://example.test/page'
    assert event['blocked_uri'] == 'https://blocked.example.test/script.js'
    assert event['line_number'] == 12
    assert event['user_agent'] == 'CSP-Test-Agent/1.0'


def test_phase4_csp_report_utility_summarizes_gtm_events(tmp_path):
    from scripts.relatorio_csp import build_report, read_events

    log = tmp_path / "precificador.log"
    log.write_text(
        "2026-12-16 [WARNING] app: "
        + json.dumps({
            "event": "csp_violation",
            "violated_directive": "script-src-elem",
            "blocked_uri": "https://www.googletagmanager.com/gtm.js",
            "document_uri": "https://loja.example/",
        })
        + "\n"
        + json.dumps({
            "event": "csp_violation",
            "violated_directive": "img-src",
            "blocked_uri": "https://cdn.example/image.png",
            "document_uri": "https://loja.example/produto",
        }),
        encoding="utf-8",
    )
    events, invalid = read_events([log])
    report = build_report(events, invalid)
    assert report["total_events"] == 2
    assert report["gtm_events"] == 1
    assert report["by_directive"]["script-src-elem"] == 1
    assert report["by_blocked_host"]["www.googletagmanager.com"] == 1
