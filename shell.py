# -*- coding: utf-8 -*-
"""
GERIATRÍA OS · Capa de presentación (shell)
- Un único sistema de navegación: cabecera ligera + panel de menú (sin barra lateral).
- Tema claro con buen contraste, objetivos táctiles grandes y diseño mobile-first.
- No toca la lógica de datos: solo estilos, cabecera, menú y componentes visuales.

Importar DESPUÉS de st.set_page_config().
"""
from datetime import datetime, timedelta, timezone
from html import escape

import streamlit as st

from ui import KW

TZ_UTC5 = timezone(timedelta(hours=-5))

ETIQUETA_SECCION = {
    "Hub": "Inicio",
    "Enfermeria": "Enfermería",
    "Cocina": "Cocina",
    "Aseo": "Servicios generales",
    "Familias": "Familias",
    "Admin": "Administración",
    "Owner": "Panel de propietarios",
}
ORDEN_SECCIONES = ["Hub", "Enfermeria", "Cocina", "Aseo", "Familias", "Admin", "Owner"]


def ahora_utc5():
    return datetime.now(TZ_UTC5)


# ══════════════════════════════════════════════════════════════
# CSS: capa sobria que se aplica ENCIMA de ui.inyectar_css()
# ══════════════════════════════════════════════════════════════
_CSS = """
:root{--ink:#0B1F3A;--ink2:#475569;--line:#E2E8F0;--line2:#CBD5E1;--card:#FFFFFF;--acc:#2563EB;--r:14px;
--sh:0 1px 2px rgba(15,23,42,.06),0 4px 14px rgba(15,23,42,.05)}
html{color-scheme:light}
/* ── Un solo menú: la barra lateral y la barra nativa desaparecen por completo ── */
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="collapsedControl"],
[data-testid="stSidebarNav"],header[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],footer{display:none!important}
[data-testid="stMainBlockContainer"],.block-container{padding:.5rem 1rem 5rem!important;max-width:1180px}
/* ── Cabecera ligera y fija ── */
.st-key-barra_top{position:sticky;top:0;z-index:1000;background:rgba(255,255,255,.97);border-bottom:1px solid var(--line);
box-shadow:var(--sh);margin:0 -1rem .8rem;padding:.4rem 1rem}
.st-key-barra_top [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;align-items:center;gap:.6rem}
.st-key-barra_top [data-testid="stColumn"],.st-key-barra_top [data-testid="column"]{min-width:0!important;width:auto!important}
.st-key-barra_top [data-testid="stColumn"]:first-child,.st-key-barra_top [data-testid="column"]:first-child{flex:0 0 auto!important}
.st-key-barra_top [data-testid="stColumn"]:last-child,.st-key-barra_top [data-testid="column"]:last-child{flex:1 1 0!important}
.st-key-barra_top button{min-height:44px;padding:0 .95rem;white-space:nowrap}
.gh{display:flex;align-items:center;justify-content:space-between;gap:.6rem;min-width:0}
.gh-main{min-width:0;display:flex;flex-direction:column;line-height:1.18}
.gh-brand{font-size:.7rem;letter-spacing:.05em;text-transform:uppercase;color:var(--ink2);font-weight:700;
white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.gh-page{font-size:1.05rem;font-weight:800;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.gh-meta{display:flex;align-items:center;gap:.7rem;flex:0 0 auto}
.gh-time{font-size:.78rem;color:var(--ink2);white-space:nowrap}
.gh-pill{display:inline-flex;align-items:center;gap:.35rem;font-size:.75rem;font-weight:700;padding:.28rem .65rem;
border-radius:999px;border:1px solid;white-space:nowrap}
.gh-pill i{width:8px;height:8px;border-radius:50%;background:currentColor;display:inline-block}
.gh-pill.ok{color:#166534;background:#F0FDF4;border-color:#BBF7D0}
.gh-pill.crit{color:#991B1B;background:#FEF2F2;border-color:#FECACA}
/* ── Panel de menú ── */
.st-key-menu_panel{background:var(--card);border:1px solid var(--line);border-radius:var(--r);box-shadow:var(--sh);
padding:.9rem 1rem 1rem;margin-bottom:1rem}
.mn-title{font-size:1.05rem;font-weight:800;color:var(--ink);margin-bottom:.1rem}
.mn-sec{font-size:.72rem;font-weight:800;letter-spacing:.07em;text-transform:uppercase;color:var(--ink2);margin:.8rem 0 .35rem}
/* ── Rejillas de botones: 3 por fila en PC, 2 por fila en celular ── */
@media(max-width:640px){
.st-key-menu_panel [data-testid="stHorizontalBlock"],.st-key-acciones_rapidas [data-testid="stHorizontalBlock"],
.st-key-kpis [data-testid="stHorizontalBlock"]{flex-wrap:wrap!important;gap:.5rem!important}
.st-key-menu_panel [data-testid="stColumn"],.st-key-acciones_rapidas [data-testid="stColumn"],.st-key-kpis [data-testid="stColumn"],
.st-key-menu_panel [data-testid="column"],.st-key-acciones_rapidas [data-testid="column"],.st-key-kpis [data-testid="column"]{
flex:1 1 calc(50% - .5rem)!important;min-width:calc(50% - .5rem)!important;width:calc(50% - .5rem)!important}
.st-key-barra_top{margin:0 -.75rem .6rem;padding:.35rem .75rem}
.gh-time,.gh-pill span{display:none}
h1{font-size:1.5rem!important}h2{font-size:1.25rem!important}h3{font-size:1.1rem!important}
[data-testid="stMainBlockContainer"],.block-container{padding:.4rem .75rem 5rem!important}}
/* ── Campos legibles siempre (16px evita el zoom automático de iOS) ── */
[data-testid="stWidgetLabel"] p,label{color:var(--ink)!important;font-weight:600}
div[data-baseweb="input"],div[data-baseweb="textarea"],div[data-baseweb="select"]>div{background:#FFFFFF!important;
border:1px solid var(--line2)!important;border-radius:10px!important}
div[data-baseweb="base-input"]{background:#FFFFFF!important}
div[data-baseweb="input"]:focus-within,div[data-baseweb="textarea"]:focus-within,div[data-baseweb="select"]>div:focus-within{
border-color:var(--acc)!important;box-shadow:0 0 0 3px rgba(37,99,235,.18)!important}
input,textarea{color:var(--ink)!important;-webkit-text-fill-color:var(--ink)!important;font-size:16px!important}
div[data-baseweb="input"] input{min-height:44px}
div[data-baseweb="select"]>div{min-height:46px}
div[data-baseweb="select"] div,div[data-baseweb="select"] span{color:var(--ink)}
input::placeholder,textarea::placeholder{color:#64748B!important;-webkit-text-fill-color:#64748B!important;opacity:1}
div[data-baseweb="popover"] [role="listbox"],div[data-baseweb="popover"] ul{background:#FFFFFF!important}
div[data-baseweb="popover"] li,div[data-baseweb="popover"] [role="option"]{color:var(--ink)!important;min-height:44px}
div[data-baseweb="popover"] [role="option"]:hover,div[data-baseweb="popover"] [aria-selected="true"]{background:#EFF6FF!important}
[data-testid="stCheckbox"] label,[data-testid="stRadio"] label{min-height:40px;align-items:center}
/* ── Botones con buen tamaño táctil y respuesta inmediata ── */
[data-testid^="stBaseButton"]{min-height:48px;border-radius:12px;font-weight:700;
transition:transform .08s ease,box-shadow .15s ease,background-color .15s ease}
[data-testid="stBaseButton-secondary"]{background:#FFFFFF;color:var(--ink);border:1px solid var(--line2)}
[data-testid="stBaseButton-secondary"]:hover{background:#F1F5F9;border-color:#94A3B8}
[data-testid="stBaseButton-primary"] p,[data-testid="stBaseButton-primary"]{color:#FFFFFF}
[data-testid^="stBaseButton"]:active{transform:scale(.98)}
:focus-visible{outline:2px solid var(--acc)!important;outline-offset:2px}
/* ── Tarjetas, pestañas, tablas ── */
[data-testid="stForm"]{border:1px solid var(--line)!important;border-radius:var(--r)!important;background:#FFFFFF;
box-shadow:var(--sh);padding:1rem}
[data-testid="stExpander"] details{border:1px solid var(--line)!important;border-radius:var(--r)!important;background:#FFFFFF;box-shadow:var(--sh)}
[data-testid="stAlert"]{border-radius:12px}
[data-baseweb="tab-list"]{overflow-x:auto;gap:.25rem}
button[data-baseweb="tab"]{min-height:44px;padding:0 .9rem;white-space:nowrap}
[data-testid="stDataFrame"],[data-testid="stTable"]{max-width:100%;overflow-x:auto}
.stMarkdown table{display:block;max-width:100%;overflow-x:auto}
/* ── Estado vacío y login ── */
.vacio{text-align:center;padding:1.6rem 1rem;border:1.5px dashed var(--line2);border-radius:var(--r);background:#FFFFFF;color:var(--ink2);margin:.5rem 0 1rem}
.vacio b{display:block;color:var(--ink);font-size:1.05rem;margin-bottom:.25rem}
.st-key-login_card{background:#FFFFFF;border:1px solid var(--line);border-radius:18px;box-shadow:var(--sh);padding:1.2rem 1.1rem}
@media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
"""


def inyectar_tema():
    css = "\n".join(l.strip() for l in _CSS.splitlines() if l.strip())   # sin líneas en blanco: Markdown no lo corta
    st.markdown(f"<style>\n{css}\n</style>", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# Utilidades
# ══════════════════════════════════════════════════════════════
def contenedor(key, **kw):
    """Contenedor con clave (para poder darle estilo). Cae a uno normal en versiones antiguas."""
    try:
        return st.container(key=key, **kw)
    except TypeError:
        return st.container(**kw)


def ir(clave):
    """Callback de navegación: cambia de página y cierra el menú (sin pasos extra)."""
    st.session_state.pagina = clave
    st.session_state.menu_abierto = False


def _alternar_menu():
    st.session_state.menu_abierto = not st.session_state.get("menu_abierto", False)


def rejilla(items, prefijo, actual=None, columnas=3):
    """Botones en rejilla (3 por fila en PC, 2 en celular). items = [(clave, icono, nombre)]."""
    for i in range(0, len(items), columnas):
        cols = st.columns(columnas)
        for col, (clave, icono, nombre) in zip(cols, items[i:i + columnas]):
            col.button(f"{icono}  {nombre}", key=f"{prefijo}{clave}", on_click=ir, args=(clave,),
                       type="primary" if actual == clave else "secondary", **KW)


def vacio(titulo, texto):
    st.markdown(f"<div class='vacio'><b>{escape(titulo)}</b>{escape(texto)}</div>", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# Cabecera ligera (nombre, página, usuario/rol, estado de conexión)
# ══════════════════════════════════════════════════════════════
def cabecera(pagina_txt, marca, alias, rol, conectado):
    abierto = st.session_state.get("menu_abierto", False)
    with contenedor("barra_top"):
        c1, c2 = st.columns([1, 6])
        c1.button("✕ Cerrar" if abierto else "☰ Menú", key="btn_menu", on_click=_alternar_menu,
                  type="primary" if abierto else "secondary", **KW)
        estado = ("ok", "Conectado") if conectado else ("crit", "Modo local")
        c2.markdown(
            f"<div class='gh'><div class='gh-main'>"
            f"<div class='gh-brand'>Geriatría OS · {escape(alias)} ({escape(rol)})</div>"
            f"<div class='gh-page'>{escape(pagina_txt)}</div></div>"
            f"<div class='gh-meta'><span class='gh-time'>{escape(marca)} · {ahora_utc5().strftime('%d/%m %H:%M')} UTC-5</span>"
            f"<span class='gh-pill {estado[0]}' title='{estado[1]}'><i></i><span>{estado[1]}</span></span></div></div>",
            unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# Panel de menú único (se abre/cierra desde la cabecera; nunca queda atrapado)
# ══════════════════════════════════════════════════════════════
def panel_menu(paginas, actual, sec_de, es_owner):
    """Dibuja el menú si está abierto. Devuelve True si se pulsó 'Cerrar sesión'."""
    if not st.session_state.get("menu_abierto", False):
        return False
    grupos = {}
    for clave, icono, nombre in paginas:
        sec = "Owner" if es_owner else ("Hub" if clave == "Hub" else sec_de.get(clave, "Admin"))
        grupos.setdefault(sec, []).append((clave, icono, nombre))
    with contenedor("menu_panel"):
        st.markdown("<div class='mn-title'>Menú</div>", unsafe_allow_html=True)
        for sec in ORDEN_SECCIONES:
            if sec in grupos:
                st.markdown(f"<div class='mn-sec'>{ETIQUETA_SECCION[sec]}</div>", unsafe_allow_html=True)
                rejilla(grupos[sec], "nav_", actual)
        st.markdown("<div class='mn-sec'>Sesión</div>", unsafe_allow_html=True)
        return bool(st.button("🚪  Cerrar sesión", key="nav_salir", **KW))
