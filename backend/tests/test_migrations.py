from alembic import command
from sqlalchemy import create_engine, inspect

ENTITIES = {
    "tenants",
    "users",
    "vendors",
    "purchase_orders",
    "po_lines",
    "goods_receipts",
    "grn_lines",
    "source_documents",
    "invoices",
    "invoice_lines",
    "match_results",
    "decisions",
    "audit_log",
    "api_keys",
    "llm_calls",
}


def _tables(database_url: str) -> set[str]:
    engine = create_engine(database_url)
    tables = set(inspect(engine).get_table_names()) - {"alembic_version"}
    engine.dispose()
    return tables


def test_migrate_up_and_down_on_a_fresh_database(fresh_database_url, alembic_config):
    command.upgrade(alembic_config, "head")
    assert _tables(fresh_database_url) == ENTITIES

    command.downgrade(alembic_config, "base")
    assert _tables(fresh_database_url) == set()

    command.upgrade(alembic_config, "head")
    assert _tables(fresh_database_url) == ENTITIES


def test_models_match_the_migrations(alembic_config):
    command.upgrade(alembic_config, "head")

    command.check(alembic_config)
