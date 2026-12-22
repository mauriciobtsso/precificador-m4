from flask import Flask, jsonify, request, send_from_directory, redirect, url_for
from jinja2.runtime import Undefined
from sqlalchemy import inspect
from config import Config
from dotenv import load_dotenv
from datetime import datetime, timezone
import json
import os
import logging
from logging.handlers import RotatingFileHandler
from flask.logging import default_handler
from flask_ckeditor import CKEditor
from flask_compress import Compress

# Instancia extensões centralizadas
ckeditor = CKEditor()
compress = Compress()

# Importa extensões centralizadas
from app.extensions import db, login_manager, migrate, csrf, limiter
from app.telemetry import install_sql_telemetry, log_request_telemetry, start_request_telemetry
from app.loja.routes import cache
from app.produtos.configs import models as configs_models
from app.utils.datetime import now_local

load_dotenv()

# =========================================================
# LOGGING (Configuração de Campo)
# =========================================================
def configure_logging(app):
    """Configura logs em arquivo (rotativo) e no console."""
    if getattr(app, "_logging_configured", False):
        return

    log_level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, log_level_name, logging.INFO)

    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    log_dir = os.getenv("LOG_DIR", "logs")
    os.makedirs(log_dir, exist_ok=True)

    file_handler = RotatingFileHandler(
        os.path.join(log_dir, "precificador.log"),
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)

    if default_handler in app.logger.handlers:
        app.logger.removeHandler(default_handler)
    app.logger.setLevel(level)
    app.logger.addHandler(file_handler)
    app.logger.addHandler(console_handler)
    app.logger.propagate = True

    app._logging_configured = True
    app.logger.info("Logging configurado (nível=%s)", log_level_name)


# =========================================================
# APP FACTORY (Arsenal Central)
# =========================================================
def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Estes hooks são registrados primeiro: a medição começa antes das extensões
    # e seu after_request executa por último, depois de compressão e headers.
    install_sql_telemetry()

    @app.before_request
    def mark_request_start():
        start_request_telemetry()

    @app.after_request
    def emit_request_telemetry(response):
        return log_request_telemetry(response, app.logger)

    # 🚀 ATIVAÇÃO DA COMPRESSÃO (Crítico para PageSpeed)
    # Brotli é preferido por navegadores compatíveis; gzip permanece como
    # fallback. O limiar evita custo de compressão em respostas pequenas.
    app.config.update(
        COMPRESS_ALGORITHM=["br", "gzip"],
        COMPRESS_MIN_SIZE=500,
        COMPRESS_LEVEL=6,
    )
    compress.init_app(app)

    # 🔧 Pasta de uploads
    upload_folder = app.config.get("UPLOAD_FOLDER") or "uploads"
    os.makedirs(upload_folder, exist_ok=True)

    # 🚨 Proteção: evita testes em banco de produção
    if app.config.get("TESTING") and "neon.tech" in app.config.get("SQLALCHEMY_DATABASE_URI", ""):
        raise RuntimeError("⚠️ Testes NÃO podem rodar em banco de produção (Neon)!")

    # Logging
    configure_logging(app)

    # Inicializa Extensões
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "main.login"
    migrate.init_app(app, db)
    ckeditor.init_app(app)

    # =========================================================
    # CSRF — Proteção Global (isenção apenas para APIs JSON e webhooks)
    # =========================================================
    csrf.init_app(app)
    # Rotas isentas de CSRF (APIs consumidas por JS ou sistemas externos)
    csrf.exempt("app.loja.routes.buscar_produtos")
    csrf.exempt("app.loja.routes.api_buscar_fuzzy")
    csrf.exempt("app.produtos.routes.fotos.api_upload_foto")
    csrf.exempt("app.loja.routes.comparar_produtos")
    csrf.exempt("app.carrinho.routes.adicionar")
    csrf.exempt("app.carrinho.routes.atualizar_quantidade")
    csrf.exempt("app.carrinho.routes.api_calcular_frete")
    csrf.exempt("app.carrinho.routes.salvar_frete_sessao")
    csrf.exempt("app.carrinho.routes.limpar_frete_sessao")
    csrf.exempt("app.carrinho.routes.webhook_pagarme")
    csrf.exempt("app.notificacoes.routes.marcar_como_lida")
    csrf.exempt("app.produtos.routes.configs.adicionar_config_geral")

    # =========================================================
    # RATE LIMITER — Proteção contra força bruta
    # =========================================================
    limiter.init_app(app)

    # =========================================================
    # HEADERS DE SEGURANÇA HTTP (Flask-Talisman)
    # =========================================================
    from flask_talisman import Talisman
    # Política compatível com os scripts inline legados e os CDNs realmente
    # utilizados pela aplicação. O HTTPS continua sendo terminado no proxy.
    loja_csp = {
        'default-src': ["'self'"],
        'base-uri': ["'self'"],
        'form-action': ["'self'", 'https:'],
        'frame-ancestors': ["'self'"],
        'frame-src': ["'self'", 'https:'],
        'img-src': ["'self'", 'data:', 'blob:', 'https:'],
        'media-src': ["'self'", 'blob:', 'https:'],
        'font-src': ["'self'", 'data:', 'https:'],
        'style-src': ["'self'", "'unsafe-inline'", 'https://cdn.jsdelivr.net'],
        'script-src': ["'self'", "'unsafe-inline'", 'https://code.jquery.com', 'https://cdn.jsdelivr.net', 'https://cdnjs.cloudflare.com', 'https://www.googletagmanager.com'],
        'connect-src': ["'self'", 'https:'],
        'object-src': ["'none'"],
        'upgrade-insecure-requests': [],
    }

    def _serialize_csp(policy):
        """Serializa uma política CSP para o cabeçalho Report-Only."""
        directives = []
        for directive, sources in policy.items():
            directives.append(directive if not sources else f"{directive} {' '.join(sources)}")
        return '; '.join(directives)

    loja_csp_report_only = dict(loja_csp)
    loja_csp_report_only['report-uri'] = ['/csp-report']

    # Este hook é registrado antes do Talisman para executar depois dele e
    # restringir somente documentos privados servidos pela própria aplicação.
    @app.after_request
    def sandbox_document_response(response):
        if request.endpoint in {"clientes.abrir_documento", "clientes.abrir_craf"}:
            response.headers["Content-Security-Policy"] = (
                "sandbox; default-src 'none'; base-uri 'none'; "
                "form-action 'none'; frame-ancestors 'none'"
            )
        return response

    Talisman(
        app,
        content_security_policy=loja_csp,
        force_https=False,               # Gerenciado pelo Cloudflare/proxy
        strict_transport_security=True,
        strict_transport_security_max_age=31536000,
        strict_transport_security_include_subdomains=True,
        frame_options='SAMEORIGIN',      # Anti-clickjacking
        referrer_policy='strict-origin-when-cross-origin',
        x_content_type_options=True,     # Anti-MIME sniffing
        x_xss_protection=True,
    )

    @app.after_request
    def add_csp_report_only_header(response):
        """Mantém a política enforcement e coleta violações em paralelo."""
        response.headers['Content-Security-Policy-Report-Only'] = _serialize_csp(
            loja_csp_report_only
        )
        return response

    @app.route('/csp-report', methods=['POST'])
    def csp_report():
        """Recebe relatórios CSP e emite um evento JSON estruturado."""
        payload = request.get_json(silent=True) or {}
        report = payload.get('csp-report', payload)
        if not isinstance(report, dict):
            return '', 400

        def _bounded(value, limit=512):
            if isinstance(value, str):
                # Query strings podem carregar identificadores ou dados de usuário.
                value = value.split('?', 1)[0].split('#', 1)[0]
                return value[:limit]
            return value

        event = {
            'event': 'csp_violation',
            'mode': 'report-only',
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'document_uri': _bounded(report.get('document-uri')),
            'violated_directive': _bounded(report.get('violated-directive')),
            'blocked_uri': _bounded(report.get('blocked-uri')),
            'source_file': _bounded(report.get('source-file')),
            'line_number': report.get('line-number'),
            'column_number': report.get('column-number'),
            'user_agent': _bounded(request.headers.get('User-Agent'), limit=256),
        }
        event = {key: value for key, value in event.items() if value is not None}
        app.logger.warning(json.dumps(event, ensure_ascii=False, separators=(',', ':')))
        return '', 204

    csrf.exempt(csp_report)

    # with app.app_context():
    from app.utils.thumb_hooks import registrar_hooks
    registrar_hooks()

    @app.route('/robots.txt')
    def robots_at_root():
        # Servir diretamente o robots.txt da raiz para evitar conflitos de blueprint
        return send_from_directory(os.path.join(app.root_path, 'static'), 'robots.txt')

    @app.route('/sitemap.xml')
    def sitemap_at_root():
        # Chama diretamente a função do blueprint para evitar o redirecionamento 302 que pode falhar em proxies
        from app.loja.routes import sitemap
        return sitemap()

    @app.route('/llms.txt')
    def llms_txt_at_root():
        return send_from_directory(os.path.join(app.root_path, 'static'), 'llms.txt')

    # 🚀 CONFIGURAÇÃO DE CACHE DE ATIVOS (SEO & PERFORMANCE)
    @app.after_request
    def add_header(response):
        # Cache de 1 ano para ativos estáticos (Imagens, Fontes, CSS, JS)
        # Resolve o problema de "Ciclos de cache ineficientes" do PageSpeed
        if request.path.startswith('/static/'):
            response.cache_control.max_age = 31536000  # 1 ano em segundos
            response.cache_control.public = True
        # Isola a janela/opener sem impedir fluxos legítimos que usam pop-ups
        # (pagamentos e autenticação externa).
        response.headers.setdefault('Cross-Origin-Opener-Policy', 'same-origin-allow-popups')
        response.headers.setdefault('Permissions-Policy', 'browsing-topics=()')
        if request.endpoint == 'carrinho.sucesso':
            response.headers.setdefault('X-Robots-Tag', 'noindex, follow')
        return response

    # =========================================================
    # INICIALIZAÇÃO DO CACHE (Ajuste para Render)
    # =========================================================
    try:
        app.config['CACHE_TYPE'] = 'SimpleCache'
        app.config['CACHE_DEFAULT_TIMEOUT'] = 300
        cache.init_app(app)
        app.logger.info("[CACHE] Sistema de cache inicializado.")
    except Exception as e:
        app.logger.warning(f"[CACHE] Erro ao inicializar cache: {e}")

    # =========================================================
    # REGISTRO DE BLUEPRINTS (Roteamento Dinâmico M4)
    # =========================================================
    ambiente = os.getenv("M4_AMBIENTE", "ADMIN")

    from app.main import main
    from app.admin import admin_bp
    from app.clientes.routes import clientes_bp
    from app.vendas import vendas_bp
    from app.vendas.routes.sales_core import sales_core
    from app.produtos import produtos_bp
    from app.produtos.configs.routes import configs_bp
    from app.produtos.categorias.routes import categorias_bp
    from app.taxas.routes import taxas_bp
    from app.pedidos import pedidos_bp
    from app.estoque import estoque_bp
    from app.uploads import uploads_bp
    from app.alertas import alertas_bp
    from app.notificacoes import notificacoes_bp
    from app.compras import compras_nf_bp
    from app.importacoes import importacoes_bp
    from app.certidoes import certidoes_bp
    from app.loja import loja_bp
    from app.loja_admin import loja_admin_bp
    from app.carrinho import carrinho_bp
    from app.catalogo import catalogo_bp
    from app.catalog_api import catalog_api_bp
    
    # -----------------------------------------------------
    # A VIRADA DE CHAVE (Isolamento de Infraestrutura)
    # -----------------------------------------------------
    if ambiente == "LOJA_PUBLICA":
        # Novo Render (Subdomínio): A loja assume a vitrine (/)
        app.register_blueprint(loja_bp, url_prefix="/")
        app.register_blueprint(main, url_prefix="/sistema-interno") 
    else:
        # Render Atual/Local: Painel Admin na vitrine (/), loja em /loja
        app.register_blueprint(main)
        app.register_blueprint(loja_bp, url_prefix="/loja")

    # Demais módulos compartilhados carregam normalmente
    app.register_blueprint(uploads_bp, url_prefix="/uploads")
    app.register_blueprint(clientes_bp, url_prefix="/clientes")
    app.register_blueprint(produtos_bp)
    app.register_blueprint(estoque_bp)
    app.register_blueprint(configs_bp)
    app.register_blueprint(carrinho_bp, url_prefix='/carrinho')
    app.register_blueprint(loja_admin_bp, url_prefix="/admin-loja")
    app.register_blueprint(vendas_bp, url_prefix="/vendas")
    app.register_blueprint(sales_core, url_prefix="/vendas")
    app.register_blueprint(categorias_bp)
    app.register_blueprint(taxas_bp)
    app.register_blueprint(pedidos_bp, url_prefix="/pedidos")
    app.register_blueprint(alertas_bp)
    app.register_blueprint(notificacoes_bp)
    app.register_blueprint(compras_nf_bp)
    app.register_blueprint(importacoes_bp)
    app.register_blueprint(certidoes_bp, url_prefix="/certidoes")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(catalogo_bp, url_prefix="/catalogo")
    app.register_blueprint(catalog_api_bp)

    @app.errorhandler(404)
    def page_not_found(_error):
        if request.accept_mimetypes.best_match(["text/html", "application/json"]) == "application/json":
            response = jsonify(error="not_found", message="A rota solicitada não existe.")
            response.headers["X-Robots-Tag"] = "noindex, follow"
            return response, 404
        response = send_from_directory(os.path.join(app.root_path, "static"), "404.html")
        response.status_code = 404
        response.headers["X-Robots-Tag"] = "noindex, follow"
        return response

    # =========================================================
    # AGENDADOR DE TAREFAS
    # =========================================================
    from app.alertas.tasks import iniciar_scheduler
    scheduler_desativado = os.getenv("DISABLE_BACKGROUND_SCHEDULER", "").strip().lower()
    if scheduler_desativado not in {"1", "true", "yes", "on"}:
        iniciar_scheduler(app)
    else:
        app.logger.info("Scheduler desativado por DISABLE_BACKGROUND_SCHEDULER.")

    # =========================================================
    # FILTROS E CONTEXTO JINJA (Fotos, Moedas e Datas)
    # =========================================================
    
    @app.template_filter('currency')
    @app.template_filter('formato_moeda')
    def format_currency(value):
        if value is None or isinstance(value, Undefined):
            return "R$ 0,00"
        try:
            v = float(value)
            return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        except Exception:
            return "R$ 0,00"

    from datetime import timezone
    import pytz

    @app.template_filter('dt_local')
    def format_datetime_local(dt, fmt="%d/%m/%Y %H:%M", tzname="America/Fortaleza"):
        if not dt: return ""
        try:
            tz = pytz.timezone(tzname)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(tz).strftime(fmt)
        except Exception:
            return str(dt)

    @app.context_processor
    def inject_global_utilities():
        """Centraliza utilitários globais em todos os templates."""
        from app.utils.r2_helpers import gerar_link_r2
        
        def limpar_caminho_r2(caminho):
            if not caminho: return ""
            bucket_nome = "m4-clientes-docs"
            caminho_limpo = caminho.replace(f"/{bucket_nome}", "").replace(bucket_nome, "")
            caminho_limpo = caminho_limpo.replace("//", "/").lstrip("/")
            return caminho_limpo.split("#")[0].split("%23")[0]

        def gerar_link_global(path):
            if not path: return "/static/img/placeholder.jpg"
            return gerar_link_r2(limpar_caminho_r2(path))

        return {
            "now_local": now_local,
            "gerar_link": gerar_link_global
        }

    # =========================================================
    # SEED INICIAL (MODO PROTEGIDO)
    # =========================================================
    if not app.config.get("TESTING"):
        from app.models import User, Taxa, Configuracao
        from app.produtos.models import Produto

        with app.app_context():
            inspector = inspect(db.engine)
            tabelas = set(inspector.get_table_names())

            if {"users", "taxas", "produtos", "configuracoes"}.issubset(tabelas):
                # NOTA: O usuário admin não é mais criado automaticamente.
                # Crie manualmente via /admin/usuario/novo após o primeiro deploy.

                if not Taxa.query.first():
                    taxas_padrao = [Taxa(numero_parcelas=i, juros=1.0) for i in range(13)]
                    db.session.add_all(taxas_padrao)

                Configuracao.seed_defaults()
                db.session.commit()

    return app
