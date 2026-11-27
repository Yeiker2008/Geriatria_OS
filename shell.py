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
@import url('https://googleapis.com');
:root{--ink:#090D16;--ink2:#64748B;--line:#E2E8F0;--card:#FFFFFF;--acc:#10B981;--navy:#090D16}
html,body,.stApp,.stApp *{font-family:'Inter',-apple-system,BlinkMacSystemFont,sans-serif!important}
header[data-testid="stHeader"]{background:transparent!important;height:2.2rem!important}
[data-testid="stToolbar"],[data-testid="stDecoration"],footer{display:none!important}
.stApp{background:#F8FAFC!important}
[data-testid="stMainBlockContainer"],.block-container{padding:1.2rem 2.2rem 4rem!important;max-width:1480px!important}

/* ── Sidebar Midnight Obsidian (#090D16) Siempre Visible ── */
section[data-testid="stSidebar"]{
  background:#090D16!important;border-right:1px solid #1E293B!important;min-width:265px!important;max-width:265px!important}
section[data-testid="stSidebar"] *{color:#CBD5E1!important}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.28rem!important}
.sb-head{padding:.5rem .3rem .9rem;border-bottom:1px solid #1E293B;margin-bottom:.75rem}
.sb-brand{font-size:1.18rem;font-weight:800;color:#FFFFFF!important;letter-spacing:-.03em;display:flex;align-items:center;gap:.55rem}
.sb-logo-dot{width:28px;height:28px;border-radius:8px;background:linear-gradient(135deg,#10B981,#059669);
display:inline-flex;align-items:center;justify-content:center;color:#fff!important;font-size:.95rem;font-weight:800}
.sb-sede{font-size:.72rem;color:#34D399!important;font-weight:700;margin-top:4px;letter-spacing:.06em;text-transform:uppercase}
.sb-card{background:#111827;border:1px solid #1F2937;border-radius:12px;padding:.65rem .85rem;margin-bottom:.75rem}
.sb-user{font-size:.86rem;font-weight:700;color:#F8FAFC!important}
.sb-role{font-size:.72rem;color:#94A3B8!important;margin-top:1px}
.sb-sec{font-size:.66rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#64748B!important;margin:.75rem 0 .25rem .3rem}

section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]{
  background:transparent!important;border:none!important;color:#94A3B8!important;
  justify-content:flex-start!important;text-align:left!important;min-height:38px!important;padding:.38rem .75rem!important;
  border-radius:9px!important;font-size:.85rem!important;font-weight:500!important;box-shadow:none!important}
section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:hover{
  background:#111827!important;color:#FFFFFF!important}
section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"]{
  background:rgba(16,185,129,.14)!important;border:1px solid rgba(16,185,129,.35)!important;color:#34D399!important;
  justify-content:flex-start!important;text-align:left!important;min-height:40px!important;padding:.4rem .75rem!important;
  border-radius:9px!important;font-size:.86rem!important;font-weight:700!important;box-shadow:none!important}
section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] p{color:#34D399!important}

/* ── Topbar Editorial Limpia ── */
.topbar-pro{display:flex;justify-content:space-between;align-items:center;padding:0 0 1rem;margin-bottom:1.25rem;border-bottom:1px solid #E2E8F0}
.tb-title{font-size:1.55rem!important;font-weight:800!important;color:#090D16!important;letter-spacing:-.03em;margin:0;line-height:1.1}
.tb-sub{font-size:.8rem;color:#64748B;margin-top:3px;font-weight:500}
.tb-pill{display:inline-flex;align-items:center;gap:.45rem;font-size:.76rem;font-weight:700;padding:.38rem .85rem;border-radius:999px;background:#FFFFFF;border:1px solid #E2E8F0;box-shadow:0 1px 2px rgba(0,0,0,.04)}
.tb-pill.ok{color:#059669}.tb-pill.crit{color:#DC2626}

/* ── Tarjetas KPI con Icono Circular ── */
.kpi-pro{background:#FFFFFF;border:1px solid #E2E8F0;border-radius:16px;padding:1.1rem 1.2rem;
box-shadow:0 1px 3px rgba(15,23,42,.03),0 6px 16px -6px rgba(15,23,42,.04);display:flex;align-items:center;gap:14px}
.kpi-ic{width:46px;height:46px;border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:1.3rem;flex:0 0 auto}
.kpi-num{font-size:1.65rem;font-weight:800;color:#090D16;letter-spacing:-.03em;line-height:1.05}
.kpi-lbl{font-size:.78rem;font-weight:600;color:#64748B;margin-top:3px}

/* ── Tarjetas de Residentes y Botones de Acción ── */
.res-card{background:#FFFFFF;border:1px solid #E2E8F0;border-radius:14px;padding:.9rem 1.15rem;margin-bottom:.65rem;
box-shadow:0 1px 2px rgba(15,23,42,.03);display:flex;justify-content:space-between;align-items:center;transition:all .15s ease}
.res-card:hover{border-color:#CBD5E1;box-shadow:0 8px 20px -8px rgba(15,23,42,.08)}
.res-av{width:42px;height:42px;border-radius:11px;background:linear-gradient(135deg,#090D16,#1E293B);color:#FFFFFF;font-weight:700;font-size:.92rem;
display:flex;align-items:center;justify-content:center;flex:0 0 auto}

[data-testid^="stBaseButton"]{min-height:42px;border-radius:10px;font-weight:600;font-size:.88rem}
[data-testid="stBaseButton-secondary"]{background:#FFFFFF!important;border:1px solid #E2E8F0!important;color:#090D16!important;box-shadow:0 1px 2px rgba(0,0,0,.03)!important}
[data-testid="stBaseButton-secondary"]:hover{background:#F8FAFC!important;border-color:#94A3B8!important}
[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"]{
background:#090D16!important;color:#FFFFFF!important;border:none!important}
[data-testid="stBaseButton-primary"] p,[data-testid="stBaseButton-primaryFormSubmit"] p{color:#FFFFFF!important}
[data-testid="stForm"]{border:1px solid #E2E8F0!important;border-radius:16px!important;background:#FFFFFF;padding:1.35rem;box-shadow:0 4px 16px -4px rgba(15,23,42,.05)}
div[data-baseweb="input"],div[data-baseweb="textarea"],div[data-baseweb="select"]>div{background:#FFFFFF!important;border:1px solid #CBD5E1!important;border-radius:10px!important}
input,textarea{color:#090D16!important;-webkit-text-fill-color:#090D16!important}

/* ── Login Split-Screen Editorial ── */
.login-hero{background:radial-gradient(circle at 85% 15%,#10B98133 0%,transparent 45%),linear-gradient(160deg,#090D16 0%,#111827 100%);
color:#FFFFFF;border-radius:22px;padding:2.6rem 2.2rem;border:1px solid #1F2937;box-shadow:0 24px 48px -12px rgba(9,13,22,.4)}
.login-panel{background:#FFFFFF;border:1px solid #E2E8F0;border-radius:22px;padding:2.1rem 1.9rem;box-shadow:0 12px 32px -12px rgba(15,23,42,.08)}
.vacio{text-align:center;padding:2rem 1rem;border:1.5px dashed #CBD5E1;border-radius:16px;background:#FFFFFF;color:#64748B}
.vacio b{display:block;color:#090D16;font-size:1rem;margin-bottom:.25rem}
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
            f"<div class='sb-head'><div class='sb-brand'><span class='sb-logo-dot'>G</span> Geriatría OS</div>"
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
