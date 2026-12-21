import ast
from pathlib import Path


MIGRATIONS_DIR = Path(__file__).resolve().parents[1] / "migrations" / "versions"
ALEMBIC_VERSION_NUM_LIMIT = 32


def test_revision_ids_fit_alembic_version_column():
    revisions = []
    for migration_file in MIGRATIONS_DIR.glob("*.py"):
        tree = ast.parse(migration_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "revision"
                for target in node.targets
            ) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                revisions.append((migration_file.name, node.value.value))

    assert revisions, "Nenhuma revisão Alembic foi encontrada"
    too_long = [
        (filename, revision)
        for filename, revision in revisions
        if len(revision) > ALEMBIC_VERSION_NUM_LIMIT
    ]
    assert not too_long, (
        "IDs de revisão excedem alembic_version.version_num (VARCHAR(32)): "
        f"{too_long}"
    )
