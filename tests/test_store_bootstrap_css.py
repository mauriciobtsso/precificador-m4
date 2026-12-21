from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP_DIR = ROOT / "app/static/vendor/bootstrap"


def test_store_base_uses_dedicated_reduced_bootstrap_asset():
    store_base = (ROOT / "app/loja/templates/loja/base.html").read_text(encoding="utf-8")
    assert "vendor/bootstrap/bootstrap-store.min.css" in store_base
    assert "vendor/bootstrap/bootstrap.min.css')" not in store_base


def test_reduced_bootstrap_keeps_runtime_component_and_dynamic_state_selectors():
    css = (BOOTSTRAP_DIR / "bootstrap-store.min.css").read_text(encoding="utf-8")

    required_selectors = (
        ".container{",
        ".row{",
        ".btn{",
        ".form-control",
        ".collapse:not(.show)",
        ".collapsing",
        ".dropdown-menu.show",
        ".offcanvas-backdrop",
        ".modal-backdrop",
        ".toast.showing",
        ".carousel-item-next",
        ".carousel-item-prev",
        ".carousel-item-start",
        ".carousel-item-end",
        ".alert-danger",
        ".alert-success",
        ".alert-warning",
        ".text-bg-danger",
        ".is-invalid",
    )
    missing = [selector for selector in required_selectors if selector not in css]
    assert not missing, f"Seletores Bootstrap necessários ausentes: {missing}"


def test_store_bootstrap_is_at_least_fifty_percent_smaller_than_shared_asset():
    full_size = (BOOTSTRAP_DIR / "bootstrap.min.css").stat().st_size
    store_size = (BOOTSTRAP_DIR / "bootstrap-store.min.css").stat().st_size
    assert store_size < full_size * 0.5


def test_non_store_consumers_keep_the_original_bootstrap_asset():
    unchanged_consumers = (
        ROOT / "app/templates/base.html",
        ROOT / "app/templates/base_auth.html",
        ROOT / "app/loja_admin/templates/loja_admin/base_admin.html",
        ROOT / "app/vendas/templates/vendas/print_documento.html",
    )
    for path in unchanged_consumers:
        template = path.read_text(encoding="utf-8")
        assert "vendor/bootstrap/bootstrap.min.css" in template, str(path)
