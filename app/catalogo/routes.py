# app/catalogo/routes.py
# ============================================================
# CATÁLOGO DE ATENDIMENTO — M4 TÁTICA
# Interface presencial otimizada para iPad Mini A1454
# Reutiliza 100% dos models, queries e utilitários existentes
# ============================================================

import re
import unicodedata
from pathlib import Path
from flask import Response, render_template, request, jsonify, abort, current_app
from sqlalchemy import and_, or_, func
from sqlalchemy.orm import joinedload, subqueryload

from app.catalogo import catalogo_bp
from app import db
from app.produtos.models import Produto, CLASSIFICACOES_LEGAIS
from app.produtos.categorias.models import CategoriaProduto
from app.produtos.configs.models import MarcaProduto, CalibreProduto, TipoProduto
from app.utils.r2_helpers import gerar_link_r2
# from app.utils.thumbnail_utils import get_thumb_url  # Substituído pelo proxy
from app.utils.image_proxy import serve_image_with_fallback
from app.catalogo.image_url_helper import (
    convert_image_url,
    convert_thumb_url,
    convert_resized_url,
)

# ────────────────────────────────────────────────────────────
# HELPER LOCAL: compatível com o padrão de loja/routes.py
# ────────────────────────────────────────────────────────────
def _limpar_caminho_r2(caminho: str) -> str:
    """Extrai r2_key limpo — mesmo padrão de app/loja/routes.py."""
    if not caminho:
        return ""
    if caminho.startswith("http"):
        from urllib.parse import urlparse
        caminho = urlparse(caminho).path
    for bucket in ("m4-loja-publico", "m4-clientes-docs"):
        if caminho.lstrip("/").startswith(bucket + "/"):
            caminho = caminho.lstrip("/")[len(bucket) + 1:]
            break
    caminho = caminho.replace("//", "/").lstrip("/")
    return caminho.split("%23")[0].split("#")[0]


def _gerador_link(path: str) -> str:
    return gerar_link_r2(_limpar_caminho_r2(path))


# ────────────────────────────────────────────────────────────
# BUSCA: todos os termos podem corresponder a campos diferentes.
# Ex.: "pistola 9mm" encontra a categoria/nome e o calibre.
# ────────────────────────────────────────────────────────────
def _normalizar_termo(termo: str) -> str:
    """Remove acentos, converte para minúsculas e colapsa separadores."""
    termo = unicodedata.normalize('NFKD', termo).encode('ascii', 'ignore').decode('ascii')
    return re.sub(r'[\s\-_\.]+', ' ', termo.lower().strip())


_CLASSIFICACAO_POR_TERMO = {
    'permitido': 'permitido',
    'permitida': 'permitido',
    'permitidos': 'permitido',
    'permitidas': 'permitido',
    'restrito': 'restrito',
    'restrita': 'restrito',
    'restritos': 'restrito',
    'restritas': 'restrito',
}

_VARIANTES_BUSCA = {
    'revolver': {'revolver', 'revólver'},
}


def _interpretar_busca(termo: str):
    """Extrai classificação legal implícita sem inferir ou alterar dados.

    A classificação só é aplicada quando o usuário usa um dos termos
    inequívocos de Permitido/Restrito. Palavras estruturais como ``calibre``
    e ``ou`` são removidas apenas da parte textual, permitindo consultas como
    ``pistola calibre permitida`` sem exigir que esses termos estejam no
    cadastro do produto.
    """
    normalizado = _normalizar_termo(termo or '')
    tokens = normalizado.split()[:12]
    classificacao = next(
        (_CLASSIFICACAO_POR_TERMO[token] for token in tokens if token in _CLASSIFICACAO_POR_TERMO),
        None,
    )

    if not classificacao:
        return normalizado, None

    estruturais = {'ou', 'e', 'de', 'da', 'do', 'das', 'dos', 'a', 'o', 'as', 'os', 'calibre'}
    tokens_textuais = [
        token for token in tokens
        if token not in _CLASSIFICACAO_POR_TERMO and token not in estruturais
    ]

    # Evita transformar uma consulta composta apenas por termos jurídicos em
    # uma listagem sem texto; nesse caso o filtro legal continua válido.
    return ' '.join(tokens_textuais), classificacao


def _build_search_filter(termo: str):
    """Exige cada palavra da busca, permitindo que esteja em campos distintos."""
    campos = (
        Produto.nome,
        Produto.nome_comercial,
        Produto.codigo,
        Produto.descricao,
        Produto.tags_palavras_chave,
        Produto.descricao_comercial,
        CalibreProduto.nome,
        MarcaProduto.nome,
        CategoriaProduto.nome,
        TipoProduto.nome,
    )
    condicoes_por_termo = []
    tokens_brutos = re.findall(r'\S+', (termo or '').strip())[:8]

    for token_bruto in tokens_brutos:
        token_normalizado = _normalizar_termo(token_bruto)
        partes = token_normalizado.split()
        for parte in partes:
            variantes = set(_VARIANTES_BUSCA.get(parte, {parte}))
            token_original = token_bruto.strip('.,;:()[]{}"\'')
            if token_original:
                variantes.add(token_original)

            # Permite equivalência entre 9mm, 9 mm e 9-mm.
            numero_letras = re.match(r'^(\d+)([a-z]+)$', parte)
            if numero_letras:
                variantes.add(numero_letras.group(1) + ' ' + numero_letras.group(2))
                variantes.add(numero_letras.group(1) + '-' + numero_letras.group(2))

            por_campo = []
            for variante in variantes:
                escapada = variante.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
                padrao = '%' + escapada + '%'
                por_campo.extend(campo.ilike(padrao, escape='\\') for campo in campos)
            condicoes_por_termo.append(or_(*por_campo))

    return and_(*condicoes_por_termo) if condicoes_por_termo else None


# ────────────────────────────────────────────────────────────
# CONTEXT PROCESSOR: dados comuns a todos os templates do catálogo
# ────────────────────────────────────────────────────────────
@catalogo_bp.context_processor
def inject_catalogo_data():
    """Injeta categorias e configurações globais no contexto do catálogo."""
    try:
        # A lista de categorias só existe na home. Não repetir essa consulta
        # nem carregar configurações sem uso no detalhe, muito acessado no iPad.
        categorias = []
        if request.endpoint == 'catalogo.index':
            categorias = CategoriaProduto.query.filter_by(pai_id=None)\
                .order_by(CategoriaProduto.ordem_exibicao.asc()).all()

        return dict(
            catalogo_categorias=categorias,
            catalogo_gerar_link=_gerador_link,
            convert_image_url=convert_image_url,
            convert_thumb_url=convert_thumb_url,
            convert_resized_url=convert_resized_url,
        )
    except Exception as e:
        current_app.logger.error(f"[CATALOGO] Erro no context_processor: {e}")
        return dict(
            catalogo_categorias=[],
            catalogo_gerar_link=_gerador_link,
            convert_image_url=convert_image_url,
            convert_thumb_url=convert_thumb_url,
            convert_resized_url=convert_resized_url,
        )


# ============================================================
# ROTA: PROXY DE IMAGENS COM FALLBACK PARA NAVEGADORES ANTIGOS
# ============================================================
@catalogo_bp.route('/image-proxy/<path:image_path>')
def image_proxy(image_path):
    """
    Proxy de imagens com detecção automática de suporte a WebP.
    Se o navegador não suporta WebP (ex: iOS 9.3.6), converte para JPEG.
    
    Exemplos:
        /catalogo/image-proxy/produtos/fotos/166/aa4.webp
        /catalogo/image-proxy/produtos/fotos/166/aa4_t280.webp
    """
    return serve_image_with_fallback(image_path)


@catalogo_bp.route('/service-worker.js')
def service_worker():
    """Entrega o worker no próprio escopo /catalogo/ para habilitar cache offline."""
    source = Path(__file__).with_name('service_worker.js').read_text(encoding='utf-8')
    response = Response(source, mimetype='application/javascript')
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Service-Worker-Allowed'] = '/catalogo/'
    return response


@catalogo_bp.route('/offline.manifest')
def offline_manifest():
    """Fallback AppCache para iPad Mini 1/iOS 9, sem suporte a Service Worker."""
    manifest = Path(__file__).with_name('appcache_manifest.txt').read_text(encoding='utf-8')
    response = Response(manifest, mimetype='text/cache-manifest')
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    return response


# ============================================================
# ROTA: PÁGINA INICIAL DO CATÁLOGO
# ============================================================
@catalogo_bp.route('/', strict_slashes=False)
def index():
    """
    Página inicial do catálogo de atendimento.
    Exibe: campo de busca, categorias, destaques, lançamentos, promoções.
    """
    termo_busca = request.args.get('q', '').strip()[:120]
    calibre_raw = request.args.get('calibre', '').strip()
    try:
        calibre_id = int(calibre_raw) if calibre_raw else None
        if calibre_id is not None and calibre_id < 1:
            calibre_id = None
    except (TypeError, ValueError):
        calibre_id = None

    classificacao_legal = (request.args.get('classificacao') or '').strip().lower()
    if classificacao_legal not in {'permitido', 'restrito'}:
        classificacao_legal = None

    termo_filtro, classificacao_implicita = _interpretar_busca(termo_busca)
    if not classificacao_legal:
        classificacao_legal = classificacao_implicita

    calibres = CalibreProduto.query.join(
        Produto, Produto.calibre_id == CalibreProduto.id
    ).filter(
        Produto.visivel_loja == True
    ).distinct().order_by(CalibreProduto.nome.asc()).all()

    busca_ativa = bool(termo_busca or calibre_id or classificacao_legal)
    if busca_ativa:
        consulta = Produto.query.outerjoin(Produto.calibre_rel)\
            .outerjoin(Produto.marca_rel)\
            .outerjoin(Produto.categoria)\
            .outerjoin(Produto.tipo_rel)\
            .filter(Produto.visivel_loja == True)

        if termo_filtro:
            consulta = consulta.filter(_build_search_filter(termo_filtro))
        if calibre_id:
            consulta = consulta.filter(Produto.calibre_id == calibre_id)
        if classificacao_legal:
            consulta = consulta.filter(Produto.classificacao_legal == classificacao_legal)

        pagina = request.args.get('page', 1, type=int)
        resultados = consulta.options(
            joinedload(Produto.marca_rel),
            joinedload(Produto.categoria),
            joinedload(Produto.calibre_rel),
        ).order_by(
            Produto.destaque_home.desc(),
            Produto.criado_em.desc(),
        ).paginate(page=pagina, per_page=24, error_out=False)

        return render_template(
            'catalogo/index.html',
            destaques=[],
            lancamentos=[],
            promocoes=[],
            gerar_link=_gerador_link,
            catalogo_calibres=calibres,
            search_active=True,
            search_query=termo_busca,
            calibre_selecionado=str(calibre_id or ''),
            classificacao_selecionada=classificacao_legal or '',
            classificacoes_legais=CLASSIFICACOES_LEGAIS,
            search_pagination=resultados,
        )

    opts = (joinedload(Produto.marca_rel), joinedload(Produto.categoria))

    # Destaques (destaque_home=True)
    destaques = Produto.query\
        .filter_by(visivel_loja=True, destaque_home=True)\
        .options(*opts)\
        .order_by(Produto.criado_em.desc())\
        .limit(8).all()

    # Se não há destaques marcados, usa os mais recentes
    if not destaques:
        destaques = Produto.query\
            .filter_by(visivel_loja=True)\
            .options(*opts)\
            .order_by(Produto.criado_em.desc())\
            .limit(8).all()

    # Lançamentos (últimos cadastrados)
    lancamentos = Produto.query\
        .filter_by(visivel_loja=True)\
        .options(*opts)\
        .order_by(Produto.criado_em.desc())\
        .limit(8).all()

    # Promoções ativas
    from app.utils.datetime import now_local
    agora = now_local()
    promocoes = Produto.query.filter(
        Produto.visivel_loja == True,
        Produto.promo_ativada == True,
        Produto.promo_data_inicio <= agora,
        Produto.promo_data_fim >= agora,
    ).options(*opts).limit(8).all()

    return render_template(
        'catalogo/index.html',
        destaques=destaques,
        lancamentos=lancamentos,
        promocoes=promocoes,
        gerar_link=_gerador_link,
        catalogo_calibres=calibres,
        search_active=False,
        search_query='',
        calibre_selecionado='',
        classificacao_selecionada='',
        classificacoes_legais=CLASSIFICACOES_LEGAIS,
        search_pagination=None,
    )


# ============================================================
# ROTA: DETALHE DO PRODUTO
# ============================================================
@catalogo_bp.route('/produto/<string:slug>')
def produto(slug):
    """
    Página de detalhe do produto — interface de apresentação premium.
    Acessível também por ID: /catalogo/produto/<id> via redirecionamento.
    """
    p = Produto.query.filter_by(slug=slug, visivel_loja=True)\
        .options(
            joinedload(Produto.marca_rel),
            joinedload(Produto.categoria),
            joinedload(Produto.calibre_rel),
            joinedload(Produto.tipo_rel),
            joinedload(Produto.funcionamento_rel),
            subqueryload(Produto.fotos),
        ).first_or_404()

    # Produtos relacionados: mesma categoria E/OU mesmo calibre
    relacionados_query = Produto.query.filter(
        Produto.visivel_loja == True,
        Produto.id != p.id,
    ).options(
        joinedload(Produto.marca_rel),
        joinedload(Produto.categoria),
    )

    # Tenta por categoria + calibre primeiro
    if p.categoria_id and p.calibre_id:
        relacionados = relacionados_query.filter(
            or_(
                Produto.categoria_id == p.categoria_id,
                Produto.calibre_id == p.calibre_id,
            )
        ).limit(6).all()
    elif p.categoria_id:
        relacionados = relacionados_query.filter(
            Produto.categoria_id == p.categoria_id
        ).limit(6).all()
    elif p.calibre_id:
        relacionados = relacionados_query.filter(
            Produto.calibre_id == p.calibre_id
        ).limit(6).all()
    else:
        relacionados = relacionados_query.limit(6).all()

    # Preço de venda (público — mesmo da loja virtual)
    precos = p.calcular_precos()

    return render_template(
        'catalogo/produto.html',
        produto=p,
        precos=precos,
        relacionados=relacionados,
        gerar_link=_gerador_link,
    )


# ============================================================
# ROTA: ACESSO POR ID (redireciona para slug)
# ============================================================
@catalogo_bp.route('/produto/id/<int:produto_id>')
def produto_por_id(produto_id):
    """Redireciona acesso por ID para a URL canônica por slug."""
    from flask import redirect, url_for
    p = Produto.query.get_or_404(produto_id)
    if not p.visivel_loja:
        abort(404)
    return redirect(url_for('catalogo.produto', slug=p.slug), code=301)


# ============================================================
# API: BUSCA INSTANTÂNEA (JSON)
# ============================================================
@catalogo_bp.route('/api/buscar')
def api_buscar():
    """
    Endpoint de busca instantânea para o campo de pesquisa.
    Retorna JSON com até 20 produtos.
    Busca tolerante: normaliza acentuação, maiúsculas, separadores.
    Busca em: nome, nome_comercial, codigo, descricao, tags, calibre, marca,
    categoria e tipo de produto; também interpreta classificação legal implícita.
    """
    termo = request.args.get('q', '').strip()[:120]

    if len(termo) < 2:
        return jsonify({'produtos': [], 'total': 0})

    try:
        termo_filtro, classificacao_implicita = _interpretar_busca(termo)
        filtro_busca = _build_search_filter(termo_filtro)

        produtos = Produto.query.outerjoin(Produto.calibre_rel)\
            .outerjoin(Produto.marca_rel)\
            .outerjoin(Produto.categoria)\
            .outerjoin(Produto.tipo_rel)\
            .filter(Produto.visivel_loja == True)
        if filtro_busca is not None:
            produtos = produtos.filter(filtro_busca)
        if classificacao_implicita:
            produtos = produtos.filter(Produto.classificacao_legal == classificacao_implicita)

        produtos = produtos.options(
                joinedload(Produto.marca_rel),
                joinedload(Produto.categoria),
                joinedload(Produto.calibre_rel),
                joinedload(Produto.tipo_rel),
            ).order_by(
                Produto.destaque_home.desc(),
                Produto.criado_em.desc()
            ).limit(20).all()

        resultado = []
        for p in produtos:
            foto_url = p.foto_url or ''
            if foto_url and not foto_url.startswith('http'):
                foto_url = _gerador_link(foto_url)
            elif not foto_url:
                foto_url = '/static/img/placeholder.jpg'

            # Usa thumbnail para performance no autocomplete
            thumb = convert_thumb_url(p.foto_url, 't160') if p.foto_url else foto_url

            resultado.append({
                'id': p.id,
                'slug': p.slug,
                'nome': p.nome_comercial or p.nome,
                'codigo': p.codigo,
                'categoria': p.categoria.nome if p.categoria else '',
                'calibre': p.calibre_rel.nome if p.calibre_rel else '',
                'marca': p.marca_rel.nome if p.marca_rel else '',
                'preco': float(p.preco_a_vista or 0),
                'foto': thumb,
                'disponivel': (p.estoque_disponivel or 0) > 0,
                'em_promocao': bool(p.promo_ativada),
            })

        return jsonify({'produtos': resultado, 'total': len(resultado)})

    except Exception as e:
        current_app.logger.error(f"[CATALOGO] Erro na busca: {e}")
        return jsonify({'produtos': [], 'total': 0, 'erro': 'Erro interno'}), 500


# ============================================================
# API: PRODUTOS RELACIONADOS (para carregamento lazy na página)
# ============================================================
@catalogo_bp.route('/api/produto/<int:produto_id>/relacionados')
def api_relacionados(produto_id):
    """Retorna JSON com produtos relacionados — categoria e/ou calibre."""
    try:
        p = Produto.query.get_or_404(produto_id)

        query = Produto.query.filter(
            Produto.visivel_loja == True,
            Produto.id != produto_id,
        ).options(
            joinedload(Produto.marca_rel),
            joinedload(Produto.categoria),
        )

        if p.categoria_id and p.calibre_id:
            query = query.filter(or_(
                Produto.categoria_id == p.categoria_id,
                Produto.calibre_id == p.calibre_id,
            ))
        elif p.categoria_id:
            query = query.filter(Produto.categoria_id == p.categoria_id)

        relacionados = query.limit(6).all()

        resultado = []
        for r in relacionados:
            thumb = convert_thumb_url(r.foto_url, 't280') if r.foto_url else '/static/img/placeholder.jpg'
            resultado.append({
                'id': r.id,
                'slug': r.slug,
                'nome': r.nome_comercial or r.nome,
                'marca': r.marca_rel.nome if r.marca_rel else '',
                'categoria': r.categoria.nome if r.categoria else '',
                'preco': float(r.preco_a_vista or 0),
                'foto': thumb,
            })

        return jsonify({'relacionados': resultado})
    except Exception as e:
        current_app.logger.error(f"[CATALOGO] Erro em relacionados: {e}")
        return jsonify({'relacionados': []}), 500


# ============================================================
# API: CATEGORIAS COM CONTAGEM (para chips de filtro)
# ============================================================
@catalogo_bp.route('/api/categorias')
def api_categorias():
    """Retorna categorias com contagem de produtos visíveis."""
    try:
        categorias = CategoriaProduto.query\
            .options(subqueryload(CategoriaProduto.subcategorias))\
            .order_by(CategoriaProduto.ordem_exibicao.asc()).all()

        resultado = []
        for cat in categorias:
            # Conta produtos nesta categoria e subcategorias
            ids = [cat.id] + [s.id for s in cat.subcategorias]
            total = Produto.query.filter(
                Produto.categoria_id.in_(ids),
                Produto.visivel_loja == True,
            ).count()

            if total > 0:
                resultado.append({
                    'id': cat.id,
                    'nome': cat.nome,
                    'slug': cat.slug,
                    'icone': cat.icone_loja or '',
                    'total': total,
                })

        return jsonify({'categorias': resultado})
    except Exception as e:
        current_app.logger.error(f"[CATALOGO] Erro em categorias: {e}")
        return jsonify({'categorias': []}), 500


# ============================================================
# API: FILTRAR POR CATEGORIA
# ============================================================
@catalogo_bp.route('/api/categoria/<string:slug>')
def api_categoria(slug):
    """Retorna produtos de uma categoria para os filtros de chip."""
    try:
        cat = CategoriaProduto.query.filter_by(slug=slug)\
            .options(subqueryload(CategoriaProduto.subcategorias))\
            .first_or_404()

        ids = [cat.id] + [s.id for s in cat.subcategorias]
        page = request.args.get('page', 1, type=int)

        pagination = Produto.query.filter(
            Produto.categoria_id.in_(ids),
            Produto.visivel_loja == True,
        ).options(
            joinedload(Produto.marca_rel),
            joinedload(Produto.categoria),
            joinedload(Produto.calibre_rel),
        ).order_by(
            Produto.destaque_home.desc(),
            Produto.criado_em.desc()
        ).paginate(page=page, per_page=20, error_out=False)

        resultado = []
        for p in pagination.items:
            thumb = convert_thumb_url(p.foto_url, 't280') if p.foto_url else '/static/img/placeholder.jpg'
            resultado.append({
                'id': p.id,
                'slug': p.slug,
                'nome': p.nome_comercial or p.nome,
                'marca': p.marca_rel.nome if p.marca_rel else '',
                'calibre': p.calibre_rel.nome if p.calibre_rel else '',
                'preco': float(p.preco_a_vista or 0),
                'foto': thumb,
                'disponivel': (p.estoque_disponivel or 0) > 0,
                'em_promocao': bool(p.promo_ativada),
            })

        return jsonify({
            'produtos': resultado,
            'total': pagination.total,
            'paginas': pagination.pages,
            'pagina_atual': page,
            'categoria': {'nome': cat.nome, 'slug': cat.slug},
        })
    except Exception as e:
        current_app.logger.error(f"[CATALOGO] Erro em categoria: {e}")
        return jsonify({'produtos': [], 'total': 0}), 500
