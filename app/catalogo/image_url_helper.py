"""
app/catalogo/image_url_helper.py
─────────────────────────────────────────────────────────────────────────────
Helper para converter URLs de imagens do CDN para o proxy com fallback.

Uso nos templates:
    {{ convert_image_url(produto.foto_url) }}
    {{ convert_image_url(marca.logo_url, 't80') }}

Função também disponível no contexto do template automaticamente.
─────────────────────────────────────────────────────────────────────────────
"""

import re
from urllib.parse import urlparse, urlsplit, urlunsplit
from flask import url_for


def convert_image_url(cdn_url: str, size_key: str = None) -> str:
    """
    Converte uma URL de imagem do CDN para o proxy com fallback.
    
    Exemplos:
        Input:  https://cdn.m4tatica.com.br/produtos/fotos/166/aa4.webp
        Output: /catalogo/image-proxy/produtos/fotos/166/aa4.webp
        
        Input:  https://cdn.m4tatica.com.br/produtos/fotos/166/aa4_t280.webp
        Output: /catalogo/image-proxy/produtos/fotos/166/aa4_t280.webp
    
    Args:
        cdn_url: URL completa da imagem no CDN ou path relativo
        size_key: (opcional) sufixo de tamanho, ex: 't280', 't160'
    
    Returns:
        URL do proxy, ex: /catalogo/image-proxy/produtos/fotos/166/aa4.webp
    """
    
    if not cdn_url:
        return ''
    
    # Extrai o path da URL
    if cdn_url.startswith('http'):
        parsed = urlparse(cdn_url)
        image_path = parsed.path.lstrip('/')
    else:
        image_path = cdn_url.lstrip('/')
    
    # Remove prefixos de bucket se existirem
    for bucket in ('m4-loja-publico', 'm4-clientes-docs'):
        if image_path.startswith(bucket + '/'):
            image_path = image_path[len(bucket) + 1:]
            break
    
    # Se size_key foi fornecido e a URL não contém o sufixo, adiciona
    if size_key and f'_{size_key}' not in image_path:
        # Insere o sufixo antes da extensão
        if '.' in image_path:
            parts = image_path.rsplit('.', 1)
            image_path = f"{parts[0]}_{size_key}.{parts[1]}"
        else:
            image_path = f"{image_path}_{size_key}"
    
    # Retorna URL do proxy
    return f"/catalogo/image-proxy/{image_path}"


def convert_resized_url(original_url: str, width: int = 280, quality: int = 82) -> str:
    """Retorna uma URL local que entrega a imagem redimensionada sob demanda."""
    if not original_url:
        return ''
    if original_url.startswith(('/static/', 'data:image/')):
        return original_url

    if original_url.startswith('/catalogo/image-proxy/'):
        proxy_url = original_url
    else:
        proxy_url = convert_image_url(original_url)

    if not proxy_url.startswith('/catalogo/image-proxy/'):
        return proxy_url
    return f"{proxy_url}?w={int(width)}&q={int(quality)}"


def convert_thumb_url(original_url: str, size_key: str = 't280') -> str:
    """
    Usa o arquivo original pelo proxy e o redimensiona sob demanda.

    Não gera sufixos de CDN como ``_t280``: esses derivados nem sempre existem
    no armazenamento, enquanto o proxy pode criar a miniatura a partir do
    original. Sufixos antigos já presentes na URL também são removidos.
    
    Uso:
        {{ convert_thumb_url(produto.foto_url, 't280') }}
    """
    if not original_url:
        return ''

    match = re.fullmatch(r't(\d+)', str(size_key or 't280'))
    width = int(match.group(1)) if match else 280
    if original_url.startswith(('/static/', 'data:image/')):
        return original_url

    parsed = urlsplit(original_url)
    clean_path = re.sub(r'_t\d+(?=\.[^/.]+$)', '', parsed.path, flags=re.IGNORECASE)
    if original_url.startswith('/catalogo/image-proxy/'):
        source_url = clean_path
    elif parsed.scheme and parsed.netloc:
        source_url = urlunsplit((parsed.scheme, parsed.netloc, clean_path, parsed.query, parsed.fragment))
    else:
        source_url = clean_path

    return convert_resized_url(source_url, width)
