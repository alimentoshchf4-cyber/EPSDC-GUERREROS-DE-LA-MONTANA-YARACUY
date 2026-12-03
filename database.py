import os
import re
import hashlib
from datetime import datetime
from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse
import pandas as pd
import streamlit as st

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    _PSYCOPG2_ERROR = None
except Exception as exc:
    psycopg2 = None
    RealDictCursor = None
    _PSYCOPG2_ERROR = exc


def hash_password(password: str) -> str:
    return hashlib.sha256((password or "").encode("utf-8")).hexdigest()


def _obtener_db_url() -> str:
    candidatos = []
    try:
        if "supabase" in st.secrets:
            sec_sup = st.secrets["supabase"]
            for k in ("db_url", "database_url", "url"):
                if k in sec_sup and sec_sup[k]:
                    candidatos.append(str(sec_sup[k]).strip())
        for k in ("SUPABASE_DB_URL", "DATABASE_URL", "DB_URL"):
            if k in st.secrets and st.secrets[k]:
                candidatos.append(str(st.secrets[k]).strip())
    except Exception:
        pass

    for env_k in ("SUPABASE_DB_URL", "DATABASE_URL", "DB_URL"):
        val = os.environ.get(env_k, "")
        if val.strip():
            candidatos.append(val.strip())

    for url in candidatos:
        if url and "TU_PROJECT_REF" not in url and "TU_CONTRASEÑA_SUPABASE" not in url:
            return url

    raise RuntimeError(
        "Falta configurar la URL real de Supabase en .streamlit/secrets.toml o en los Secrets de Streamlit Cloud "
        "(ejemplo: [supabase] -> db_url = \"postgresql://postgres.<ref>:<password>@...pooler.supabase.com:6543/postgres?sslmode=require\")."
    )


def _normalizar_url_pg(raw_url: str) -> str:
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    parsed = urlparse(url)
    query_params = dict(parse_qsl(parsed.query, keep_blank_values=True))
    query_params.setdefault("sslmode", "require")
    return urlunparse(parsed._replace(query=urlencode(query_params)))


def get_connection():
    if psycopg2 is None:
        raise RuntimeError(f"psycopg2-binary no está disponible en el entorno: {_PSYCOPG2_ERROR}")
    dsn = _normalizar_url_pg(_obtener_db_url())
    conn = psycopg2.connect(dsn, cursor_factory=RealDictCursor, connect_timeout=10)
    conn.autocommit = False
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()
    try:
        usuarios_iniciales = [
            ("gerencia", hash_password("Admin2026*"), "Vocería de Administración y Contraloría", "Coordinador General EPSDC", "Gerencia General y Contraloría Social", "ADMIN"),
            ("almacen", hash_password("Almacen2026*"), "Coordinador de Almacén", "Jefe de Almacén e Inventario", "Unidad de Almacén, Recepción e Inventario", "ALMACEN"),
            ("compras", hash_password("Compras2026*"), "Coordinador de Acopio y Compras", "Analista de Compras y Abastecimiento", "Unidad de Compras y Abastecimiento", "COMPRAS"),
            ("finanzas", hash_password("Finanzas2026*"), "Coordinador de Finanzas y Tesorería", "Administrador Contable y Tesorero", "Unidad Financiera, Facturación y Tesorería", "FINANZAS"),
            ("ventas", hash_password("Ventas2026*"), "Coordinador de Comercialización", "Jefe de Despacho y Fuerza de Ventas", "Unidad de Despacho, Comercialización y Ventas", "VENTAS"),
        ]
        cur.executemany(
            """
            INSERT INTO usuarios (username, password_hash, nombre_completo, cargo, unidad, rol)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (username) DO NOTHING
            """,
            usuarios_iniciales,
        )

        productos_iniciales = [
            ("PTC-050", "Por Tu Café Molido Gourmet 50g (Bulto x 40 unid)", "Producto Terminado - Café", "Bulto", 120.0, 25.0, 22.00, 28.00, 26.00, "Estante A1 - Producto Terminado"),
            ("PTC-100", "Por Tu Café Molido Gourmet 100g (Bulto x 25 unid)", "Producto Terminado - Café", "Bulto", 150.0, 30.0, 26.50, 34.00, 31.50, "Estante A2 - Producto Terminado"),
            ("PTC-200", "Por Tu Café Molido Gourmet 200g (Bulto x 20 unid)", "Producto Terminado - Café", "Bulto", 180.0, 35.0, 41.00, 52.00, 48.00, "Estante A3 - Producto Terminado"),
            ("MP-CAF-ORO", "Café Verde / Oro Seleccionado (Quintal 46 kg)", "Materia Prima Agrícola", "Quintal", 65.0, 15.0, 135.00, 155.00, 148.00, "Silo / Zona Acopio B1"),
            ("MP-ARR-PAD", "Arroz Paddy Húmedo/Acondicionado (Saco 50 kg)", "Materia Prima Agrícola", "Saco", 90.0, 20.0, 24.00, 30.00, 28.00, "Zona Acopio B2"),
            ("INS-FERT-NPK", "Fertilizante Granulado NPK 15-15-15 (Saco 50 kg)", "Insumos Agrícolas", "Saco", 80.0, 15.0, 32.00, 38.00, 36.00, "Bodega Insumos C1"),
            ("INS-BIO-FOL", "Bioestimulante Orgánico Foliar (Galón 4 Lts)", "Insumos Agrícolas", "Galón", 55.0, 10.0, 14.00, 18.50, 17.00, "Bodega Insumos C2"),
            ("HER-MACH-22", "Machete Agrícola Acero Templado 22 Pulgadas", "Herramientas Agrícolas", "Unidad", 70.0, 15.0, 6.50, 9.00, 8.20, "Estante Herramientas D1"),
            ("HER-ASPER-20", "Asperjadora Manual de Espalda 20 Litros", "Herramientas Agrícolas", "Unidad", 25.0, 5.0, 34.00, 44.00, 41.00, "Estante Herramientas D2"),
        ]
        cur.executemany(
            """
            INSERT INTO inventario
            (sku, nombre, categoria, unidad_medida, stock_actual, stock_minimo,
             costo_unitario_usd, precio_detal_usd, precio_mayor_usd, ubicacion_bodega)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (sku) DO NOTHING
            """,
            productos_iniciales,
        )

        cuentas_ini = [
            ("CTA-CAJA-USD", "Caja Efectivo Divisas Sede", "Caja", "USD", 0.0, "Activa"),
            ("CTA-CAJA-VES", "Caja Chica Bolívares", "Caja", "VES", 0.0, "Activa"),
            ("CTA-BCO-VES", "Cuenta Bancaria Principal (BCV / Transferencia / Pago Móvil)", "Banco", "VES", 0.0, "Activa"),
            ("CTA-DIG-USD", "Billetera / Canal Digital Divisas", "Digital", "USD", 0.0, "Activa"),
        ]
        cur.executemany(
            """
            INSERT INTO cuentas_tesoreria (codigo_cuenta, nombre_cuenta, tipo_cuenta, moneda, saldo_actual, estado)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (codigo_cuenta) DO NOTHING
            """,
            cuentas_ini,
        )

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def autenticar_usuario(username: str, password: str):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT * FROM usuarios WHERE LOWER(username) = %s AND password_hash = %s",
            ((username or "").strip().lower(), hash_password(password)),
        )
        user = cur.fetchone()
        return dict(user) if user else None
    finally:
        conn.close()


def query_df(sql: str, params=()) -> pd.DataFrame:
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(sql, params)
        rows = cur.fetchall()
        if not rows:
            cols = [desc[0] for desc in cur.description] if cur.description else []
            return pd.DataFrame(columns=cols)
        return pd.DataFrame([dict(r) for r in rows])
    finally:
        conn.close()


TABLAS_PERMITIDAS_CODIGO = {
    "movimientos_almacen": "codigo_doc",
    "compras": "codigo_compra",
    "ventas": "codigo_venta",
    "tesoreria": "codigo_recibo",
    "facturas_emitidas": "numero_factura",
    "compromisos_cxp": "codigo_cxp",
    "gastos_costos": "codigo_registro",
    "preventas": "codigo_preventa",
    "registro_ventas_diarias": "codigo_registro",
    "prospeccion_diaria": "codigo_prospecto",
}


def generar_codigo(prefijo: str, tabla: str) -> str:
    col = TABLAS_PERMITIDAS_CODIGO.get(tabla)
    if not col:
        raise ValueError(f"Tabla no permitida para generar código: {tabla}")
    year = datetime.now().year
    patron = f"{prefijo}-{year}-%"
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(f"SELECT {col} AS cod FROM {tabla} WHERE {col} LIKE %s", (patron,))
        max_num = 0
        for r in cur.fetchall():
            m = re.search(r"-(\d+)$", str(r["cod"] or ""))
            if m:
                max_num = max(max_num, int(m.group(1)))
        return f"{prefijo}-{year}-{max_num + 1:04d}"
    finally:
        conn.close()
