# -*- coding: utf-8 -*-
from datetime import datetime, timedelta, timezone
from html import escape
import streamlit as st
from ui import KW

TZ_UTC5 = timezone(timedelta(hours=-5))
ETIQUETA_SECCION = {
    "Hub": "⚡ Mando", "Enfermeria": "🩺 Clínica", "Cocina": "🍽️ Cocina",
    "Aseo": "✨ Planta", "Familias": "👨‍👩‍👧 Familias", "Admin": "⚙️ Gestión", "Owner": "🏢 Owner",
}
ORDEN_SECCIONES = ["Hub", "Enfermeria", "Cocina", "Aseo", "Familias", "Admin", "Owner"]

_CSS = """
@import url('https://googleapis.com');
:root{--bg:#F1F5F9;--ink:#0B132B;--ink2:#475569;--line:#E2E8F0;--emerald:#10B981}
html{color-scheme:light}
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="collapsedControl"],
[data-testid="stSidebarNav"],header[data-testid="stHeader"],[data-testid="stToolbar"],footer{display:none!important}
.stApp{background:linear-gradient(180deg,#E2E8F0 0%,#F1F5F9 180px,#F8FAFC 100%)!important}
.stApp p,.stApp label,.stApp input,.stApp button,.stApp h1,.stApp h2,.stApp h3,.stApp h4{font-family:'Plus Jakarta Sans',sans-serif!important}
[data-testid="stMainBlockContainer"],.block-container{padding:.75rem 1.4rem 4rem!important;max-width:1400px!important}
.cmd-bar{background:linear-gradient(135deg,#0B132B 0%,#1C2541 100%);color:#fff;border-radius:18px;
padding:.85rem 1.2rem;margin-bottom:.75rem;display:flex;justify-content:space-between;align-items:center}
.cmd-left{display:flex;align-items:center;gap:.75rem}
.cmd-badge{width:36px;height:36px;border-radius:10px;background:#10B981;display:flex;align-items:center;justify-content:center;font-weight:800;color:#fff}
.cmd-title{font-size:1.1rem;font-weight:800;color:#fff;line-height:1.15}
.cmd-meta{font-size:.75rem;color:#94A3B8;font-weight:600}
.cmd-status{font-size:.74rem;font-weight:700;padding:.3rem .75rem;border-radius:999px}
.cmd-status.ok{background:rgba(16,185,129,.18);color:#34D399}
.cmd-status.crit{background:rgba(239,68,68,.18);color:#FCA5A5}
.st-key-dock_nav{background:#fff;border:1px solid #E2E8F0;border-radius:15px;padding:.45rem .6rem;margin-bottom:1rem}
.st-key-dock_nav button[data-testid="stBaseButton-secondary"]{background:#F8FAFC!important;border:1px solid #E2E8F0!important;color:#1E293B!important;min-height:40px!important;border-radius:10px!important;font-size:.82rem!important;font-weight:700!important}
.st-key-dock_nav button[data-testid="stBaseButton-primary"]{background:#0B132B!important;border:1px solid #10B981!important;color:#fff!important;min-height:40px!important;border-radius:10px!important;font-size:.82rem!important;font-weight:800!important}
.st-key-dock_nav button[data-testid="stBaseButton-primary"] p{color:#fff!important}
.bento-kpi{background:#fff;border:1px solid #E2E8F0;border-top:4px solid #10B981;border-radius:16px;padding:1rem 1.15rem}
.bk-lbl{font-size:.74rem;font-weight:700;color:#64748B;text-transform:uppercase}
.bk-val{font-size:1.85rem;font-weight:800;color:#0B132B;line-height:1.1;margin:4px 0}
.bk-sub{font-size:.74rem;color:#64748B}
.bento-box{background:#fff;border:1px solid #E2E8F0;border-radius:16px;padding:1.1rem 1.2rem;margin-bottom:.9rem}
.bento-hdr{font-size:.98rem;font-weight:800;color:#0B132B;margin-bottom:.7rem}
.res-row{background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;padding:.75rem .95rem;margin-bottom:.5rem;display:flex;justify-content:space-between;align-items:center}
.res-av{width:38px;height:38px;border-radius:10px;background:#0B132B;color:#fff;font-weight:800;font-size:.85rem;display:flex;align-items:center;justify-content:center}
.login-hero{background:linear-gradient(155deg,#0B132B 0%,#1C2541 100%);color:#fff;border-radius:22px;padding:2.3rem 2rem}
.login-panel{background:#fff;border:1px solid #E2E8F0;border-radius:22px;padding:2rem 1.8rem}
.vacio{text-align:center;padding:1.6rem 1rem;border:1.5px dashed #CBD5E1;border-radius:14px;background:#fff;color:#64748B}
.vacio b{display:block;color:#0B132B;margin-bottom:.2rem}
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
    est_txt = "Nube Activa" if conectado else "Local"
    st.markdown(
        f"<div class='cmd-bar'><div class='cmd-left'><div class='cmd-badge'>G</div>"
        f"<div><div class='cmd-title'>{escape(pagina_txt or 'Centro de Mando')}</div>"
        f"<div class='cmd-meta'>{escape(marca)} · {escape(alias)} ({escape(rol)}) · {ahora_utc5().strftime('%d/%m %H:%M')}</div></div></div>"
        f"<span class='cmd-status {est_cls}'>● {est_txt}</span></div>",
        unsafe_allow_html=True,
    )

def panel_menu(paginas, actual, sec_de, es_owner):
    grupos = {}
    for clave, icono, nombre in paginas:
        sec = "Owner" if es_owner else ("Hub" if clave == "Hub" else sec_de.get(clave, "Admin"))
        grupos.setdefault(sec, []).append((clave, icono, nombre))
    sec_act = "Owner" if es_owner else ("Hub" if actual == "Hub" else sec_de.get(actual, "Enfermeria"))
    if sec_act not in grupos:
        sec_act = next(iter(grupos.keys()), "Hub")
    with contenedor("dock_nav"):
        cats = [s for s in ORDEN_SECCIONES if s in grupos]
        cols_top = st.columns(len(cats) + 1)
        for idx_c, cat_k in enumerate(cats):
            items_c = grupos[cat_k]
            claves_c = [clave for clave, _, _ in items_c]
            target_k = actual if actual in claves_c else next(iter(claves_c))
            cols_top[idx_c].button(ETIQUETA_SECCION[cat_k], key=f"cat_{cat_k}", on_click=ir, args=(target_k,),
                                   type="primary" if actual in claves_c else "secondary", **KW)
        salir = bool(cols_top[-1].button("🚪 Salir", key="dock_salir", **KW))
        items_act = grupos.get(sec_act, [])
        if len(items_act) > 1:
            rejilla(items_act, "sub_", actual, columnas=min(len(items_act), 4))
    return salir
