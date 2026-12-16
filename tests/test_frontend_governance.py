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
