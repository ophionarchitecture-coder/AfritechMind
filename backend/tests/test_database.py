from app.database import normalize_database_url


def test_normalize_postgresql_url_uses_psycopg_driver() -> None:
    url = normalize_database_url(
        "postgresql://app:secret%40password@db.example.test:5432/afritechmind"
    )

    assert url == (
        "postgresql+psycopg://app:secret%40password"
        "@db.example.test:5432/afritechmind"
    )


def test_normalize_legacy_postgres_scheme() -> None:
    url = normalize_database_url(
        "postgres://app:secret@db.example.test/afritechmind"
    )

    assert url == "postgresql+psycopg://app:secret@db.example.test/afritechmind"


def test_normalize_keeps_other_database_urls_unchanged() -> None:
    url = normalize_database_url("sqlite:///./afritechmind_wallet.db")

    assert url == "sqlite:///./afritechmind_wallet.db"
