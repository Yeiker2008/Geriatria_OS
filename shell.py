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
:root{--ink:#0B1F3A;--ink2:#475569;--line:#E2E8F0;--line2:#CBD5E1;--card:#FFFFFF;--acc:#0F9D7A;--navy:#0B1F3A;--r:16px;
--sh:0 4px 16px -2px rgba(11,31,58,.07),0 1px 3px rgba(11,31,58,.04)}
html{color-scheme:light}
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="collapsedControl"],
[data-testid="stSidebarNav"],header[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],footer{display:none!important}
.stApp{background:radial-gradient(circle at 12% 0%,#E2ECF8 0%,#F4F7FB 42%,#F8FAFC 100%)!important}
[data-testid="stMainBlockContainer"],.block-container{padding:.6rem 1.2rem 5rem!important;max-width:1240px}

/* ── Cabecera Glassmorphism fija ── */
.st-key-barra_top{position:sticky;top:.45rem;z-index:1000;background:rgba(255,255,255,.92);backdrop-filter:blur(10px);
border:1px solid rgba(203,213,225,.85);border-radius:16px;box-shadow:0 10px 25px -10px rgba(11,31,58,.18);margin:0 0 1rem;padding:.45rem .85rem}
.st-key-barra_top [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;align-items:center;gap:.7rem}
.st-key-barra_top [data-testid="stColumn"],.st-key-barra_top [data-testid="column"]{min-width:0!important;width:auto!important}
.st-key-barra_top [data-testid="stColumn"]:first-child,.st-key-barra_top [data-testid="column"]:first-child{flex:0 0 auto!important}
.st-key-barra_top [data-testid="stColumn"]:last-child,.st-key-barra_top [data-testid="column"]:last-child{flex:1 1 0!important}
.st-key-barra_top button{min-height:44px!important;padding:0 1rem!important;border-radius:12px!important;font-weight:800!important}
.gh{display:flex;align-items:center;justify-content:space-between;gap:.6rem;min-width:0}
.gh-main{min-width:0;display:flex;flex-direction:column;line-height:1.2}
.gh-brand{font-size:.68rem;letter-spacing:.08em;text-transform:uppercase;color:#0F9D7A;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.gh-page{font-size:1.08rem;font-weight:800;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.gh-meta{display:flex;align-items:center;gap:.7rem;flex:0 0 auto}
.gh-time{font-size:.76rem;color:var(--ink2);font-weight:600;white-space:nowrap}
.gh-pill{display:inline-flex;align-items:center;gap:.35rem;font-size:.74rem;font-weight:800;padding:.3rem .7rem;border-radius:999px;border:1px solid;white-space:nowrap}
.gh-pill i{width:8px;height:8px;border-radius:50%;background:currentColor;display:inline-block}
.gh-pill.ok{color:#065F46;background:#ECFDF5;border-color:#A7F3D0}
.gh-pill.crit{color:#991B1B;background:#FEF2F2;border-color:#FECACA}

/* ── Panel de Menú Ejecutivo ── */
.st-key-menu_panel{background:#FFFFFF;border:1px solid var(--line);border-top:4px solid #0B1F3A;border-radius:20px;
box-shadow:0 20px 40px -15px rgba(11,31,58,.2);padding:1.1rem 1.25rem 1.3rem;margin-bottom:1.2rem}
.mn-title{font-size:1.15rem;font-weight:800;color:var(--ink);margin-bottom:.1rem;display:flex;align-items:center;gap:.45rem}
.mn-sec{font-size:.72rem;font-weight:800;letter-spacing:.09em;text-transform:uppercase;color:#0F9D7A;margin:1rem 0 .45rem;
padding-bottom:.25rem;border-bottom:1px solid #F1F5F9}

/* ── Tarjetas de Navegación y Accesos Rápidos (App Launcher) ── */
.st-key-menu_panel button[data-testid="stBaseButton-secondary"],
.st-key-acciones_rapidas button[data-testid="stBaseButton-secondary"]{
  background:linear-gradient(180deg,#FFFFFF 0%,#F8FAFC 100%)!important;
  border:1px solid #E2E8F0!important;border-left:4px solid #0F9D7A!important;
  color:#0B1F3A!important;justify-content:flex-start!important;text-align:left!important;
  padding:.75rem 1rem!important;min-height:56px!important;border-radius:14px!important;
  box-shadow:0 2px 6px rgba(11,31,58,.04)!important;font-size:.96rem!important;font-weight:700!important}
.st-key-menu_panel button[data-testid="stBaseButton-secondary"]:hover,
.st-key-acciones_rapidas button[data-testid="stBaseButton-secondary"]:hover{
  background:#F0FDF9!important;border-color:#0F9D7A!important;transform:translateY(-2px);
  box-shadow:0 10px 20px -8px rgba(15,157,122,.28)!important}
.st-key-menu_panel button[data-testid="stBaseButton-primary"],
.st-key-acciones_rapidas button[data-testid="stBaseButton-primary"]{
  background:linear-gradient(135deg,#0B1F3A 0%,#16325C 100%)!important;border:none!important;
  border-left:4px solid #10B981!important;color:#FFFFFF!important;justify-content:flex-start!important;
  padding:.75rem 1rem!important;min-height:56px!important;border-radius:14px!important}

/* ── Rejilla responsiva ── */
@media(max-width:640px){
.st-key-menu_panel [data-testid="stHorizontalBlock"],.st-key-acciones_rapidas [data-testid="stHorizontalBlock"],
.st-key-kpis [data-testid="stHorizontalBlock"]{flex-wrap:wrap!important;gap:.55rem!important}
.st-key-menu_panel [data-testid="stColumn"],.st-key-acciones_rapidas [data-testid="stColumn"],.st-key-kpis [data-testid="stColumn"],
.st-key-menu_panel [data-testid="column"],.st-key-acciones_rapidas [data-testid="column"],.st-key-kpis [data-testid="column"]{
flex:1 1 calc(50% - .55rem)!important;min-width:calc(50% - .55rem)!important;width:calc(50% - .55rem)!important}
.gh-time,.gh-pill span{display:none}
[data-testid="stMainBlockContainer"],.block-container{padding:.45rem .75rem 5rem!important}}

/* ── Inputs y formularios SaaS ── */
[data-testid="stWidgetLabel"] p,label{color:var(--ink)!important;font-weight:700!important;font-size:.88rem!important}
div[data-baseweb="input"],div[data-baseweb="textarea"],div[data-baseweb="select"]>div{background:#FFFFFF!important;
border:1.5px solid #CBD5E1!important;border-radius:12px!important;transition:all .15s ease}
div[data-baseweb="input"]:focus-within,div[data-baseweb="textarea"]:focus-within,div[data-baseweb="select"]>div:focus-within{
border-color:#0F9D7A!important;box-shadow:0 0 0 3px rgba(15,157,122,.16)!important}
input,textarea{color:var(--ink)!important;-webkit-text-fill-color:var(--ink)!important;font-size:15.5px!important}
div[data-baseweb="input"] input{min-height:44px}
div[data-baseweb="select"]>div{min-height:46px}

/* ── Botones primarios y tarjetas ── */
[data-testid^="stBaseButton"]{min-height:48px;border-radius:13px;font-weight:800;transition:all .15s ease}
[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"]{
background:linear-gradient(135deg,#0B1F3A 0%,#0F9D7A 100%)!important;color:#FFFFFF!important;border:none!important;
box-shadow:0 8px 20px -6px rgba(11,31,58,.35)!important}
[data-testid="stBaseButton-primary"] p,[data-testid="stBaseButton-primaryFormSubmit"] p{color:#FFFFFF!important}
[data-testid="stForm"]{border:1px solid var(--line)!important;border-radius:18px!important;background:#FFFFFF;box-shadow:var(--sh);padding:1.25rem}
[data-testid="stExpander"] details{border:1px solid var(--line)!important;border-radius:16px!important;background:#FFFFFF;box-shadow:var(--sh)}

/* ── Tarjeta de Login Premium ── */
.st-key-login_card{background:#FFFFFF;border:1px solid #E2E8F0;border-top:6px solid #0B1F3A;border-radius:24px;
box-shadow:0 24px 48px -12px rgba(11,31,58,.16);padding:2rem 1.8rem 1.6rem;margin-top:.8rem}
.login-badge{display:inline-block;background:#ECFDF5;color:#047857;border:1px solid #A7F3D0;font-size:.72rem;font-weight:800;
letter-spacing:.08em;text-transform:uppercase;padding:4px 12px;border-radius:999px;margin-bottom:8px}
.login-logo{width:64px;height:64px;margin:0 auto 10px;border-radius:18px;background:linear-gradient(135deg,#0B1F3A 0%,#0F9D7A 100%);
display:flex;align-items:center;justify-content:center;font-size:2rem;color:#fff;box-shadow:0 12px 24px -8px rgba(15,157,122,.5)}
.login-sub{text-align:center;color:#64748B;font-size:.9rem;margin:-4px 0 16px}
.vacio{text-align:center;padding:1.8rem 1rem;border:1.5px dashed var(--line2);border-radius:18px;background:#FFFFFF;color:var(--ink2);margin:.6rem 0 1rem}
.vacio b{display:block;color:var(--ink);font-size:1.05rem;margin-bottom:.25rem}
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
