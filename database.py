from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse


def _normalizar_url_pg(raw_url: str) -> str:
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    parsed = urlparse(url)
    query_params = dict(parse_qsl(parsed.query, keep_blank_values=True))
    query_params.setdefault("sslmode", "require")
    new_query = urlencode(query_params)
    return urlunparse(parsed._replace(query=new_query))


def get_connection():
    dsn = _normalizar_url_pg(_obtener_db_url())
    try:
        conn = psycopg2.connect(dsn, cursor_factory=RealDictCursor, connect_timeout=10)
        conn.autocommit = False
        return conn
    except psycopg2.OperationalError as exc:
        raise RuntimeError(
            f"No se pudo conectar a Supabase PostgreSQL. Verifique host (pooler:6543), "
            f"usuario, contraseña y estado del proyecto en Supabase. Detalle: {exc}"
        ) from exc
