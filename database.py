import os
import re
import hashlib
from datetime import datetime
import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor
import streamlit as st


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def _obtener_db_url() -> str:
    try:
        if "supabase" in st.secrets and "db_url" in st.secrets["supabase"]:
            return str(st.secrets["supabase"]["db_url"]).strip()
        if "DATABASE_URL" in st.secrets:
            return str(st.secrets["DATABASE_URL"]).strip()
    except Exception:
        pass

    env_url = os.environ.get("DATABASE_URL") or os.environ.get("SUPABASE_DB_URL") or ""
    if env_url.strip():
        return env_url.strip()

    raise RuntimeError(
        "No se encontró la cadena de conexión a Supabase Postgres. "
        "Configura [supabase] db_url en .streamlit/secrets.toml o en los Secrets de Streamlit Cloud."
    )


def get_connection():
    conn = psycopg2.connect(_obtener_db_url(), cursor_factory=RealDictCursor)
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
