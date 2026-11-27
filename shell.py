# -*- coding: utf-8 -*-
"""
GERIATRÍA OS · Navegación Superior Moderna (100% Mobile-Friendly, sin Sidebar nativo)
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
    "Owner": "Panel Propietario",
}
ORDEN_SECCIONES = ["Hub", "Enfermeria", "Cocina", "Aseo", "Familias", "Admin", "Owner"]

_CSS = """
:root{--ink:#0F172A;--ink2:#64748B;--line:#E2E8F0;--card:#FFFFFF;--acc:#0F9D7A;--navy:#0B1F3A}
html{color-scheme:light}
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="collapsedControl"],
[data-testid="stSidebarNav"],header[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],footer{display:none!important}
.stApp{background:#F8FAFC!important}
[data-testid="stMainBlockContainer"],.block-container{padding:.75rem 1.5rem 4rem!important;max-width:1380px!important}

/* ── Navbar Superior Moderna (estilo Linear / Stripe) ── */
.st-key-barra_top{position:sticky;top:.5rem;z-index:1000;background:rgba(255,255,255,.95);backdrop-filter:blur(10px);
border:1px solid #E2E8F0;border-radius:16px;box-shadow:0 8px 24px -10px rgba(15,23,42,.12);padding:.45rem .85rem;margin-bottom:1.1rem}
.st-key-barra_top [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;align-items:center;gap:.65rem}
.st-key-barra_top [data-testid="stColumn"]:first-child{flex:0 0 auto!important;width:auto!important;min-width:0!important}
.st-key-barra_top [data-testid="stColumn"]:last-child{flex:1 1 0!important;min-width:0!important}
.st-key-barra_top button{min-height:42px!important;padding:0 1rem!important;border-radius:11px!important;font-weight:700!important;white-space:nowrap}
.nav-flex{display:flex;justify-content:space-between;align-items:center;gap:.75rem;min-width:0}
.nav-brand{display:flex;align-items:center;gap:.55rem;min-width:0}
.nav-dot{width:30px;height:30px;border-radius:9px;background:linear-gradient(135deg,#0B1F3A,#0F9D7A);color:#fff;
font-weight:800;font-size:.95rem;display:inline-flex;align-items:center;justify-content:center;flex:0 0 auto}
.nav-title{font-weight:800;color:#0F172A;font-size:1.02rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.nav-sub{font-size:.74rem;color:#64748B;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.nav-pill{display:inline-flex;align-items:center;gap:.35rem;font-size:.74rem;font-weight:700;padding:.3rem .75rem;border-radius:999px;white-space:nowrap}
.nav-pill.ok{background:#ECFDF5;color:#059669;border:1px solid #A7F3D0}
.nav-pill.crit{background:#FEF2F2;color:#DC2626;border:1px solid #FECACA}

/* ── Cajón de Navegación Desplegable Limpio ── */
.st-key-menu_panel{background:#FFFFFF;border:1px solid #E2E8F0;border-top:3px solid #0F9D7A;border-radius:18px;
box-shadow:0 20px 40px -15px rgba(15,23,42,.15);padding:1rem 1.2rem 1.2rem;margin-bottom:1.1rem}
.mn-sec{font-size:.7rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#0F9D7A;margin:.85rem 0 .4rem;
padding-bottom:.25rem;border-bottom:1px solid #F1F5F9}
.st-key-menu_panel button[data-testid="stBaseButton-secondary"]{
  background:#F8FAFC!important;border:1px solid #E2E8F0!important;color:#0F172A!important;
  justify-content:flex-start!important;min-height:46px!important;border-radius:12px!important;font-weight:600!important}
.st-key-menu_panel button[data-testid="stBaseButton-secondary"]:hover{
  background:#ECFDF5!important;border-color:#0F9D7A!important;color:#065F46!important}

/* ── Tarjetas KPI y Residentes ── */
.kpi-pro{background:#FFFFFF;border:1px solid #E2E8F0;border-radius:16px;padding:1rem 1.15rem;
box-shadow:0 2px 8px rgba(15,23,42,.03);display:flex;align-items:center;gap:12px}
.kpi-ic{width:44px;height:44px;border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:1.25rem;flex:0 0 auto}
.kpi-num{font-size:1.6rem;font-weight:800;color:#0F172A;line-height:1.05}
.kpi-lbl{font-size:.78rem;font-weight:600;color:#64748B;margin-top:2px}
.res-card{background:#FFFFFF;border:1px solid #E2E8F0;border-radius:14px;padding:.85rem 1.1rem;margin-bottom:.6rem;
box-shadow:0 1px 3px rgba(15,23,42,.03);display:flex;justify-content:space-between;align-items:center}
.res-av{width:40px;height:40px;border-radius:10px;background:#0B1F3A;color:#FFFFFF;font-weight:700;font-size:.9rem;
display:flex;align-items:center;justify-content:center;flex:0 0 auto}

/* ── Login Split-Screen ── */
.login-hero{background:radial-gradient(circle at 85% 15%,#10B98133 0%,transparent 45%),linear-gradient(160deg,#090D16 0%,#111827 100%);
color:#FFFFFF;border-radius:22px;padding:2.4rem 2rem;border:1px solid #1F2937}
.login-panel{background:#FFFFFF;border:1px solid #E2E8F0;border-radius:22px;padding:2rem 1.8rem;box-shadow:0 12px 32px -12px rgba(15,23,42,.08)}
.vacio{text-align:center;padding:1.8rem 1rem;border:1.5px dashed #CBD5E1;border-radius:16px;background:#FFFFFF;color:#64748B}
.vacio b{display:block;color:#0F172A;font-size:1rem;margin-bottom:.25rem}

@media(max-width:640px){
.st-key-menu_panel [data-testid="stHorizontalBlock"]{flex-wrap:wrap!important;gap:.5rem!important}
.st-key-menu_panel [data-testid="stColumn"]{flex:1 1 calc(50% - .5rem)!important;min-width:calc(50% - .5rem)!important}
.nav-sub,.nav-pill span{display:none}
[data-testid="stMainBlockContainer"],.block-container{padding:.5rem .75rem 4rem!important}}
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

def _alternar_menu():
    st.session_state.menu_abierto = not st.session_state.get("menu_abierto", False)

def rejilla(items, prefijo, actual=None, columnas=3):
    for i in range(0, len(items), columnas):
        cols = st.columns(columnas)
        for col, (clave, icono, nombre) in zip(cols, items[i:i + columnas]):
            col.button(f"{icono} {nombre}", key=f"{prefijo}{clave}", on_click=ir, args=(clave,),
                       type="primary" if actual == clave else "secondary", **KW)

def vacio(titulo, texto):
    st.markdown(f"<div class='vacio'><b>{escape(titulo)}</b>{escape(texto)}</div>", unsafe_allow_html=True)

def cabecera(pagina_txt, marca, alias, rol, conectado):
    abierto = st.session_state.get("menu_abierto", False)
    est_cls = "ok" if conectado else "crit"
    est_txt = "En línea" if conectado else "Local"
    with contenedor("barra_top"):
        c1, c2 = st.columns([1, 6])
        c1.button("✕ Cerrar" if abierto else "☰ Módulos", key="btn_menu", on_click=_alternar_menu,
                  type="primary" if abierto else "secondary", **KW)
        c2.markdown(
            f"<div class='nav-flex'>"
            f"<div class='nav-brand'><span class='nav-dot'>G</span>"
            f"<div><div class='nav-title'>{escape(pagina_txt or 'Inicio')}</div>"
            f"<div class='nav-sub'>{escape(marca)} · {escape(alias)} ({escape(rol)})</div></div></div>"
            f"<span class='nav-pill {est_cls}'>● <span>{est_txt}</span></span></div>",
            unsafe_allow_html=True,
        )

def panel_menu(paginas, actual, sec_de, es_owner):
    if not st.session_state.get("menu_abierto", False):
        return False
    grupos = {}
    for clave, icono, nombre in paginas:
        sec = "Owner" if es_owner else ("Hub" if clave == "Hub" else sec_de.get(clave, "Admin"))
        grupos.setdefault(sec, []).append((clave, icono, nombre))
    with contenedor("menu_panel"):
        for sec in ORDEN_SECCIONES:
            if sec in grupos:
                st.markdown(f"<div class='mn-sec'>{ETIQUETA_SECCION[sec]}</div>", unsafe_allow_html=True)
                rejilla(grupos[sec], "nav_", actual)
        st.markdown("<div class='mn-sec'>Sesión</div>", unsafe_allow_html=True)
        return bool(st.button("🚪 Cerrar sesión", key="nav_salir", **KW))
