# -*- coding: utf-8 -*-
"""
ui.py · Geriatría OS
Estilos y piezas de interfaz compartidas. Pensado para que lo use cualquier persona del equipo
(incluida quien no terminó el bachillerato): letras grandes, botones enormes, colores por sección,
emojis y pasos numerados.
"""
import html
import urllib.parse
from datetime import date

import streamlit as st

import nucleo as N

h = html.escape

try:
    _VER = tuple(int(x) for x in st.__version__.split(".")[:2])
except Exception:
    _VER = (0, 0)
KW = {"width": "stretch"} if _VER >= (1, 50) else {"use_container_width": True}

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
         "Septiembre", "Octubre", "Noviembre", "Diciembre"]

# Color de cada sección: (principal, oscuro, fondo suave, emoji)
SECCIONES = {
    "Enfermeria": ("#0F9D7A", "#0A7A5E", "#E3F6EF", "🩺"),
    "Cocina": ("#E8833A", "#C4631C", "#FFF0E3", "🍳"),
    "Aseo": ("#2F80ED", "#1E5FBF", "#E6F0FE", "🧹"),
    "Familias": ("#8E5BD9", "#6E3FB8", "#F1EAFB", "👨‍👩‍👧"),
    "Admin": ("#16325C", "#0B1F3A", "#E8EEF7", "⚙️"),
    "Owner": ("#C9A227", "#9B7C10", "#FBF4DA", "🏢"),
}

CSS = """
<style>
:root{--navy:#000000;--navy2:#1C1C1E;--acc:#007AFF;--acc2:#0056B3;--soft:rgba(0,122,255,.12);--gold:#FF9500;
--bg:#F2F2F7;--ink:#000000;--muted:#8E8E93;--line:rgba(60,60,67,.12);--r:20px}
html{font-size:15.5px}
.stApp p,.stApp label,.stApp input,.stApp textarea,.stApp button,.stApp h1,.stApp h2,.stApp h3,.stApp h4{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","SF Pro Text","Helvetica Neue",sans-serif!important}
.stApp{background:#F2F2F7;color:#000000}
.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp h5{color:#000000;font-weight:700;letter-spacing:-.025em}
.block-container{padding:.9rem 1.4rem 4.5rem!important;max-width:1320px}
#MainMenu,footer,[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stHeader"]{display:none!important}
.banner{border-radius:20px;padding:14px 18px;margin:0 0 14px;display:flex;gap:14px;align-items:center;
 background:#FFFFFF;border:none;box-shadow:0 2px 14px rgba(0,0,0,.035);color:#000000}
.banner .em{font-size:1.65rem;line-height:1;background:#F2F2F7;border-radius:13px;padding:10px 12px}
.banner .t{font-size:1.25rem;font-weight:700;line-height:1.15;color:#000000;letter-spacing:-.02em}
.banner .s{color:#8E8E93;font-size:.85rem;margin-top:2px;font-weight:500}
[data-baseweb="tab-list"]{background:rgba(118,118,128,.12);padding:4px;border-radius:14px;border:none;gap:4px;margin-bottom:14px}
button[data-baseweb="tab"]{height:2.35rem!important;padding:0 14px!important;border-radius:10px!important;border:none!important;background:transparent}
button[data-baseweb="tab"] p{font-weight:600!important;font-size:.85rem!important;color:#3C3C43}
button[data-baseweb="tab"][aria-selected="true"]{background:#FFFFFF!important;box-shadow:0 3px 8px rgba(0,0,0,.12)!important}
button[data-baseweb="tab"][aria-selected="true"] p{color:#000000!important;font-weight:700!important}
[data-baseweb="tab-highlight"]{display:none!important}
.stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"]>button,.stLinkButton>a{
 border-radius:14px;font-weight:600;font-size:.9rem;padding:.55rem 1rem;min-height:2.7rem;border:none;transition:transform .1s ease}
button[kind="primary"],button[kind="primaryFormSubmit"],button[data-testid="stBaseButton-primary"],button[data-testid="stBaseButton-primaryFormSubmit"]{
 background:#007AFF!important;color:#fff!important;box-shadow:0 4px 12px rgba(0,122,255,.28)!important}
button[kind="primary"] p,button[kind="primaryFormSubmit"] p,button[data-testid="stBaseButton-primary"] p,button[data-testid="stBaseButton-primaryFormSubmit"] p{color:#fff!important}
button[kind="secondary"],button[kind="secondaryFormSubmit"],button[data-testid="stBaseButton-secondary"],button[data-testid="stBaseButton-secondaryFormSubmit"],.stLinkButton>a{
 background:#F2F2F7;color:#007AFF}
[data-baseweb="input"],[data-baseweb="textarea"],[data-baseweb="select"]>div{
 background:#F2F2F7!important;border-radius:12px!important;border:1px solid transparent!important}
[data-testid="stForm"]{background:#FFFFFF;border:none!important;border-radius:22px!important;padding:18px 20px!important;box-shadow:0 2px 14px rgba(0,0,0,.04)}
.kpi{background:#fff;border:none;border-radius:20px;padding:14px 16px;box-shadow:0 2px 14px rgba(0,0,0,.035);margin-bottom:8px}
.kpi .n{font-size:1.95rem;font-weight:700;color:#000000;line-height:1.05;letter-spacing:-.03em}
.kpi .l{color:#8E8E93;font-size:.8rem;font-weight:600;margin-top:4px}
.kpi.warn .n{color:#FF9500}.kpi.crit .n{color:#FF3B30}
.ficha{background:#fff;border:none;border-radius:20px;padding:14px 18px;margin:4px 0 14px;
 display:flex;gap:14px;align-items:center;flex-wrap:wrap;box-shadow:0 2px 14px rgba(0,0,0,.04)}
.avatar{width:46px;height:46px;border-radius:50%;background:linear-gradient(180deg,#007AFF,#0056B3);color:#fff;
 display:flex;align-items:center;justify-content:center;font-weight:700;font-size:1rem;flex:none}
.ficha .nom{font-weight:700;font-size:1.08rem;color:#000000}.ficha .sub2{color:#8E8E93;font-size:.82rem}
.ficha .der{margin-left:auto;text-align:right}
.chip{display:inline-block;padding:4px 11px;border-radius:999px;font-size:.76rem;font-weight:600;margin:2px 4px 2px 0}
.chip-ok{background:rgba(52,199,89,.15);color:#248A3D}.chip-warn{background:rgba(255,149,0,.15);color:#C93400}
.chip-crit{background:rgba(255,59,48,.15);color:#D70015}.chip-info{background:rgba(0,122,255,.14);color:#0066CC}
.puntaje{background:#fff;border:none;border-radius:20px;padding:14px 18px;margin:8px 0;display:flex;align-items:center;gap:16px;box-shadow:0 2px 14px rgba(0,0,0,.035)}
.puntaje .n{font-size:2rem;font-weight:700;color:#000000}
.aviso{border-radius:16px;padding:12px 15px;margin:6px 0;font-weight:600;font-size:.88rem;border:none}
.aviso.crit{background:rgba(255,59,48,.12);color:#D70015}.aviso.warn{background:rgba(255,149,0,.14);color:#B25000}
.aviso.ok{background:rgba(52,199,89,.14);color:#248A3D}.aviso.info{background:rgba(0,122,255,.12);color:#0066CC}
.dosis{background:#fff;border:none;border-radius:18px;padding:12px 16px;margin:6px 0;box-shadow:0 2px 12px rgba(0,0,0,.035)}
.dosis.Atrasado{background:rgba(255,59,48,.08)}.dosis.Ahora{background:rgba(255,149,0,.1)}
.dosis.Dado{background:rgba(52,199,89,.08)}.dosis.No-dado{background:rgba(255,59,48,.08)}
.dosis .hora{font-size:1.45rem;font-weight:700;color:#000000;line-height:1}
.dosis .med{font-size:1rem;font-weight:700;color:#000000}.dosis .det{color:#8E8E93;font-size:.84rem}
.term{background:#1C1C1E;color:#F2F2F7;border-radius:18px;padding:14px 18px;font-family:monospace;font-size:.82rem;line-height:1.65;max-height:520px;overflow:auto}
</style>
"""


def inyectar_css(seccion="Enfermeria"):
    p, o, soft, _ = SECCIONES.get(seccion, SECCIONES["Enfermeria"])
    st.markdown(CSS + f"<style>:root{{--acc:{p};--acc2:{o};--soft:{soft}}}</style>", unsafe_allow_html=True)


# ── piezas ─────────────────────────────────────────────────────
def bloque(s):
    """HTML en una sola línea (evita que Markdown lo tome como código)."""
    return "".join(l.strip() for l in s.strip().splitlines())


def cfg():
    try:
        return dict(st.secrets)
    except Exception:
        return {}


def cli():
    return st.session_state.get("_cli")


def rol():
    return st.session_state.get("rol", "")


def quien():
    return st.session_state.get("alias", "")


def firma():
    return f"{st.session_state.alias} ({st.session_state.reg})".replace(" ()", "")


def banner(seccion, titulo, sub=""):
    _, _, _, em = SECCIONES.get(seccion, SECCIONES["Enfermeria"])
    st.markdown(bloque(f"<div class='banner'><div class='em'>{em}</div><div><div class='t'>{h(titulo)}</div>"
                       f"<div class='s'>{h(sub)}</div></div></div>"), unsafe_allow_html=True)


def kpi(n, etiqueta, tono=""):
    return f"<div class='kpi {tono}'><div class='n'>{n}</div><div class='l'>{h(etiqueta)}</div></div>"


def chip(texto, nivel="ok"):
    return f"<span class='chip chip-{nivel}'>{h(texto)}</span>"


def aviso(texto, nivel="warn"):
    st.markdown(f"<div class='aviso {nivel}'>{h(texto)}</div>", unsafe_allow_html=True)


def flash(tipo, msg):
    st.session_state["_flash"] = (tipo, msg)


def mostrar_flash():
    f = st.session_state.pop("_flash", None)
    if f:
        aviso(f[1], {"ok": "ok", "warn": "warn", "err": "crit"}[f[0]])


def ver(form):
    """Contador que se incrementa tras guardar: así el formulario queda limpio."""
    return st.session_state.setdefault(f"f_{form}", 0)


def nueva_version(form):
    st.session_state[f"f_{form}"] = ver(form) + 1


def ayuda(pasos, titulo="❓ ¿Cómo se hace? (toque aquí)"):
    with st.expander(titulo):
        for i, p in enumerate(pasos, 1):
            st.markdown(f"**{i}.** {p}")


def tabla(df, **kw):
    st.dataframe(df, hide_index=True, **KW, **kw)


def enlace(etiqueta, url, key=None):
    if hasattr(st, "link_button"):
        st.link_button(etiqueta, url, **KW)
    else:
        st.markdown(f"[{etiqueta}]({url})")


def wa_link(tel, texto=""):
    d = "".join(ch for ch in str(tel) if ch.isdigit())
    if not d:
        return ""
    d = d if len(d) > 10 else "57" + d
    return f"https://wa.me/{d}" + (f"?text={urllib.parse.quote(texto)}" if texto else "")


def selector_fecha(etiqueta, defecto, clave):
    """Día / Mes / Año en listas: mucho más cómodo que el calendario para años antiguos."""
    st.markdown(f"<p style='margin:0 0 4px;font-weight:700;font-size:1rem;color:#0B1F3A'>{etiqueta}</p>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 1.7, 1.2])
    anios = list(range(N.hoy().year, 1899, -1))
    d = c1.selectbox("Día", list(range(1, 32)), index=defecto.day - 1, key=f"{clave}_d")
    m = c2.selectbox("Mes", list(range(1, 13)), index=defecto.month - 1, format_func=lambda x: MESES[x - 1], key=f"{clave}_m")
    a = c3.selectbox("Año", anios, index=anios.index(defecto.year) if defecto.year in anios else 0, key=f"{clave}_a")
    try:
        f = date(a, m, d)
    except ValueError:
        return None
    return f if f <= N.hoy() else None


def selector_residente(clave, solo_activos=True, etiqueta="¿De quién se trata?"):
    df = N.leer("residentes")
    if solo_activos:
        df = df[df["Estado"] != "Egresado"]
    if df.empty:
        st.info("Aún no hay residentes registrados. Cree una admisión en **👴 Residentes**.")
        return None
    opciones = df["Cedula"].tolist()
    etq = {r.Cedula: f"👤 {r.Nombre} · Hab. {r.Habitacion or '—'} · CC {r.Cedula}" for r in df.itertuples()}
    k = f"sel_{clave}"
    if st.session_state.get(k) not in opciones:
        previo = st.session_state.get("res_sel")
        st.session_state[k] = previo if previo in opciones else opciones[0]
    sel = st.selectbox(etiqueta, opciones, format_func=lambda c: etq.get(c, c), key=k)
    st.session_state["res_sel"] = sel
    return sel


def ficha(cedula):
    df = N.leer("residentes")
    f = df[df["Cedula"] == cedula]
    if f.empty:
        return None
    r = f.iloc[0]
    edad = N.calcular_edad(r["Fecha_Nacimiento"])
    ini = "".join(p[0] for p in r["Nombre"].split()[:2]).upper() or "?"
    alerg = r["Alergias"].strip()
    sin = alerg.lower() in ("", "ninguna", "no", "n/a", "ninguna conocida")
    chip_al = chip("Sin alergias reportadas", "ok") if sin else chip(f"⚠ ALERGIA: {alerg}", "crit")
    dx = f"<div class='sub2'>Dx: {h(r['Diagnosticos'])}</div>" if r["Diagnosticos"].strip() else ""
    edad_txt = f"{edad} años · " if edad is not None else ""
    estado = "" if r["Estado"] != "Egresado" else chip("Egresado", "warn")
    st.markdown(bloque(f"""
        <div class="ficha"><div class="avatar">{h(ini)}</div>
        <div><div class="nom">{h(r['Nombre'])} {estado}</div>
        <div class="sub2">{edad_txt}CC {h(r['Cedula'])} · Hab. {h(r['Habitacion'] or '—')} · {h(r['EPS'] or 'Sin EPS')}</div>{dx}</div>
        <div class="der">{chip_al}<div class="sub2">Acudiente: {h(r['Acudiente_Nombre'] or '—')} {h(r['Acudiente_Tel'])}</div></div></div>
    """), unsafe_allow_html=True)
    return r


def tiles(items, columnas=3):
    """Azulejos grandes. items = [(clave_pagina, emoji, texto)]. Devuelve la clave tocada o None."""
    elegido = None
    cols = st.columns(columnas)
    for i, (clave, em, texto) in enumerate(items):
        if cols[i % columnas].button(f"{em}  {texto}", key=f"tile_{clave}", **KW):
            elegido = clave
    return elegido


def capturar_foto(clave, etiqueta="Foto"):
    """Foto desde la galería (por defecto) o con la cámara. La cámara SOLO se enciende si la persona
    toca «Tomar foto ahora»: así el navegador no pide permiso de cámara sin necesidad."""
    modo = st.radio(etiqueta, ["🖼 Elegir de la galería", "📷 Tomar foto ahora"], horizontal=True,
                    key=f"modo_foto_{clave}", label_visibility="collapsed")
    if modo.startswith("📷"):
        src = st.camera_input(etiqueta, key=f"cam_{clave}", label_visibility="collapsed")
    else:
        src = st.file_uploader(etiqueta, type=["jpg", "jpeg", "png", "webp"], key=f"up_{clave}", label_visibility="collapsed")
        st.caption("En el celular, al tocar «Browse files» también puede elegir «Cámara».")
    return src.getvalue() if src else None


@st.cache_data(ttl=600, show_spinner=False, max_entries=200)
def _bytes_archivo(tid, archivo_id, _fila):
    return N.leer_archivo(cfg(), _fila)


def bytes_de(archivo_id):
    """Bytes de un archivo del expediente (con caché de 10 min)."""
    fila = N.buscar_archivo(archivo_id)
    if not fila:
        return None, None
    try:
        return _bytes_archivo(N.tenant_actual(), archivo_id, fila), fila
    except Exception:
        return None, fila
