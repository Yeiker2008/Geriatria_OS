# -*- coding: utf-8 -*-
# marketplace_pro.py - Motor Multi-Vendedor estilo Airbnb con 500GB Drive y Custodia Anti-Estafa.
import hashlib
import io
import json
import re
import secrets as _sec
import streamlit as st

import nucleo as N
import nucleo_extra as X
import ui as U

COMISION_PCT_DEFAULT = 10.0  # 10% por venta protegida

_PATRON_CONTACTO = re.compile(
    r"(\+?\d[\d\s\-\(\)]{7,}\d|wa\.me|whatsapp|@|gmail\.com|hotmail\.com|outlook\.com|instagram\.com|facebook\.com|http://|https://)",
    re.IGNORECASE,
)


def contiene_contacto_directo(texto):
    if not texto:
        return False
    return bool(_PATRON_CONTACTO.search(str(texto)))


def _hash_pwd(pwd, salt=None):
    salt = salt or _sec.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", pwd.encode("utf-8"), salt.encode("utf-8"), 120_000).hex()
    return f"{salt}${h}"


def _verificar_pwd(pwd, guardado):
    if "$" not in str(guardado):
        return False
    salt, _ = str(guardado).split("$", 1)
    return _hash_pwd(pwd, salt) == str(guardado)


def subir_archivo_drive(archivo_bytes, nombre_archivo, mime="image/jpeg", subcarpeta="Productos"):
    """Sube imagen o documento a los 500 GB de Google Drive y devuelve URL pública directa."""
    cfg = U.cfg()
    auth = N._auth(cfg)
    drive = auth["drive"]
    raiz_id = cfg.get("google_folder_id") or N._asegurar_carpeta(drive, N.NOMBRE_CARPETA)
    mk_id = N._asegurar_carpeta(drive, "GeriatriaOS_Marketplace", raiz_id)
    sub_id = N._asegurar_carpeta(drive, subcarpeta, mk_id)

    meta = json.dumps({"name": nombre_archivo, "parents": [sub_id]}).encode("utf-8")
    boundary = "===GOS_BOUNDARY_777==="
    cuerpo = (
        f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode("utf-8")
        + meta
        + f"\r\n--{boundary}\r\nContent-Type: {mime}\r\n\r\n".encode("utf-8")
        + archivo_bytes
        + f"\r\n--{boundary}--\r\n".encode("utf-8")
    )
    upload_url = f"https://{".".join(["www", "googleapis", "com"])}/upload/drive/v3/files?uploadType=multipart&fields=id"
    r = N._chk(drive.post(upload_url, headers={"Content-Type": f"multipart/related; boundary={boundary}"}, data=cuerpo))
    fid = r.json()["id"]

    perm_url = f"https://{".".join(["www", "googleapis", "com"])}/drive/v3/files/{fid}/permissions"
    drive.post(perm_url, json={"role": "reader", "type": "anyone"})
    return f"https://{".".join(["drive", "google", "com"])}/thumbnail?id={fid}&sz=w1000"


def optimizar_imagen(uploaded_file, max_px=1080):
    """Comprime fotos pesadas de celular a JPEG ligero manteniendo nitidez."""
    raw = uploaded_file.getvalue()
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        im.thumbnail((max_px, max_px))
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=82, optimize=True)
        return buf.getvalue(), "image/jpeg"
    except Exception:
        return raw, uploaded_file.type or "image/jpeg"


def _leer_sec(clave, default=""):
    v = U.cfg().get(clave)
    if not v:
        try:
            v = st.secrets.get(clave)
        except Exception:
            v = None
    return str(v).strip() if v else default


def cuentas_recaudo():
    neq = _leer_sec("recaudo_nequi", "")
    bco = _leer_sec("recaudo_banco", "")
    intl = _leer_sec("recaudo_internacional", "")
    if not (neq and bco):
        try:
            N.log("SISTEMA_VM", "CHATBOT_ALERTA", "Faltan llaves recaudo_nequi o recaudo_banco en Secrets de VitalMarket.")
        except Exception:
            pass
    return {
        "colombia_nequi": neq or "311 377 5432",
        "colombia_banco": bco or "Cuenta oficial verificada (solicitar en soporte)",
        "internacional": intl or "Canal internacional verificado (solicitar en soporte)",
        "whatsapp_custodia": _leer_sec("whatsapp_plataforma", "573113775432"),
        "comision_pct": float(_leer_sec("marketplace_comision_pct", str(COMISION_PCT_DEFAULT))),
    }


def registrar_vendedor(nombre_tienda, titular, documento, pais, ciudad, correo, whatsapp, cuenta_pago, password, doc_verif_url=""):
    df = N.leer("vendedores")
    if not df.empty and (df["Correo"].str.lower() == correo.strip().lower()).any():
        raise ValueError("Ya existe una cuenta de vendedor con este correo.")
    vid = N.nueva_id("VD")
    verif_estado = "Verificado" if doc_verif_url else "Basico"
    N.agregar("vendedores", {
        "ID": vid,
        "Nombre_Tienda": nombre_tienda.strip(),
        "Titular": titular.strip(),
        "Documento": documento.strip(),
        "Pais": pais.strip() or "Colombia",
        "Ciudad": ciudad.strip(),
        "Correo": correo.strip().lower(),
        "WhatsApp": "".join(c for c in whatsapp if c.isdigit()),
        "Cuenta_Pago": cuenta_pago.strip(),
        "Password_Hash": _hash_pwd(password),
        "Doc_Verif_URL": doc_verif_url,
        "Nivel_Verificacion": verif_estado,
        "Calificacion": "5.0",
        "Ventas_OK": "0",
        "Activo": "SI",
        "Creado": N.fmt_fh(),
    })
    return vid, verif_estado


def autenticar_vendedor(correo, password):
    df = N.leer("vendedores")
    if df.empty:
        return None
    f = df[(df["Correo"].str.lower() == correo.strip().lower()) & (df["Activo"].str.upper() != "NO")]
    if f.empty:
        return None
    row = f.iloc[0].to_dict()
    if _verificar_pwd(password, row.get("Password_Hash", "")):
        return row
    return None


def publicar_producto_vendedor(vendedor_row, nombre, categoria, descripcion, precio, stock, foto_url, cobra_envio=False, costo_envio=0.0):
    if contiene_contacto_directo(nombre) or contiene_contacto_directo(descripcion):
        raise ValueError("Por seguridad y protección de compra no se permiten teléfonos, WhatsApp, correos ni enlaces en la publicación.")
    pid = N.nueva_id("PD")
    destacado = "SI" if vendedor_row.get("Nivel_Verificacion") == "Verificado" else "NO"
    N.agregar("productos", {
        "ID": pid,
        "Vendedor": vendedor_row["Nombre_Tienda"],
        "ID_Vendedor": vendedor_row["ID"],
        "Nombre": nombre.strip(),
        "Categoria": categoria,
        "Descripcion": descripcion.strip(),
        "Pais": vendedor_row.get("Pais", "Colombia"),
        "Ciudad": vendedor_row.get("Ciudad", ""),
        "Precio": float(precio),
        "Stock": int(stock),
        "Foto_URL": foto_url,
        "Cobra_Envio": "SI" if cobra_envio else "NO",
        "Costo_Envio": float(costo_envio),
        "Destacado": destacado,
        "Activo": "SI",
    })
    return pid


def crear_orden_custodia(id_producto, comprador_nombre, comprador_wa, comprador_pais, comprador_ciudad, direccion, cantidad=1):
    pr = N.leer("productos")
    f = pr[pr["ID"] == id_producto]
    if f.empty:
        raise ValueError("Producto no encontrado.")
    p = next(iter(f.to_dict("records")))
    cant = int(cantidad)
    stk = int(N._num(p.get("Stock", 0)))
    if cant > stk:
        raise ValueError(f"Solo quedan {stk} unidades disponibles.")
    envio = N._num(p.get("Costo_Envio", 0)) if str(p.get("Cobra_Envio", "")).upper() == "SI" else 0.0
    subtotal = N._num(p.get("Precio", 0)) * cant
    pct = cuentas_recaudo()["comision_pct"]
    comision = round(subtotal * (pct / 100.0), 2)
    neto_vendedor = round((subtotal - comision) + envio, 2)
    total = round(subtotal + envio, 2)
    oid = N.nueva_id("OR")
    datos_comp = f"{comprador_nombre.strip()} | WA:{comprador_wa.strip()} | {comprador_pais.strip()}, {comprador_ciudad.strip()} | Dir:{direccion.strip()}"
    N.agregar("ordenes", {
        "ID": oid,
        "ID_Producto": id_producto,
        "Vendedor": p.get("Vendedor", ""),
        "ID_Vendedor": p.get("ID_Vendedor", ""),
        "Comprador": datos_comp,
        "Cantidad": cant,
        "Total": total,
        "Comision": comision,
        "Neto_Vendedor": neto_vendedor,
        "Envio": envio,
        "Estado_Pago": "Pendiente comprobante",
        "Comprobante_URL": "",
        "Estado_Envio": "Esperando pago en custodia",
        "Guia": "",
        "Transportadora": "",
        "Fecha_Hora": N.fmt_fh(),
    })
    return oid, total, comision, neto_vendedor


def _asegurar_columnas_hoja(tabla, columnas_req):
    try:
        sh = N._hoja_control()
        ws = sh.worksheet(tabla)
        headers = ws.row_values(1)
        faltan = [c for c in columnas_req if c not in headers]
        if faltan:
            nuevos = headers + faltan
            ws.update("A1", [nuevos])
            N.limpiar_cache()
    except Exception:
        pass


def actualizar_orden_campo(oid, cambios):
    try:
        _asegurar_columnas_hoja("ordenes", ["ID", "ID_Vendedor", "Vendedor", "ID_Producto", "Cantidad", "Total", "Envio", "Comision", "Neto_Vendedor", "Estado_Pago", "Estado_Envio", "Transportadora", "Guia", "Comprobante_URL", "Comprador", "Fecha_Hora"])
        N.actualizar("ordenes", "ID", oid, cambios)
        limpiar_cache_mk()
        return True
    except Exception:
        return False


def buscar_comprobante_orden(oid, url_guardada=""):
    raw = obtener_bytes_drive(url_guardada)
    if raw:
        return raw
    try:
        auth = N._auth(U.cfg())
        drive = auth["drive"]
        h_drv = ".".join(["www", "googleapis", "com"])
        q = f"name contains '{oid}' and trashed = false"
        r = drive.get(f"https://{h_drv}/drive/v3/files", params={"q": q, "fields": "files(id,name)", "pageSize": 5}, timeout=12)
        files = r.json().get("files", [])
        if files:
            return obtener_bytes_drive(f"drive://{next(iter(files))['id']}")
    except Exception:
        pass
    return None


def reportar_producto(id_producto, motivo):
    rid = N.nueva_id("RP")
    N.agregar("reportes_mk", {"ID": rid, "ID_Producto": id_producto, "Motivo": motivo.strip(), "Fecha_Hora": N.fmt_fh()})
    rp = N.leer("reportes_mk")
    if not rp.empty:
        cnt = len(rp[rp["ID_Producto"] == id_producto])
        if cnt >= 3:
            pr = N.leer("productos")
            if not pr.empty and id_producto in pr["ID"].values:
                i = next(iter(pr.index[pr["ID"] == id_producto].tolist()))
                pr.at[i, "Activo"] = "NO"
                N.actualizar("productos", "ID", pid, {"Activo": "NO"})
        limpiar_cache_mk()



_EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


def correo_valido(correo):
    raw = (correo or "").strip()
    if not raw or " " in raw:
        return False
    c = raw.lower()
    if not _EMAIL_RE.match(c):
        return False
    return c.split("@")[-1] not in ("mail.com", "test.com", "example.com", "a.com", "1.com", "correo.com")


def enmascarar_correo(correo):
    if "@" not in str(correo):
        return "***"
    u, dom = str(correo).split("@", 1)
    vis = u[:2] if len(u) > 2 else u[:1]
    return f"{vis}{'*' * max(3, len(u) - len(vis))}@{dom}"


def buscar_cuenta_vendedor(identificador):
    q = (identificador or "").strip().lower()
    if not q:
        return None
    df = N.leer("vendedores")
    if df.empty:
        return None
    for row in df.to_dict("records"):
        if str(row.get("Activo", "SI")).upper() == "NO":
            continue
        if q in (str(row.get("Correo", "")).strip().lower(), str(row.get("Nombre_Tienda", "")).strip().lower(),
                 str(row.get("Documento", "")).strip().lower(), "".join(c for c in str(row.get("WhatsApp", "")) if c.isdigit())):
            return row
    return None


def enviar_codigo_recuperacion(vendedor_row):
    import notificaciones as NT
    codigo = "".join(_sec.choice("0123456789") for _ in range(6))
    st.session_state["mk_otp_data"] = {"id_vendedor": vendedor_row["ID"], "correo": vendedor_row["Correo"], "codigo": codigo}
    cuerpo = f"Hola {vendedor_row.get('Titular', '')},\n\nTu código de recuperación para VitalMarket by Geriatría OS es: {codigo}\n\nSi no solicitaste esto, ignora este correo."
    ok = NT.enviar_correo(U.cfg(), vendedor_row["Correo"], "Código de recuperación · VitalMarket by Geriatría OS", cuerpo)
    return ok, codigo


def restablecer_password_vendedor(id_vendedor, nueva_pwd):
    df = N.leer("vendedores")
    if df.empty or id_vendedor not in df["ID"].values:
        return False
    idx = next(iter(df.index[df["ID"] == id_vendedor].tolist()))
    df.at[idx, "Password_Hash"] = _hash_pwd(nueva_pwd)
    N.actualizar("vendedores", "ID", id_vendedor, {"Password_Hash": _hash_pwd(nueva_pwd)})
    return True


def agregar_comentario_producto(id_producto, autor, texto):
    if contiene_contacto_directo(texto):
        raise ValueError("Por seguridad no se permiten teléfonos, WhatsApp, correos ni enlaces en los comentarios.")
    cid = N.nueva_id("CM")
    N.agregar("comentarios_mk", {"ID": cid, "ID_Producto": id_producto, "Autor": autor.strip()[:60], "Comentario": texto.strip()[:400], "Fecha_Hora": N.fmt_fh()})
    return cid


def obtener_comentarios_producto(id_producto):
    df = N.leer("comentarios_mk")
    if df.empty or "ID_Producto" not in df.columns:
        return []
    return df[df["ID_Producto"] == id_producto].iloc[::-1].to_dict("records")


def sugerencias_busqueda(texto):
    base = {
        "panal": ["Pañales adulto talla L", "Pañales adulto talla M", "Pañales tipo calzón", "Pañales nocturnos", "Toallas húmedas adulto"],
        "silla": ["Silla de ruedas plegable", "Silla de ruedas neurológica", "Silla sanitaria para baño", "Cojín antiescaras"],
        "cama": ["Cama hospitalaria eléctrica", "Colchón antiescaras con motor", "Barandas de seguridad"],
        "suplemento": ["Ensure Advance", "Glucerna líquido", "Proteína modular", "Espesante para líquidos"],
        "tensiometro": ["Tensiómetro digital brazo", "Oxímetro de pulso", "Termómetro infrarrojo", "Glucómetro"],
        "aseo": ["Crema antipañalitis", "Jabón líquido neutro", "Guantes de nitrilo", "Sábanas desechables"],
    }
    q = (texto or "").strip().lower().replace("ñ", "n")
    if not q:
        return ["Pañales adulto", "Silla de ruedas", "Colchón antiescaras", "Ensure Advance", "Tensiómetro digital"]
    res = [item for k, lista in base.items() if (k in q or q in k) for item in lista]
    pr = N.leer("productos")
    if not pr.empty:
        for nom in pr["Nombre"].dropna().unique().tolist():
            if q in nom.lower().replace("ñ", "n") and nom not in res:
                res.append(nom)
    return res[:5]


def formato_cop(valor):
    try:
        v = int(round(float(valor)))
    except Exception:
        v = 0
    return f"$ {v:,} COP".replace(",", ".")


def url_foto_drive(url):
    u = str(url or "").strip()
    if "/d/" in u and "thumbnail" not in u:
        fid = u.split("/d/")[1].split("=")[0].split("/")[0]
        h_d = ".".join(["drive", "google", "com"])
        return f"https://{h_d}/thumbnail?id={fid}&sz=w1000"
    return u


GEOGRAFIA_MONEDA = {
    "Colombia": {
        "edad_minima": 18, "moneda": "COP", "simbolo": "$", "decimales": 0, "sep_miles": ".",
        "regiones": {
            "Bogotá D.C.": ["Bogotá"],
            "Antioquia": ["Medellín", "Envigado", "Itagüí", "Bello", "Rionegro", "Apartadó"],
            "Valle del Cauca": ["Cali", "Palmira", "Buenaventura", "Tuluá", "Cartago"],
            "Atlántico": ["Barranquilla", "Soledad", "Malambo", "Puerto Colombia"],
            "Cundinamarca": ["Soacha", "Chía", "Zipaquirá", "Fusagasugá", "Facatativá", "Mosquera"],
            "Santander": ["Bucaramanga", "Floridablanca", "Girón", "Piedecuesta", "Barrancabermeja"],
            "Bolívar": ["Cartagena", "Magangué", "Turbaco"],
            "Risaralda": ["Pereira", "Dosquebradas", "Santa Rosa de Cabal"],
            "Caldas": ["Manizales", "La Dorada", "Chinchiná"],
            "Quindío": ["Armenia", "Calarcá", "Montenegro"],
            "Tolima": ["Ibagué", "Espinal", "Melgar"],
            "Huila": ["Neiva", "Pitalito", "Garzón"],
            "Norte de Santander": ["Cúcuta", "Ocaña", "Pamplona"],
            "Meta": ["Villavicencio", "Acacías", "Granada"],
            "Nariño": ["Pasto", "Ipiales", "Tumaco"],
            "Cauca": ["Popayán", "Santander de Quilichao"],
            "Magdalena": ["Santa Marta", "Ciénaga"],
            "Cesar": ["Valledupar", "Aguachica"],
            "Córdoba": ["Montería", "Lorica", "Sahagún"],
            "Boyacá": ["Tunja", "Duitama", "Sogamoso"],
        },
    },
    "México": {
        "edad_minima": 18, "moneda": "MXN", "simbolo": "$", "decimales": 2, "sep_miles": ",",
        "regiones": {
            "Ciudad de México": ["CDMX", "Coyoacán", "Polanco", "Iztapalapa"],
            "Jalisco": ["Guadalajara", "Zapopan", "Puerto Vallarta"],
            "Nuevo León": ["Monterrey", "San Pedro Garza García", "Guadalupe"],
            "Puebla": ["Puebla", "Cholula"],
        },
    },
    "Estados Unidos": {
        "edad_minima": 21, "moneda": "USD", "simbolo": "$", "decimales": 2, "sep_miles": ",",
        "regiones": {
            "Florida": ["Miami", "Orlando", "Tampa", "Fort Lauderdale"],
            "Texas": ["Houston", "Dallas", "Austin", "San Antonio"],
            "California": ["Los Ángeles", "San Diego", "San Francisco"],
            "New York": ["New York City", "Brooklyn", "Queens"],
        },
    },
    "España": {
        "edad_minima": 18, "moneda": "EUR", "simbolo": "€", "decimales": 2, "sep_miles": ".",
        "regiones": {
            "Madrid": ["Madrid", "Alcalá de Henares", "Móstoles"],
            "Cataluña": ["Barcelona", "Hospitalet", "Badalona"],
            "Valencia": ["Valencia", "Alicante", "Elche"],
            "Andalucía": ["Sevilla", "Málaga", "Granada"],
        },
    },
    "Ecuador": {
        "edad_minima": 18, "moneda": "USD", "simbolo": "$", "decimales": 2, "sep_miles": ",",
        "regiones": {"Pichincha": ["Quito"], "Guayas": ["Guayaquil"], "Azuay": ["Cuenca"]},
    },
    "Perú": {
        "edad_minima": 18, "moneda": "PEN", "simbolo": "S/", "decimales": 2, "sep_miles": ",",
        "regiones": {"Lima": ["Lima", "Miraflores", "San Isidro"], "Arequipa": ["Arequipa"], "Cusco": ["Cusco"]},
    },
    "Chile": {
        "edad_minima": 18, "moneda": "CLP", "simbolo": "$", "decimales": 0, "sep_miles": ".",
        "regiones": {"Metropolitana": ["Santiago", "Providencia", "Las Condes"], "Valparaíso": ["Viña del Mar", "Valparaíso"]},
    },
}


def formatear_precio_pais(valor, pais="Colombia"):
    info = GEOGRAFIA_MONEDA.get(pais, GEOGRAFIA_MONEDA["Colombia"])
    try:
        num = float(valor)
    except Exception:
        num = 0.0
    if info["decimales"] == 0:
        ent = f"{int(round(num)):,}".replace(",", info["sep_miles"])
        return f"{info['simbolo']} {ent} {info['moneda']}"
    s = f"{num:,.2f}"
    if info["sep_miles"] == ".":
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{info['simbolo']} {s} {info['moneda']}"


def _extraer_file_id(url):
    m = re.search(r"(?:id=|/d/)([a-zA-Z0-9_-]{15,})", str(url or ""))
    return m.group(1) if m else ""


@st.cache_data(ttl=3600, show_spinner=False)
def obtener_bytes_drive(url):
    u = str(url or "").strip()
    if not u:
        return None
    fid = _extraer_file_id(u)
    if not fid:
        return None
    try:
        auth = N._auth(U.cfg())
        drive = auth["drive"]
        h_drv = ".".join(["www", "googleapis", "com"])
        r = drive.get(f"https://{h_drv}/drive/v3/files/{fid}?alt=media", timeout=15)
        if r.status_code == 200 and r.content:
            return r.content
    except Exception:
        pass
    return None


@st.cache_data(ttl=3600, show_spinner=False)
def obtener_data_uri_drive(url):
    import base64
    raw = obtener_bytes_drive(url)
    if raw:
        return "data:image/jpeg;base64," + base64.b64encode(raw).decode("utf-8")
    return str(url or "").strip()


BANCOS_POR_PAIS = {
    "Colombia": [
        {"id": "Nequi", "icon": "🟣", "nombre": "Nequi", "color": "#DA0081", "placeholder": "Número de celular Nequi (10 dígitos)"},
        {"id": "Bancolombia", "icon": "🟡", "nombre": "Bancolombia", "color": "#FDDA24", "placeholder": "Número de cuenta Ahorros / Corriente"},
        {"id": "Daviplata", "icon": "🔴", "nombre": "Daviplata", "color": "#ED1C27", "placeholder": "Número de celular Daviplata"},
        {"id": "Banco de Bogotá", "icon": "🔵", "nombre": "Banco de Bogotá", "color": "#004481", "placeholder": "Número de cuenta bancaria"},
        {"id": "Nu Colombia", "icon": "🟪", "nombre": "Nu Colombia", "color": "#820AD1", "placeholder": "Número de cuenta Nu / Llave Bre-B"},
    ],
    "México": [
        {"id": "BBVA México", "icon": "🔵", "nombre": "BBVA México", "color": "#004481", "placeholder": "CLABE interbancaria (18 dígitos)"},
        {"id": "Nu México", "icon": "🟪", "nombre": "Nu México", "color": "#820AD1", "placeholder": "CLABE o tarjeta Nu"},
        {"id": "MercadoPago", "icon": "🩵", "nombre": "MercadoPago", "color": "#009EE3", "placeholder": "CLABE / Alias MercadoPago"},
    ],
    "Estados Unidos": [
        {"id": "Zelle", "icon": "🟪", "nombre": "Zelle", "color": "#6D1ED4", "placeholder": "Email o teléfono registrado en Zelle"},
        {"id": "PayPal", "icon": "🔵", "nombre": "PayPal", "color": "#003087", "placeholder": "Correo electrónico de PayPal"},
        {"id": "ACH Bank", "icon": "🏦", "nombre": "Bank Transfer", "color": "#0F172A", "placeholder": "Routing + Account Number"},
    ],
    "España": [
        {"id": "Bizum", "icon": "🩵", "nombre": "Bizum", "color": "#05C3DD", "placeholder": "Teléfono móvil Bizum"},
        {"id": "Santander", "icon": "🔴", "nombre": "Santander", "color": "#EC0000", "placeholder": "IBAN ES..."},
        {"id": "BBVA", "icon": "🔵", "nombre": "BBVA", "color": "#004481", "placeholder": "IBAN ES..."},
    ],
}


def bancos_de_pais(pais):
    return BANCOS_POR_PAIS.get(pais, [
        {"id": "PayPal", "icon": "🔵", "nombre": "PayPal", "color": "#003087", "placeholder": "Correo de PayPal"},
        {"id": "Transferencia", "icon": "🏦", "nombre": "Transferencia Bancaria", "color": "#0F172A", "placeholder": "Cuenta / IBAN / SWIFT"},
    ])


def eliminar_producto_vendedor(pid, vend_row):
    pr = N.leer("productos")
    if pr.empty or pid not in pr["ID"].values:
        return False
    idx = next(iter(pr.index[pr["ID"] == pid].tolist()))
    row = pr.loc[idx]
    if str(row.get("ID_Vendedor", "")) == str(vend_row.get("ID", "")) or str(row.get("Vendedor", "")) == str(vend_row.get("Nombre_Tienda", "")):
        pr.at[idx, "Activo"] = "NO"
        N.actualizar("productos", "ID", pid, {"Activo": "NO"})
        limpiar_cache_mk()
        return True
    return False


TYC_VITALMARKET = """
**CONTRATO DE USO, INTERMEDIACIÓN TECNOLÓGICA Y EXENCIÓN DE RESPONSABILIDAD — VITALMARKET (BY GERIATRÍA OS)**

1. **Naturaleza de Intermediario Tecnológico (Sin Responsabilidad Directa):** VitalMarket y Geriatría OS operan exclusivamente como una plataforma digital de publicación y contacto entre terceros vendedores independientes y compradores. **VitalMarket NO fabrica, almacena, inspecciona, garantiza ni comercializa directamente los productos o servicios publicados**, por lo cual **NO asume responsabilidad legal, civil, comercial, sanitaria ni patrimonial** por calidad, idoneidad, vencimiento, garantías, entregas o eventuales estafas cometidas por terceros usuarios.
2. **Diligencia y Verificación:** Aunque la plataforma ofrece insignias de validación documental y custodia temporal preventiva, cada comprador y vendedor actúa bajo su propia cuenta y riesgo y asume plena responsabilidad legal sobre la veracidad de su identidad, origen lícito de fondos y cumplimiento normativo (Ley 1480 de 2011 - Estatuto del Consumidor).
3. **Prohibición de Evasión y Fraude:** Queda prohibido publicar datos de contacto directo para evadir la plataforma, ofrecer insumos médicos adulterados, sin registro sanitario INVIMA (cuando aplique) o falsificar comprobantes de pago. Cualquier intento de fraude faculta la suspensión inmediata de la cuenta y el reporte ante autoridades competentes.
4. **Tratamiento de Datos Personales y Firma Electrónica (Ley 1581 de 2012 y Ley 527 de 1999):** El titular autoriza el tratamiento de sus datos para operar su cuenta, validar identidad y gestionar órdenes, aceptando que su firma digital con sello criptográfico SHA-256 tiene plena validez jurídica y probatoria.
"""


def generar_firma_tyc(nombre, documento, correo):
    fh = N.fmt_fh()
    base = f"{nombre.strip()}|{documento.strip()}|{correo.strip().lower()}|{fh}|VITALMARKET-TYC-V1"
    h = hashlib.sha256(base.encode("utf-8")).hexdigest()[:24].upper()
    return f"FIRMA-SHA256:{h} ({fh})"


from datetime import date as _date

TRANSPORTADORAS_RASTREO = {
    "Servientrega": "https://servientrega.com",
    "Interrapidísimo": "https://interrapidisimo.com",
    "Coordinadora": "https://coordinadora.com",
    "Envía": "https://envia.co",
    "TCC": "https://tcc.com.co",
    "DHL Express": "https://dhl.com",
    "FedEx": "https://fedex.com",
    "Estafeta (México)": "https://estafeta.com",
    "USPS / UPS (USA)": "https://ups.com",
    "Correos (España)": "https://correos.es",
    "Otra transportadora": "",
}


def validar_mayoria_edad(fecha_nac, pais="Colombia"):
    min_edad = int(GEOGRAFIA_MONEDA.get(pais, {}).get("edad_minima", 18))
    hoy = _date.today()
    edad = hoy.year - fecha_nac.year - ((hoy.month, hoy.day) < (fecha_nac.month, fecha_nac.day))
    return edad >= min_edad, edad, min_edad


def resumen_factura_liquidacion(orden_row, pais="Colombia"):
    tot = N._num(orden_row.get("Total", 0))
    env = N._num(orden_row.get("Envio", 0))
    com = N._num(orden_row.get("Comision", 0))
    neto = N._num(orden_row.get("Neto_Vendedor", 0))
    sub = max(0.0, tot - env)
    return {
        "orden": orden_row.get("ID", ""),
        "vendedor": orden_row.get("Vendedor", ""),
        "subtotal": formatear_precio_pais(sub, pais),
        "envio": formatear_precio_pais(env, pais),
        "total_cobrado": formatear_precio_pais(tot, pais),
        "comision": formatear_precio_pais(com, pais),
        "neto_pagado": formatear_precio_pais(neto, pais),
    }


@st.cache_data(ttl=25, show_spinner=False)
def leer_tabla_cache(tabla):
    return N.leer(tabla)


def limpiar_cache_mk():
    leer_tabla_cache.clear()


def generar_factura_cliente_pdf(orden_row, producto_nombre="Producto VitalMarket", pais="Colombia"):
    from io import BytesIO
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    w, h = letter
    c.setFillColorRGB(0.88, 0.11, 0.28)
    c.rect(0, h - 85, w, 85, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(42, h - 42, "VitalMarket · Comprobante y Factura de Compra")
    c.setFont("Helvetica", 10)
    c.drawString(42, h - 62, "Powered by Geriatria OS · Compra Protegida en Custodia")

    c.setFillColorRGB(0.1, 0.1, 0.12)
    y = h - 125
    c.setFont("Helvetica-Bold", 12)
    c.drawString(42, y, f"Orden N°: {orden_row.get('ID', '')}")
    c.setFont("Helvetica", 10)
    c.drawString(340, y, f"Fecha: {orden_row.get('Fecha_Hora', '')}")
    y -= 28
    c.drawString(42, y, f"Tienda / Vendedor: {orden_row.get('Vendedor', '')}")
    y -= 18
    c.drawString(42, y, f"Comprador y entrega: {str(orden_row.get('Comprador', ''))[:85]}")
    y -= 18
    c.drawString(42, y, f"Estado del pago: {orden_row.get('Estado_Pago', '')}")
    y -= 18
    c.drawString(42, y, f"Estado del envio: {orden_row.get('Estado_Envio', '')}  |  Guia: {orden_row.get('Transportadora', '')} {orden_row.get('Guia', '')}")

    y -= 35
    c.setFillColorRGB(0.95, 0.95, 0.97)
    c.rect(42, y - 6, w - 84, 24, fill=1, stroke=0)
    c.setFillColorRGB(0.1, 0.1, 0.12)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, y + 2, "Detalle del articulo")
    c.drawString(330, y + 2, "Cantidad")
    c.drawString(440, y + 2, "Valor")

    y -= 28
    c.setFont("Helvetica", 10)
    tot = N._num(orden_row.get("Total", 0))
    env = N._num(orden_row.get("Envio", 0))
    sub = max(0.0, tot - env)
    c.drawString(50, y, str(producto_nombre)[:45])
    c.drawString(345, y, str(orden_row.get("Cantidad", 1)))
    c.drawString(440, y, formatear_precio_pais(sub, pais))

    y -= 22
    c.drawString(50, y, "Costo de envio")
    c.drawString(440, y, formatear_precio_pais(env, pais))

    y -= 30
    c.setFont("Helvetica-Bold", 13)
    c.drawString(310, y, "TOTAL PAGADO:")
    c.drawString(440, y, formatear_precio_pais(tot, pais))

    y -= 55
    c.setFont("Helvetica-Oblique", 8.5)
    c.setFillColorRGB(0.4, 0.4, 0.45)
    c.drawString(42, y, "Documento generado automaticamente por VitalMarket (by Geriatria OS). Custodia protegida hasta la entrega.")
    c.showPage()
    c.save()
    return buf.getvalue()


MESES_ES = {1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril", 5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto", 9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"}


def enriquecer_fechas_df(df):
    from datetime import datetime as _dtm
    if df.empty or "Fecha_Hora" not in df.columns:
        return df
    out = df.copy()
    anios, meses, semanas, dias = [], [], [], []
    for raw in out["Fecha_Hora"].astype(str):
        dt = None
        for fmt in ("%d/%m/%Y %H:%M", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                dt = _dtm.strptime(raw.strip()[:16], fmt)
                break
            except Exception:
                pass
        if not dt:
            dt = _dtm.now()
        anios.append(str(dt.year))
        meses.append(f"{dt.month:02d} - {MESES_ES.get(dt.month, '')} {dt.year}")
        sem = (dt.day - 1) // 7 + 1
        semanas.append(f"Semana {sem} ({MESES_ES.get(dt.month, '')[:3]})")
        dias.append(dt.strftime("%d/%m/%Y"))
    out["_Anio"], out["_Mes"], out["_Semana"], out["_Dia"] = anios, meses, semanas, dias
    return out


def generar_factura_liquidacion_vendedor_pdf(orden_row, vendedor_row=None, pais="Colombia"):
    from io import BytesIO
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    w, h = letter
    c.setFillColorRGB(0.09, 0.13, 0.24)
    c.rect(0, h - 102, w, 102, fill=1, stroke=0)
    c.setFillColorRGB(0.98, 0.22, 0.36)
    c.rect(0, h - 107, w, 5, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(45, h - 44, "VITALMARKET · GERIATRÍA OS")
    c.setFont("Helvetica-Bold", 11)
    c.drawString(45, h - 66, "COMPROBANTE OFICIAL DE LIQUIDACIÓN Y TRANSFERENCIA")
    c.setFont("Helvetica", 9)
    c.drawString(45, h - 84, "Plataforma Tecnológica de Intermediación · Soporte: geriatriaos0@gmail.com")

    y = h - 140
    c.setFillColorRGB(0.12, 0.14, 0.18)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(45, y, f"ORDEN N°: {orden_row.get('ID', '')}")
    c.setFont("Helvetica", 10)
    c.drawString(355, y, f"Emisión: {N.fmt_fh()}")
    y -= 26
    c.setFont("Helvetica-Bold", 10)
    c.drawString(45, y, "Comercio / Vendedor:")
    c.setFont("Helvetica", 10)
    c.drawString(215, y, str(orden_row.get("Vendedor", "")))
    cta_dest = next(iter(str((vendedor_row or {}).get("Cuenta_Pago", "Cuenta registrada en VitalMarket")).split("|"))).strip()
    y -= 20
    c.setFont("Helvetica-Bold", 10)
    c.drawString(45, y, "Cuenta destino:")
    c.setFont("Helvetica", 10)
    c.drawString(215, y, cta_dest)
    y -= 20
    c.setFont("Helvetica-Bold", 10)
    c.drawString(45, y, "Estado:")
    c.setFillColorRGB(0.02, 0.58, 0.41)
    c.drawString(215, y, str(orden_row.get("Estado_Pago", "LIQUIDADO AL VENDEDOR")).upper())

    y -= 40
    c.setFillColorRGB(0.94, 0.96, 0.98)
    c.rect(45, y - 8, w - 90, 26, fill=1, stroke=0)
    c.setFillColorRGB(0.09, 0.13, 0.24)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(58, y + 1, "CONCEPTO FINANCIERO")
    c.drawRightString(w - 58, y + 1, "VALOR")

    tot = N._num(orden_row.get("Total", 0))
    com = N._num(orden_row.get("Comision", 0))
    neto = N._num(orden_row.get("Neto_Vendedor", 0))
    y -= 30
    c.setFont("Helvetica", 10.5)
    c.setFillColorRGB(0.15, 0.15, 0.18)
    c.drawString(58, y, "Valor total pagado por el comprador en custodia")
    c.drawRightString(w - 58, y, formatear_precio_pais(tot, pais))
    y -= 25
    c.setFillColorRGB(0.75, 0.12, 0.24)
    c.drawString(58, y, "Descuento por comisión de intermediación VitalMarket")
    c.drawRightString(w - 58, y, f"- {formatear_precio_pais(com, pais)}")

    y -= 42
    c.setFillColorRGB(0.92, 0.99, 0.95)
    c.rect(45, y - 10, w - 90, 34, fill=1, stroke=1)
    c.setFillColorRGB(0.02, 0.48, 0.34)
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(58, y + 3, "TOTAL NETO ENTREGADO AL VENDEDOR:")
    c.drawRightString(w - 58, y + 3, formatear_precio_pais(neto, pais))

    y -= 60
    sello = hashlib.sha256(f"{orden_row.get('ID','')}|{neto}|{com}".encode()).hexdigest()[:20].upper()
    c.setFillColorRGB(0.35, 0.38, 0.44)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(45, y, f"Sello digital de auditoría: VM-LIQ-{sello}")
    c.showPage()
    c.save()
    return buf.getvalue()
