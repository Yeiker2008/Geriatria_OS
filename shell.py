# -*- coding: utf-8 -*-
from datetime import datetime, timedelta, timezone
from html import escape
import streamlit as st
from ui import KW

TZ_UTC5 = timezone(timedelta(hours=-5))
ETIQUETA_SECCION = {
    "Hub": " Resumen", "Enfermeria": "❤️ Salud", "Cocina": "🥗 Nutrición",
    "Aseo": "✨ Planta", "Familias": "👨‍👩‍👧 Familias", "Admin": "⚙️ Ajustes", "Owner": "🏢 Control",
}
ORDEN_SECCIONES = ["Hub", "Enfermeria", "Cocina", "Aseo", "Familias", "Admin", "Owner"]

_CSS = """
html,body,.stApp,.stApp *{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","SF Pro Text",sans-serif!important}
html{color-scheme:light}
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="collapsedControl"],
[data-testid="stSidebarNav"],header[data-testid="stHeader"],[data-testid="stToolbar"],footer{display:none!important}
.stApp{background:#F2F2F7!important}
[data-testid="stMainBlockContainer"],.block-container{padding:.85rem 1.4rem 4.5rem!important;max-width:1320px!important}
.ios-nav{position:sticky;top:.5rem;z-index:1000;background:rgba(255,255,255,.82);backdrop-filter:blur(20px);
border-radius:20px;padding:.75rem 1.15rem;margin-bottom:.85rem;box-shadow:0 8px 28px rgba(0,0,0,.05);
display:flex;justify-content:space-between;align-items:center}
.ios-left{display:flex;align-items:center;gap:.8rem}
.ios-appicon{width:42px;height:42px;border-radius:11px;background:linear-gradient(180deg,#34C759,#28A745);
display:flex;align-items:center;justify-content:center;color:#fff;font-size:1.35rem;font-weight:700}
.ios-kicker{font-size:.72rem;font-weight:600;color:#8E8E93;text-transform:uppercase}
.ios-title{font-size:1.4rem;font-weight:700;color:#000;letter-spacing:-.025em;line-height:1.1}
.ios-pill{font-size:.75rem;font-weight:600;padding:.35rem .8rem;border-radius:999px}
.ios-pill.ok{background:rgba(52,199,89,.14);color:#248A3D}
.ios-pill.crit{background:rgba(255,59,48,.14);color:#D70015}
.st-key-dock_nav{background:rgba(118,118,128,.12);border-radius:16px;padding:4px;margin-bottom:1.1rem}
.st-key-dock_nav button[data-testid="stBaseButton-secondary"]{background:transparent!important;border:none!important;color:#3C3C43!important;min-height:36px!important;border-radius:12px!important;font-size:.84rem!important;font-weight:600!important;box-shadow:none!important}
.st-key-dock_nav button[data-testid="stBaseButton-primary"]{background:#FFFFFF!important;border:none!important;color:#000000!important;min-height:36px!important;border-radius:12px!important;font-size:.84rem!important;font-weight:700!important;box-shadow:0 3px 8px rgba(0,0,0,.12)!important}
.st-key-dock_nav button[data-testid="stBaseButton-primary"] p{color:#000000!important}
.bento-kpi,.bento-box{background:#FFFFFF;border-radius:22px;padding:1.1rem 1.2rem;margin-bottom:.9rem;box-shadow:0 2px 14px rgba(0,0,0,.035)}
.bk-lbl,.bk-sub{font-size:.76rem;font-weight:600;color:#8E8E93}
.bk-val{font-size:1.95rem;font-weight:700;color:#000;letter-spacing:-.03em;line-height:1.08;margin:4px 0}
.bento-hdr{font-size:1.05rem;font-weight:700;color:#000;margin-bottom:.8rem}
.res-row{background:#F2F2F7;border-radius:15px;padding:.8rem 1rem;margin-bottom:.5rem;display:flex;justify-content:space-between;align-items:center}
.res-av{width:40px;height:40px;border-radius:50%;background:linear-gradient(180deg,#007AFF,#0056B3);color:#fff;font-weight:700;font-size:.9rem;display:flex;align-items:center;justify-content:center}
[data-testid^="stBaseButton"]{min-height:44px;border-radius:14px!important;font-weight:600!important}
[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"]{background:#007AFF!important;color:#fff!important;border:none!important}
[data-testid="stBaseButton-primary"] p,[data-testid="stBaseButton-primaryFormSubmit"] p{color:#fff!important}
[data-testid="stBaseButton-secondary"]{background:#F2F2F7!important;border:none!important;color:#007AFF!important}
[data-testid="stForm"]{background:#fff!important;border:none!important;border-radius:22px!important;padding:1.3rem!important;box-shadow:0 2px 14px rgba(0,0,0,.04)!important}
div[data-baseweb="input"],div[data-baseweb="textarea"],div[data-baseweb="select"]>div{background:#F2F2F7!important;border:1px solid transparent!important;border-radius:12px!important}
input,textarea{color:#000!important;-webkit-text-fill-color:#000!important}
.login-hero{background:linear-gradient(160deg,#1C1C1E,#2C2C2E);color:#fff;border-radius:26px;padding:2.4rem 2rem}
.login-panel{background:#fff;border-radius:26px;padding:2rem 1.8rem;box-shadow:0 8px 30px rgba(0,0,0,.06)}
.vacio{text-align:center;padding:1.8rem 1rem;border-radius:18px;background:#F2F2F7;color:#8E8E93}
.vacio b{display:block;color:#000;margin-bottom:.25rem}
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
    est_txt = "iCloud Activo" if conectado else "Modo Local"
    st.markdown(
        f"<div class='ios-nav'><div class='ios-left'><div class='ios-appicon'>♥</div>"
        f"<div><div class='ios-kicker'>{escape(marca)} · {escape(alias)} ({escape(rol)})</div>"
        f"<div class='ios-title'>{escape(pagina_txt or 'Resumen')}</div></div></div>"
        f"<span class='ios-pill {est_cls}'>● {est_txt}</span></div>",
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
        salir = bool(cols_top[-1].button("Salir", key="dock_salir", **KW))
        items_act = grupos.get(sec_act, [])
        if len(items_act) > 1:
            rejilla(items_act, "sub_", actual, columnas=min(len(items_act), 4))
    return salir
