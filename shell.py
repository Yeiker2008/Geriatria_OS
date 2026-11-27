# -*- coding: utf-8 -*-
"""
GERIATRÍA OS · Arquitectura Visual SaaS Moderna (Sidebar Lateral Fija + Layout Amplio)
"""
from datetime import datetime, timedelta, timezone
from html import escape
import streamlit as st
from ui import KW

TZ_UTC5 = timezone(timedelta(hours=-5))

ETIQUETA_SECCION = {
    "Hub": "Principal",
    "Enfermeria": "Atención Clínica",
    "Cocina": "Nutrición y Cocina",
    "Aseo": "Servicios Generales",
    "Familias": "Familias y Cartera",
    "Admin": "Administración",
    "Owner": "Control Propietario",
}
ORDEN_SECCIONES = ["Hub", "Enfermeria", "Cocina", "Aseo", "Familias", "Admin", "Owner"]

_CSS = """
:root{--ink:#0F172A;--ink2:#64748B;--line:#E2E8F0;--card:#FFFFFF;--acc:#0F9D7A;--navy:#09182D;--r:16px}
html{color-scheme:light}
header[data-testid="stHeader"]{background:transparent!important}
[data-testid="stToolbar"],[data-testid="stDecoration"],footer{display:none!important}
.stApp{background:#F1F5F9!important}
[data-testid="stMainBlockContainer"],.block-container{padding:1.1rem 1.8rem 4rem!important;max-width:1460px!important}

/* ── Barra Lateral Fija Moderna ── */
[data-testid="stSidebar"]{background:linear-gradient(180deg,#09182D 0%,#0F2544 100%)!important;border-right:1px solid rgba(255,255,255,.08)}
[data-testid="stSidebar"] *{color:#E2E8F0}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.35rem!important}
.sb-head{padding:.4rem .2rem .8rem;border-bottom:1px solid rgba(255,255,255,.1);margin-bottom:.6rem}
.sb-brand{font-size:1.25rem;font-weight:800;color:#FFFFFF!important;letter-spacing:-.02em;display:flex;align-items:center;gap:.5rem}
.sb-sede{font-size:.78rem;color:#5EEAD4!important;font-weight:700;margin-top:2px;text-transform:uppercase;letter-spacing:.05em}
.sb-card{background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.12);border-radius:12px;padding:.65rem .8rem;margin-bottom:.6rem}
.sb-user{font-size:.9rem;font-weight:800;color:#FFFFFF!important}
.sb-role{font-size:.75rem;color:#94A3B8!important;font-weight:600}
.sb-sec{font-size:.68rem;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:#94A3B8!important;margin:.65rem 0 .2rem .2rem}

[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]{
  background:transparent!important;border:1px solid transparent!important;color:#CBD5E1!important;
  justify-content:flex-start!important;text-align:left!important;min-height:40px!important;padding:.4rem .75rem!important;
  border-radius:10px!important;font-size:.88rem!important;font-weight:600!important;box-shadow:none!important}
[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:hover{
  background:rgba(255,255,255,.09)!important;color:#FFFFFF!important}
[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"]{
  background:linear-gradient(90deg,#0F9D7A 0%,#0D8A6B 100%)!important;border:none!important;color:#FFFFFF!important;
  justify-content:flex-start!important;text-align:left!important;min-height:42px!important;padding:.45rem .75rem!important;
  border-radius:10px!important;font-size:.9rem!important;font-weight:800!important;box-shadow:0 6px 16px -4px rgba(15,157,122,.45)!important}
[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] p{color:#FFFFFF!important}

/* ── Topbar contextual dentro del área principal ── */
.topbar-pro{background:#FFFFFF;border:1px solid #E2E8F0;border-radius:16px;padding:.85rem 1.25rem;margin-bottom:1.1rem;
display:flex;justify-content:space-between;align-items:center;box-shadow:0 2px 10px rgba(15,23,42,.03)}
.tb-title{font-size:1.35rem;font-weight:800;color:#0F172A;margin:0;line-height:1.15}
.tb-sub{font-size:.82rem;color:#64748B;margin-top:2px}
.tb-pill{display:inline-flex;align-items:center;gap:.4rem;font-size:.78rem;font-weight:700;padding:.35rem .8rem;border-radius:999px}
.tb-pill.ok{background:#ECFDF5;color:#047857;border:1px solid #A7F3D0}
.tb-pill.crit{background:#FEF2F2;color:#B91C1C;border:1px solid #FECACA}

/* ── Tarjetas de Residentes en Vivo & KPIs ── */
.kpi-pro{background:#FFFFFF;border:1px solid #E2E8F0;border-radius:16px;padding:1rem 1.15rem;box-shadow:0 2px 8px rgba(15,23,42,.03)}
.kpi-num{font-size:1.85rem;font-weight:800;color:#0F172A;line-height:1.1}
.kpi-lbl{font-size:.8rem;font-weight:700;color:#64748B;margin-top:4px}
.res-card{background:#FFFFFF;border:1px solid #E2E8F0;border-radius:16px;padding:1rem 1.15rem;margin-bottom:.75rem;
box-shadow:0 2px 8px rgba(15,23,42,.03);display:flex;justify-content:space-between;align-items:center;gap:12px}
.res-av{width:44px;height:44px;border-radius:12px;background:#EFF6FF;color:#1D4ED8;font-weight:800;font-size:1rem;
display:flex;align-items:center;justify-content:center;flex:0 0 auto}

/* ── Botones e inputs limpios ── */
[data-testid^="stBaseButton"]{min-height:44px;border-radius:11px;font-weight:700}
[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"]{
background:linear-gradient(135deg,#0B1F3A 0%,#0F9D7A 100%)!important;color:#FFFFFF!important;border:none!important}
[data-testid="stBaseButton-primary"] p,[data-testid="stBaseButton-primaryFormSubmit"] p{color:#FFFFFF!important}
[data-testid="stForm"]{border:1px solid #E2E8F0!important;border-radius:18px!important;background:#FFFFFF;padding:1.3rem;box-shadow:0 4px 16px rgba(15,23,42,.04)}
div[data-baseweb="input"],div[data-baseweb="textarea"],div[data-baseweb="select"]>div{background:#FFFFFF!important;border:1.5px solid #CBD5E1!important;border-radius:11px!important}
input,textarea{color:#0F172A!important;-webkit-text-fill-color:#0F172A!important}

/* ── Login Split-Screen ── */
.login-hero{background:linear-gradient(145deg,#09182D 0%,#0F294A 55%,#0F9D7A 100%);color:#FFFFFF;border-radius:24px;
padding:2.4rem 2rem;height:100%;box-shadow:0 20px 40px -15px rgba(9,24,45,.35)}
.login-panel{background:#FFFFFF;border:1px solid #E2E8F0;border-radius:24px;padding:2rem 1.8rem;box-shadow:0 12px 32px -10px rgba(15,23,42,.08)}
.vacio{text-align:center;padding:1.8rem 1rem;border:1.5px dashed #CBD5E1;border-radius:16px;background:#FFFFFF;color:#64748B}
.vacio b{display:block;color:#0F172A;font-size:1.05rem;margin-bottom:.25rem}
"""

def ahora_utc5():
    return datetime.now(TZ_UTC5)

def inyectar_tema():
    css = "\n".join(l.strip() for l in _CSS.splitlines() if l.strip())
    st.markdown(f"<style>\n{css}\n</style>", unsafe_allow_html=True)

def contenedor(key, **kw):
    try:
        return st.container(key=key, **kw)
    except TypeError:
        return st.container(**kw)

def ir(clave):
    st.session_state.pagina = clave
    st.session_state.menu_abierto = False

def rejilla(items, prefijo, actual=None, columnas=3):
    for i in range(0, len(items), columnas):
        cols = st.columns(columnas)
        for col, (clave, icono, nombre) in zip(cols, items[i:i + columnas]):
            col.button(f"{icono} {nombre}", key=f"{prefijo}{clave}", on_click=ir, args=(clave,),
                       type="primary" if actual == clave else "secondary", **KW)

def vacio(titulo, texto):
    st.markdown(f"<div class='vacio'><b>{escape(titulo)}</b>{escape(texto)}</div>", unsafe_allow_html=True)

def cabecera(pagina_txt, marca, alias, rol, conectado):
    est_cls = "ok" if conectado else "crit"
    est_txt = "Sistema en línea" if conectado else "Modo local"
    st.markdown(
        f"<div class='topbar-pro'>"
        f"<div><h1 class='tb-title'>{escape(pagina_txt or 'Inicio')}</h1>"
        f"<div class='tb-sub'>{escape(marca)} · {ahora_utc5().strftime('%d/%m/%Y %H:%M')} UTC-5</div></div>"
        f"<span class='tb-pill {est_cls}'>● {est_txt}</span></div>",
        unsafe_allow_html=True,
    )

def panel_menu(paginas, actual, sec_de, es_owner):
    grupos = {}
    for clave, icono, nombre in paginas:
        sec = "Owner" if es_owner else ("Hub" if clave == "Hub" else sec_de.get(clave, "Admin"))
        grupos.setdefault(sec, []).append((clave, icono, nombre))
    salir = False
    with st.sidebar:
        st.markdown(
            f"<div class='sb-head'><div class='sb-brand'>🏥 Geriatría OS</div>"
            f"<div class='sb-sede'>{escape(st.session_state.get('_cli', {}).get('Nombre', 'Panel Institucional'))}</div></div>"
            f"<div class='sb-card'><div class='sb-user'>{escape(st.session_state.get('alias', ''))}</div>"
            f"<div class='sb-role'>{escape(st.session_state.get('rol', ''))}</div></div>",
            unsafe_allow_html=True,
        )
        for sec in ORDEN_SECCIONES:
            if sec in grupos:
                st.markdown(f"<div class='sb-sec'>{ETIQUETA_SECCION[sec]}</div>", unsafe_allow_html=True)
                for clave, icono, nombre in grupos[sec]:
                    st.button(f"{icono}  {nombre}", key=f"sb_{clave}", on_click=ir, args=(clave,),
                              type="primary" if actual == clave else "secondary", **KW)
        st.markdown("<div class='sb-sec'>Cuenta</div>", unsafe_allow_html=True)
        salir = bool(st.button("🚪  Cerrar sesión", key="sb_salir", **KW))
    return salir
