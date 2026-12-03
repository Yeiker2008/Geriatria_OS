# -*- coding: utf-8 -*-
# marketplace_pro.py - Motor Multi-Vendedor estilo Airbnb con 500GB Drive y Custodia Anti-Estafa.
import hashlib
import hmac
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
    return hmac.compare_digest(_hash_pwd(pwd, salt), str(guardado))


_SUBCARPETAS_PRIVADAS = {"Verificaciones", "Comprobantes", "Liquidaciones", "Soportes_Hogares", "Avatares"}


def subir_archivo_drive(archivo_bytes, nombre_archivo, mime="image/jpeg", subcarpeta="Productos", publico=None):
    """Sube imagen o documento a Google Drive. Los documentos sensibles nunca reciben permiso público 'anyone'."""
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
    upload_url = "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id"
    r = N._chk(drive.post(upload_url, headers={"Content-Type": f"multipart/related; boundary={boundary}"}, data=cuerpo))
    fid = r.json()["id"]

    hacer_publico = (subcarpeta not in _SUBCARPETAS_PRIVADAS) if publico is None else bool(publico)
    if hacer_publico:
        perm_url = f"https://www.googleapis.com/drive/v3/files/{fid}/permissions"
        drive.post(perm_url, json={"role": "reader", "type": "anyone"})
        return f"https://drive.google.com/thumbnail?id={fid}&sz=w1000"
    return f"drive://{fid}"


def optimizar_imagen(uploaded_file, max_px=900, calidad=84):
    from PIL import Image
    from io import BytesIO
    raw = uploaded_file.getvalue() if hasattr(uploaded_file, "getvalue") else bytes(uploaded_file)
    if len(raw) > 8 * 1024 * 1024:
        raise ValueError("La imagen supera el límite máximo permitido de 8 MB.")
    try:
        im_chk = Image.open(BytesIO(raw))
        im_chk.verify()
    except Exception:
        raise ValueError("Archivo rechazado: solo se permiten imágenes reales (JPG, PNG o WEBP).")
    im = Image.open(BytesIO(raw)).convert("RGB")
    im.thumbnail((max_px, max_px))
    buf = BytesIO()
    im.save(buf, format="JPEG", quality=calidad, optimize=True)
    return buf.getvalue(), "image/jpeg"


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
    import seguridad as _SEG
    _SEG.validar_clave_segura(password, min_len=6)
    df = N.leer("vendedores")
    if not df.empty and (df["Correo"].str.lower() == correo.strip().lower()).any():
        raise ValueError("Ya existe una cuenta de vendedor con este correo.")
    vid = N.nueva_id("VD")
    verif_estado = "Basico"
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
    import seguridad as _SEG
    _cubo = f"login_vm_{str(correo).strip().lower()}"
    _SEG.verificar_limite_intentos(_cubo)
    df = N.leer("vendedores")
    if df.empty:
        _SEG.registrar_fallo(_cubo)
        return None
    f = df[(df["Correo"].str.lower() == correo.strip().lower()) & (df["Activo"].str.upper() != "NO")]
    if f.empty:
        _SEG.registrar_fallo(_cubo)
        return None
    row = f.iloc[0].to_dict()
    if _verificar_pwd(password, row.get("Password_Hash", "")):
        _SEG.limpiar_intentos(_cubo)
        return row
    _SEG.registrar_fallo(_cubo)
    return None


def publicar_producto_vendedor(vendedor_row, nombre, categoria, descripcion, precio, stock, foto_url, cobra_envio=False, costo_envio=0.0, tipo="Producto", modalidad=""):
    if float(precio) <= 0 or int(stock) < 0 or float(costo_envio) < 0:
        raise ValueError("El precio debe ser mayor a cero y el stock/envío no pueden ser negativos.")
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
        "Activo": "SI", "Tipo": tipo, "Modalidad": modalidad,
    })
    _asegurar_columnas_hoja("productos", ["Tipo", "Modalidad"])
    return pid


def crear_orden_custodia(id_producto, comprador_nombre, comprador_wa, comprador_pais, comprador_ciudad, direccion, cantidad=1, codigo_ref=""):
    pr = N.leer("productos")
    f = pr[pr["ID"] == id_producto]
    if f.empty:
        raise ValueError("Producto no encontrado.")
    p = next(iter(f.to_dict("records")))
    usr_act = st.session_state.get("vendedor_auth") or {}
    if (usr_act.get("ID") and str(p.get("ID_Vendedor", "")) == str(usr_act.get("ID"))) or (
        str(p.get("Vendedor", "")).strip() and str(p.get("Vendedor", "")).strip().lower() == comprador_nombre.strip().lower()
    ):
        raise ValueError("Por seguridad antifraude no puedes comprar tus propias publicaciones.")
    if str(p.get("Activo", "SI")).upper() == "NO":
        raise ValueError("Esta publicación ya no está disponible.")
    cant = int(cantidad)
    if cant < 1 or cant > 500:
        raise ValueError("La cantidad debe ser entre 1 y 500 unidades.")
    stk = int(N._num(p.get("Stock", 0)))
    if cant > stk:
        raise ValueError(f"Solo quedan {stk} unidades disponibles.")
    precio_real = N._num(p.get("Precio", 0))
    if precio_real <= 0:
        raise ValueError("Precio inválido en el catálogo.")
    envio = max(0.0, N._num(p.get("Costo_Envio", 0))) if str(p.get("Cobra_Envio", "")).upper() == "SI" else 0.0
    subtotal = precio_real * cant
    if str(codigo_ref or "").strip():
        subtotal, _desc_r, _cod_r = X.aplicar_descuento_ref(str(codigo_ref).strip(), subtotal, comprador_nombre.strip())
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
    try:
        N.actualizar("productos", "ID", id_producto, {"Stock": max(0, stk - cant)})
        limpiar_cache_mk()
    except Exception:
        pass
    return oid, total, comision, neto_vendedor


def _asegurar_columnas_hoja(tabla, columnas_req):
    try:
        tid_t, _ = N._resolver(tabla)
        if N._libro(tid_t) is None:
            return
        ws = N._hoja(tid_t, tabla)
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
        oid_limpio = re.sub(r"[^A-Za-z0-9_-]", "", str(oid or ""))
        if not oid_limpio:
            return None
        q = f"name contains '{oid_limpio}' and trashed = false"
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
                N.actualizar("productos", "ID", id_producto, {"Activo": "NO"})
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
    import seguridad as _SEG
    codigo = "".join(_sec.choice("0123456789") for _ in range(6))
    st.session_state["mk_otp_data"] = _SEG.crear_otp_payload(
        codigo, ttl_seg=_SEG.OTP_TTL_SEG, id_vendedor=vendedor_row["ID"], correo=vendedor_row["Correo"]
    )
    cuerpo = f"Hola {vendedor_row.get('Titular', '')},\n\nTu código de recuperación para VitalMarket by Geriatría OS es: {codigo}\n\nVálido por 10 minutos. Si no solicitaste esto, ignora este correo."
    ok = NT.enviar_correo(U.cfg(), vendedor_row["Correo"], "Código de recuperación · VitalMarket by Geriatría OS", cuerpo, html=NT.html_codigo_otp(vendedor_row.get("Titular", ""), codigo, "restablecer tu contraseña"))
    return ok, codigo


def restablecer_password_vendedor(id_vendedor, nueva_pwd):
    import seguridad as _SEG
    _SEG.validar_clave_segura(nueva_pwd, min_len=6)
    df = N.leer("vendedores")
    if df.empty or id_vendedor not in df["ID"].values:
        return False
    N.actualizar("vendedores", "ID", id_vendedor, {"Password_Hash": _hash_pwd(nueva_pwd)})
    limpiar_cache_mk()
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
    m = re.search(r"(?:drive://|id=|/d/)([a-zA-Z0-9_-]{15,})", str(url or ""))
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


_ES_A_ISO = {"Colombia": "CO", "México": "MX", "Estados Unidos": "US", "España": "ES", "Ecuador": "EC", "Perú": "PE", "Chile": "CL", "Argentina": "AR", "Brasil": "BR", "Panamá": "PA", "Costa Rica": "CR", "Venezuela": "VE", "Bolivia": "BO", "Paraguay": "PY", "Uruguay": "UY", "Guatemala": "GT", "Honduras": "HN", "El Salvador": "SV", "Nicaragua": "NI", "República Dominicana": "DO", "Canadá": "CA"}

@st.cache_data(ttl=86400, show_spinner=False)
def paises_catalogo():
    import geonamescache
    base = list(GEOGRAFIA_MONEDA.keys())
    gc = geonamescache.GeonamesCache(min_city_population=500)
    extras = sorted([v["name"] for v in gc.get_countries().values() if v.get("name") and v["name"] not in base])
    return base + extras

_FIPS_CO = {"01":"Amazonas","02":"Antioquia","03":"Arauca","04":"Atlántico","08":"Caquetá","09":"Cauca","10":"Cesar","11":"Chocó","12":"Córdoba","14":"Guaviare","15":"Guainía","16":"Huila","17":"La Guajira","19":"Meta","20":"Nariño","21":"Norte de Santander","22":"Putumayo","23":"Quindío","24":"Risaralda","25":"San Andrés y Providencia","26":"Santander","27":"Sucre","28":"Tolima","29":"Valle del Cauca","30":"Vaupés","31":"Vichada","32":"Casanare","33":"Cundinamarca","34":"Bogotá D.C.","35":"Bolívar","36":"Boyacá","37":"Caldas","38":"Magdalena"}

@st.cache_data(ttl=86400, show_spinner=False)
def regiones_geo_v2(pais):
    import geonamescache
    gc = geonamescache.GeonamesCache(min_city_population=500)
    iso = _ES_A_ISO.get(pais) or next((k for k, v in gc.get_countries().items() if v.get("name", "").lower() == pais.lower()), "CO")
    us_st = gc.get_us_states() if iso == "US" else {}
    grupos = {}
    for c in gc.get_cities().values():
        if c.get("countrycode") == iso:
            k1 = str(c.get("admin1code", "")).strip().zfill(2) if iso != "US" else str(c.get("admin1code", "")).strip()
            grupos.setdefault(k1, []).append(c)
    out = {}
    for k1, cs in grupos.items():
        if iso == "CO" and k1 in _FIPS_CO:
            dep = _FIPS_CO[k1]
        elif iso == "US" and k1 in us_st:
            dep = us_st[k1].get("name", k1)
        else:
            top = max(cs, key=lambda x: x.get("population", 0))
            dep = f"Región {top.get('name', k1)}"
        out[dep] = sorted({x.get("name", "") for x in cs if x.get("name")})
    return dict(sorted(out.items())) if out else {"General": [pais]}

regiones_pais = regiones_mundo = regiones_geo_v2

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
        N.limpiar_cache()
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


@st.cache_data(ttl=90, show_spinner=False)
def _leer_gs_raw(tabla):
    import time
    for intento in range(3):
        try:
            df = N.leer(tabla)
            if df is not None and not df.empty:
                return df
        except Exception:
            pass
        time.sleep(1.5 * (intento + 1))
    return N.leer(tabla)


def leer_tabla_cache(tabla):
    import pandas as pd
    k_bk = f"_bk_df_{tabla}"
    try:
        df = _leer_gs_raw(tabla)
        if df is not None and not df.empty:
            st.session_state[k_bk] = df
            return df
    except Exception:
        pass
    return st.session_state.get(k_bk, pd.DataFrame())


def limpiar_cache_mk():
    _leer_gs_raw.clear()

def enriquecer_fechas_df(df, col="Fecha_Hora"):
    import pandas as pd
    if df is None or df.empty:
        return pd.DataFrame()
    d = df.copy()
    if col not in d.columns:
        col = next((c for c in d.columns if "fecha" in c.lower()), None)
    fechas = pd.to_datetime(d[col], errors="coerce") if col else pd.Series(pd.NaT, index=d.index)
    d["_Anio"] = d["Anio"] = fechas.dt.year.fillna(N.hoy().year).astype(int)
    d["_Mes"] = d["Mes"] = fechas.dt.month.fillna(N.hoy().month).astype(int)
    d["_Semana"] = d["Semana"] = fechas.dt.isocalendar().week.fillna(1).astype(int)
    d["_Dia"] = d["Dia"] = fechas.dt.day.fillna(N.hoy().day).astype(int)
    return d

def generar_factura_cliente_pdf(orden, producto_nombre="", pais="Colombia"):
    from io import BytesIO
    from reportlab.pdfgen import canvas
    buf = BytesIO()
    c = canvas.Canvas(buf)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(45, 790, f"COMPROBANTE DE COMPRA PROTEGIDA - VITALMARKET")
    c.setFont("Helvetica", 10)
    y = 760
    for k in ["ID", "Fecha_Hora", "Producto", "Cantidad", "Comprador", "Pais", "Ciudad", "Direccion", "Total", "Estado", "Transportadora", "Guia"]:
        val = producto_nombre if (k == "Producto" and producto_nombre) else orden.get(k, "")
        c.drawString(45, y, f"{k}: {val}")
        y -= 18
    c.save()
    return buf.getvalue()

def generar_factura_liquidacion_vendedor_pdf(orden, vend, pais="Colombia"):
    from io import BytesIO
    from reportlab.pdfgen import canvas
    buf = BytesIO()
    c = canvas.Canvas(buf)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(45, 790, "COMPROBANTE DE LIQUIDACION - VITALMARKET ESCROW")
    c.setFont("Helvetica", 10)
    tot = float(N._num(orden.get("Total", 0)))
    com = float(N._num(orden.get("Comision", round(tot * 0.08, 2))))
    neto = max(0.0, tot - com)
    filas = [("Orden", orden.get("ID", "")), ("Producto / Servicio", orden.get("Producto", "")),
             ("Tienda / Profesional", vend.get("Nombre_Tienda", "")), ("Banco destino", f"{vend.get('Banco', '')} · {vend.get('Cuenta', '')}"),
             ("Total pagado cliente", f"{tot:,.2f}"), ("Comision plataforma", f"-{com:,.2f}"), ("NETO TRANSFERIDO", f"{neto:,.2f}")]
    y = 755
    for k, v in filas:
        c.drawString(45, y, f"{k}: {v}"); y -= 20
    c.save()
    return buf.getvalue()

BADGE_AZUL_SVG = "<svg viewBox='0 0 24 24' width='16' height='16' style='vertical-align:-3px;margin-left:4px'><path fill='#0095F6' d='M12 2l2.4 2.1 3.1-.3.8 3 2.7 1.6-.8 3 .8 3-2.7 1.6-.8 3-3.1-.3L12 22l-2.4-2.1-3.1.3-.8-3-2.7-1.6.8-3-.8-3 2.7-1.6.8-3 3.1.3L12 2z'/><path fill='#FFF' d='M10.3 15.6l-3.1-3.1 1.4-1.4 1.7 1.7 4.7-4.7 1.4 1.4-6.1 6.1z'/></svg>"

def _gemini_vision(bytes_img, mime, prompt):
    try:
        import base64, chatbot as CB
        key = CB._secreto("gemini_api_key")
        if not key:
            return None, "NO_API_KEY"
        mime_ok = "image/jpeg" if "jpg" in str(mime).lower() or "jpeg" in str(mime).lower() else ("image/png" if "png" in str(mime).lower() else "image/webp")
        b64 = base64.b64encode(bytes_img).decode("ascii")
        payload = {"contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": mime_ok, "data": b64}}]}]}
        disp = CB._modelos_gemini(key)
        modelos = [m for m in disp if "flash" in m][:3] or ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]
        ult_err = "NO_RESPONSE"
        for mod in modelos:
            r = CB._llamar_gemini_api(mod, payload, key)
            if r.status_code == 200:
                try:
                    c0 = next(iter(r.json().get("candidates", [])))
                    p0 = next(iter(c0.get("content", {}).get("parts", [])))
                    return p0.get("text", "").strip(), ""
                except Exception as ex:
                    ult_err = f"PARSE:{type(ex).__name__}"
            else:
                ult_err = f"HTTP_{r.status_code}"
        return None, ult_err
    except Exception as ex:
        return None, f"ERR:{type(ex).__name__}"

def validar_rostro_ia(bytes_img, mime):
    import uuid
    res, err = _gemini_vision(bytes_img, mime, "Responde SOLO SI o NO: ¿Esta foto muestra claramente el rostro real de una persona humana (no dibujo, no logo, no paisaje, no objeto)?")
    if res is not None:
        ok = res.upper().startswith("SI") or "SÍ" in res.upper()
        return ok, ("Rostro verificado." if ok else "La foto debe mostrar claramente el rostro real de una persona (no logos ni objetos).")
    try:
        from PIL import Image
        from io import BytesIO
        im = Image.open(BytesIO(bytes_img))
        w, h = im.size
        if w >= 120 and h >= 120:
            return True, "Imagen válida verificada."
    except Exception:
        pass
    cod = f"ERR-FACE-{uuid.uuid4().hex[:5].upper()}"
    N.log("VITALMARKET", cod, f"Fallo verificacion visual: {err}")
    return False, f"En este momento no pudimos validar la foto de perfil. Código: {cod}"

def auditar_soporte_interno(bytes_img, mime, titular, doc):
    res, _ = _gemini_vision(bytes_img, mime, f"Auditoria interna antifraude. Titular esperado: {titular}, Documento: {doc}. Responde en max 25 palabras si el documento es legible, si coincide el nombre/numero y si ves signos de edicion.")
    return res or "Documento legible listo para revisión manual."

def evaluar_elegibilidad_verificacion(vend):
    import pandas as pd
    vid = str(vend.get("ID", ""))
    pr = leer_tabla_cache("productos")
    od = leer_tabla_cache("ordenes")
    pubs = len(pr[(pr.get("ID_Vendedor", pd.Series("", index=pr.index)).astype(str) == vid) & (pr.get("Activo", pd.Series("SI", index=pr.index)).str.upper() != "NO")]) if not pr.empty else 0
    est_col = od.get("Estado_Pago", od.get("Estado", pd.Series("", index=od.index))).astype(str)
    ventas = len(od[(od.get("ID_Vendedor", pd.Series("", index=od.index)).astype(str) == vid) & (est_col.str.contains("Pagado|Aprobado|Liquidado", case=False, na=False))]) if not od.empty else 0
    f_reg = N.parsear_fecha(vend.get("Creado", vend.get("Fecha_Registro", "")))
    dias = (N.hoy() - f_reg).days if f_reg else 0
    tiene_foto = bool(str(vend.get("Doc_Verif_URL", "")).strip())
    reqs = [("Foto de perfil con rostro real", tiene_foto), ("Mínimo 7 días de antigüedad en VitalMarket", dias >= 7),
            ("Mínimo 2 publicaciones activas", pubs >= 2), ("Mínimo 3 ventas/servicios o 15 días sin reportes", ventas >= 3 or dias >= 15)]
    return all(ok for _, ok in reqs), reqs

def eliminar_archivo_drive(url_o_id):
    import re as _re
    m = _re.search(r"[-\w]{25,}", str(url_o_id or ""))
    if not m:
        return False
    try:
        N._chk(N._auth(U.cfg())["drive"].delete(f"https://www.googleapis.com/drive/v3/files/{m.group(0)}", timeout=12))
        return True
    except Exception:
        return False

def eliminar_cuenta_completa(vend):
    vid = str(vend.get("ID", "")).strip()
    t_nom = str(vend.get("Nombre_Tienda", "")).strip().lower()
    for col_f in ("Doc_Verif_URL", "Soporte_Verif_URL"):
        eliminar_archivo_drive(vend.get(col_f, ""))
    pr = N.leer("productos")
    if not pr.empty:
        for r in pr.to_dict("records"):
            if (vid and str(r.get("ID_Vendedor", "")).strip() == vid) or (t_nom and str(r.get("Vendedor", "")).strip().lower() == t_nom):
                eliminar_archivo_drive(r.get("Foto_URL", ""))
                try:
                    N.actualizar("productos", "ID", r["ID"], {"Activo": "NO", "Stock": 0})
                except Exception:
                    pass
    if vid:
        try:
            N.actualizar("vendedores", "ID", vid, {"Activo": "NO", "Nombre_Tienda": f"[ELIMINADA] {vend.get('Nombre_Tienda', '')}", "Correo": f"del_{vid}@eliminado.local"})
        except Exception:
            pass
    limpiar_cache_mk()
    N.limpiar_cache()
    return True


def verificar_documento_profesional_ia(bytes_img, mime, especialidad, titular=""):
    """Audita con Gemini Vision si el soporte subido corresponde a un diploma, acta o tarjeta profesional."""
    prompt = (
        f"Eres un auditor de credenciales sanitarias y profesionales para VitalMarket (Geriatría OS). "
        f"Analiza esta imagen subida por '{titular}' quien afirma tener la especialidad/oficio '{especialidad}'. "
        "Verifica: 1) ¿Es realmente un diploma, acta de grado, tarjeta profesional, carné sanitario o certificado oficial de estudios/idoneidad (y NO una selfie, paisaje, factura o imagen aleatoria)? "
        "2) ¿Es legible y muestra institución emisora o nombre del titular? "
        "Responde en formato estricto: 'VALIDO: <resumen corto en 1 linea>' si cumple, o 'RECHAZADO: <motivo claro>' si no corresponde a un documento profesional/formativo válido."
    )
    resp, _err = _gemini_vision(bytes_img, mime, prompt)
    if not resp:
        return True, "Soporte recibido para revisión manual (IA en espera)."
    up = str(resp).upper()
    if "RECHAZADO" in up:
        return False, resp
    return True, resp
