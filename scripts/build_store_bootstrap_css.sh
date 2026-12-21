#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
SOURCE="app/static/vendor/bootstrap/bootstrap.min.css"
DEST="app/static/vendor/bootstrap/bootstrap-store.min.css"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

# O asset Bootstrap original permanece intacto para admin, autenticação e impressão.
# Este bundle considera os templates da loja/carrinho e os scripts que podem
# adicionar classes em runtime. A safelist cobre classes emitidas pelo Bootstrap
# JS e classes cujos nomes são montados por Jinja/JavaScript.
npx --yes purgecss@9.1.0 \
  --css "$SOURCE" \
  --content \
    'app/loja/templates/loja/**/*.html' \
    'app/carrinho/templates/carrinho/**/*.html' \
    'app/static/js/**/*.js' \
  --safelist \
    active show fade collapsing modal-open modal-backdrop offcanvas-backdrop backdrop \
    d-none dropdown-toggle is-invalid is-valid was-validated disabled selected \
    carousel-item-next carousel-item-prev carousel-item-start carousel-item-end \
    showing hiding tooltip tooltip-arrow tooltip-inner popover popover-arrow popover-header popover-body \
    alert-primary alert-secondary alert-success alert-danger alert-warning alert-info alert-light alert-dark \
    text-bg-primary text-bg-secondary text-bg-success text-bg-danger text-bg-warning text-bg-info text-bg-light text-bg-dark \
    text-danger text-dark text-success text-warning text-info \
  --output "$TMP_DIR"

install -m 0644 "$TMP_DIR/bootstrap.min.css" "$DEST"
printf 'Gerado %s (%s bytes)\n' "$DEST" "$(wc -c < "$DEST" | tr -d ' ')"
