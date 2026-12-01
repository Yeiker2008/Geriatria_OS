# -*- coding: utf-8 -*-
"""
GERIATRÍA OS · Capa de presentación (shell) · Edición "Aurora Glass"

- Misma API pública que la versión anterior (no se rompe ningún import de app.py / vistas):
  ETIQUETA_SECCION, ORDEN_SECCIONES, ahora_utc5, inyectar_tema, contenedor, ir, rejilla,
  vacio, cabecera, panel_menu   (+ nuevo, opcional: marca_login)
- Un único sistema de navegación: cabecera de cristal + panel de menú (sin barra lateral).
- Paleta única inspirada en el logo: Esmeralda → Cian → Índigo, sobre fondo aurora con latido (ECG).
- No toca la lógica de datos: solo estilos, cabecera, menú y componentes visuales.
Importar DESPUÉS de st.set_page_config().
"""
import base64
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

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
# Logo (assets/logo_icono*.png junto a este archivo; si falta, cae a un emoji)
# ══════════════════════════════════════════════════════════════
_ASSETS = Path(__file__).resolve().parent / "assets"


@st.cache_resource(show_spinner=False)
def _logo_b64(nombre="logo_icono_sm.png"):
    try:
        return base64.b64encode((_ASSETS / nombre).read_bytes()).decode()
    except Exception:
        return ""


def _logo_html(clase, nombre="logo_icono_sm.png"):
    b = _logo_b64(nombre)
    if b:
        return f"<img class='{clase}' src='data:image/png;base64,{b}' alt='Geriatría OS'/>"
    return f"<span class='{clase} fallback'>🫀</span>"


# ══════════════════════════════════════════════════════════════
# SVG de fondo (corazón + latido) codificados para data-URI
# ══════════════════════════════════════════════════════════════
_SVG_CORAZON = (
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100' fill='none' stroke-linecap='round' stroke-linejoin='round'%3E"
    "%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='1' y2='1'%3E%3Cstop offset='0' stop-color='%2312C48B'/%3E"
    "%3Cstop offset='.55' stop-color='%2314B4E0'/%3E%3Cstop offset='1' stop-color='%23243B8F'/%3E%3C/linearGradient%3E%3C/defs%3E"
    "%3Ccircle cx='50' cy='50' r='47' stroke='url(%23g)' stroke-width='3' stroke-dasharray='230 66'/%3E"
    "%3Cpath d='M50 80C24 60 14 47 14 36C14 26 21 20 30 20C38 20 45 24 50 31C55 24 62 20 70 20C79 20 86 26 86 36C86 47 76 60 50 80Z' stroke='url(%23g)' stroke-width='3.5'/%3E"
    "%3Cpath d='M14 52H36L43 38L52 66L59 46L64 52H86' stroke='url(%23g)' stroke-width='3.5'/%3E%3C/svg%3E"
)
_SVG_ECG = (
    "%3Csvg xmlns='http://www.w3.org/2000/svg' width='800' height='120' viewBox='0 0 800 120' fill='none' stroke-linecap='round' stroke-linejoin='round'%3E"
    "%3Cpath d='M0 60H250L275 60L292 24L318 100L340 40L356 60H560L585 60L602 30L626 92L646 46L660 60H800' stroke='%2314B4E0' stroke-width='2.5'/%3E%3C/svg%3E"
)

# ══════════════════════════════════════════════════════════════
# CSS: "Aurora Glass" (se aplica ENCIMA de ui.inyectar_css())
# ══════════════════════════════════════════════════════════════
_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
:root{--ink:#0A1A33;--ink2:#4B5B77;--line:rgba(10,26,51,.10);--line2:rgba(10,26,51,.18);
--em:#12C48B;--cy:#14B4E0;--ix:#243B8F;--night:#0A1A33;--acc:#14B4E0;--r:18px;
--grad:linear-gradient(135deg,#12C48B 0%,#14B4E0 52%,#243B8F 100%);
--glass:rgba(255,255,255,.72);--glass-brd:rgba(255,255,255,.9);
--sh:0 1px 2px rgba(10,26,51,.05),0 10px 30px rgba(20,120,170,.10);
--sh-hi:0 2px 4px rgba(10,26,51,.06),0 18px 44px rgba(20,150,200,.22);
--font:'Plus Jakarta Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif}
html{color-scheme:light}
html,body,.stApp,[data-testid="stAppViewContainer"],button,input,textarea,select{font-family:var(--font)!important}
/* ── Fondo aurora animada + latido ECG + corazón de marca ── */
.stApp{color:var(--ink);background:radial-gradient(1100px 700px at 6% -8%,rgba(18,196,139,.30),transparent 60%),
radial-gradient(1000px 720px at 100% 0%,rgba(20,180,224,.32),transparent 58%),
radial-gradient(950px 800px at 88% 112%,rgba(36,59,143,.26),transparent 60%),
radial-gradient(800px 620px at 0% 100%,rgba(20,180,224,.16),transparent 60%),
linear-gradient(180deg,#F5FBFD 0%,#E9F2F8 100%);background-attachment:fixed}
.stApp::before{content:"";position:fixed;inset:-15%;z-index:0;pointer-events:none;
background:radial-gradient(420px 420px at 20% 30%,rgba(18,196,139,.20),transparent 70%),
radial-gradient(520px 520px at 80% 25%,rgba(20,180,224,.20),transparent 70%),
radial-gradient(480px 480px at 60% 85%,rgba(36,59,143,.16),transparent 70%);
filter:blur(30px);animation:gos-drift 26s ease-in-out infinite alternate}
.stApp::after{content:"";position:fixed;inset:0;z-index:0;pointer-events:none;opacity:.10;
background-image:url("data:image/svg+xml;utf8,__HEART__"),url("data:image/svg+xml;utf8,__ECG__");
background-repeat:no-repeat,repeat-x;background-position:right -90px bottom -90px,left bottom 36px;
background-size:560px 560px,800px 120px;animation:gos-ecg 40s linear infinite}
[data-testid="stAppViewContainer"],[data-testid="stMain"],[data-testid="stBottom"]>div{background:transparent!important}
[data-testid="stAppViewContainer"]{position:relative;z-index:1}
@keyframes gos-drift{0%{transform:translate3d(-2%,-1%,0) scale(1)}100%{transform:translate3d(3%,2%,0) scale(1.08)}}
@keyframes gos-ecg{0%{background-position:right -90px bottom -90px,0 bottom 36px}100%{background-position:right -90px bottom -90px,-800px bottom 36px}}
@keyframes gos-up{0%{opacity:0;transform:translateY(14px)}100%{opacity:1;transform:none}}
@keyframes gos-pulse{0%{box-shadow:0 0 0 0 currentColor}70%{box-shadow:0 0 0 8px transparent}100%{box-shadow:0 0 0 0 transparent}}
@keyframes gos-float{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
/* ── Un solo menú: sin barra lateral ni barra nativa ── */
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="collapsedControl"],
[data-testid="stSidebarNav"],header[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],footer{display:none!important}
[data-testid="stMainBlockContainer"],.block-container{padding:.5rem 1rem 5rem!important;max-width:1180px;animation:gos-up .55s cubic-bezier(.2,.8,.2,1) both}
h1,h2,h3,h4{color:var(--ink);font-weight:800;letter-spacing:-.02em}
h1{font-size:2rem}
a{color:var(--ix)}
/* ── Cabecera de cristal ── */
.st-key-barra_top{position:sticky;top:.4rem;z-index:1000;background:var(--glass);backdrop-filter:blur(22px) saturate(1.6);
-webkit-backdrop-filter:blur(22px) saturate(1.6);border:1px solid var(--glass-brd);border-radius:20px;
box-shadow:var(--sh-hi);margin:0 0 1rem;padding:.5rem .8rem}
.st-key-barra_top::after{content:"";position:absolute;left:18px;right:18px;bottom:-1px;height:2px;border-radius:2px;background:var(--grad);opacity:.85}
.st-key-barra_top [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;align-items:center;gap:.7rem}
.st-key-barra_top [data-testid="stColumn"],.st-key-barra_top [data-testid="column"]{min-width:0!important;width:auto!important}
.st-key-barra_top [data-testid="stColumn"]:first-child,.st-key-barra_top [data-testid="column"]:first-child{flex:0 0 auto!important}
.st-key-barra_top [data-testid="stColumn"]:last-child,.st-key-barra_top [data-testid="column"]:last-child{flex:1 1 0!important}
.st-key-barra_top button{min-height:46px;padding:0 1.05rem;white-space:nowrap}
.gh{display:flex;align-items:center;justify-content:space-between;gap:.8rem;min-width:0}
.gh-left{display:flex;align-items:center;gap:.75rem;min-width:0}
.gh-logo{width:44px;height:44px;border-radius:13px;flex:0 0 auto;box-shadow:0 6px 18px rgba(20,180,224,.45);animation:gos-float 5s ease-in-out infinite}
.gh-logo.fallback{display:inline-flex;align-items:center;justify-content:center;background:var(--grad);font-size:1.4rem}
.gh-main{min-width:0;display:flex;flex-direction:column;line-height:1.18}
.gh-brand{font-size:.68rem;letter-spacing:.08em;text-transform:uppercase;color:var(--ink2);font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.gh-brand b{background:var(--grad);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;color:transparent}
.gh-page{font-size:1.15rem;font-weight:800;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;letter-spacing:-.02em}
.gh-meta{display:flex;align-items:center;gap:.7rem;flex:0 0 auto}
.gh-time{font-size:.78rem;color:var(--ink2);white-space:nowrap;font-weight:600}
.gh-pill{display:inline-flex;align-items:center;gap:.4rem;font-size:.75rem;font-weight:700;padding:.32rem .75rem;border-radius:999px;border:1px solid;white-space:nowrap}
.gh-pill i{width:8px;height:8px;border-radius:50%;background:currentColor;display:inline-block;animation:gos-pulse 2s infinite}
.gh-pill.ok{color:#047857;background:rgba(18,196,139,.12);border-color:rgba(18,196,139,.35)}
.gh-pill.crit{color:#B91C1C;background:rgba(239,68,68,.10);border-color:rgba(239,68,68,.35)}
/* ── Panel de menú (tarjeta de cristal con tiles) ── */
.st-key-menu_panel{background:var(--glass);backdrop-filter:blur(22px) saturate(1.5);-webkit-backdrop-filter:blur(22px) saturate(1.5);
border:1px solid var(--glass-brd);border-radius:24px;box-shadow:var(--sh-hi);padding:1.1rem 1.2rem 1.2rem;margin-bottom:1.2rem;animation:gos-up .35s cubic-bezier(.2,.8,.2,1) both}
.mn-title{font-size:1.25rem;font-weight:800;color:var(--ink);letter-spacing:-.02em}
.mn-sec{display:flex;align-items:center;gap:.5rem;font-size:.7rem;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:var(--ink2);margin:1rem 0 .45rem}
.mn-sec::before{content:"";width:18px;height:4px;border-radius:4px;background:var(--grad)}
.st-key-menu_panel button{min-height:60px;justify-content:flex-start;text-align:left;padding:0 1rem;font-size:.95rem}
/* ── Rejillas: 3 por fila en PC, 2 en celular ── */
@media(max-width:640px){
.st-key-menu_panel [data-testid="stHorizontalBlock"],.st-key-acciones_rapidas [data-testid="stHorizontalBlock"],
.st-key-kpis [data-testid="stHorizontalBlock"]{flex-wrap:wrap!important;gap:.5rem!important}
.st-key-menu_panel [data-testid="stColumn"],.st-key-acciones_rapidas [data-testid="stColumn"],.st-key-kpis [data-testid="stColumn"],
.st-key-menu_panel [data-testid="column"],.st-key-acciones_rapidas [data-testid="column"],.st-key-kpis [data-testid="column"]{
flex:1 1 calc(50% - .5rem)!important;min-width:calc(50% - .5rem)!important;width:calc(50% - .5rem)!important}
.st-key-barra_top{top:.25rem;border-radius:16px;padding:.4rem .6rem}
.gh-time,.gh-pill span,.gh-brand{display:none}
.gh-logo{width:38px;height:38px}
h1{font-size:1.55rem!important}h2{font-size:1.25rem!important}h3{font-size:1.1rem!important}
[data-testid="stMainBlockContainer"],.block-container{padding:.3rem .7rem 5rem!important}}
/* ── Campos: cristal claro, foco con halo cian (16px evita zoom en iOS) ── */
[data-testid="stWidgetLabel"] p,label{color:var(--ink)!important;font-weight:600}
div[data-baseweb="input"],div[data-baseweb="textarea"],div[data-baseweb="select"]>div{background:rgba(255,255,255,.92)!important;
border:1px solid var(--line2)!important;border-radius:14px!important;transition:border-color .2s,box-shadow .2s}
div[data-baseweb="base-input"]{background:transparent!important}
div[data-baseweb="input"]:hover,div[data-baseweb="textarea"]:hover,div[data-baseweb="select"]>div:hover{border-color:var(--cy)!important}
div[data-baseweb="input"]:focus-within,div[data-baseweb="textarea"]:focus-within,div[data-baseweb="select"]>div:focus-within{
border-color:var(--cy)!important;box-shadow:0 0 0 4px rgba(20,180,224,.20)!important}
input,textarea{color:var(--ink)!important;-webkit-text-fill-color:var(--ink)!important;font-size:16px!important}
div[data-baseweb="input"] input{min-height:46px}
div[data-baseweb="select"]>div{min-height:48px}
div[data-baseweb="select"] div,div[data-baseweb="select"] span{color:var(--ink)}
input::placeholder,textarea::placeholder{color:#7A8AA3!important;-webkit-text-fill-color:#7A8AA3!important;opacity:1}
div[data-baseweb="popover"] [role="listbox"],div[data-baseweb="popover"] ul{background:#FFFFFF!important;border-radius:14px}
div[data-baseweb="popover"] li,div[data-baseweb="popover"] [role="option"]{color:var(--ink)!important;min-height:44px}
div[data-baseweb="popover"] [role="option"]:hover,div[data-baseweb="popover"] [aria-selected="true"]{background:rgba(20,180,224,.12)!important}
[data-testid="stCheckbox"] label,[data-testid="stRadio"] label{min-height:40px;align-items:center}
/* ── Botones super interactivos ── */
[data-testid^="stBaseButton"]{position:relative;overflow:hidden;min-height:50px;border-radius:15px;font-weight:700;letter-spacing:-.005em;
transition:transform .18s cubic-bezier(.2,.8,.2,1),box-shadow .25s ease,background-position .5s ease,border-color .2s ease,background-color .2s ease}
[data-testid="stBaseButton-secondary"]{background:rgba(255,255,255,.80);color:var(--ink);border:1px solid var(--line2);box-shadow:0 1px 2px rgba(10,26,51,.05)}
[data-testid="stBaseButton-secondary"]:hover{background:#FFFFFF;border-color:var(--cy);color:var(--ix);transform:translateY(-3px);box-shadow:0 12px 26px rgba(20,180,224,.25)}
[data-testid="stBaseButton-primary"]{background:var(--grad)!important;background-size:170% 170%!important;background-position:0% 50%;border:0!important;
box-shadow:0 8px 22px rgba(20,150,210,.38),inset 0 1px 0 rgba(255,255,255,.35)}
[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primary"] p{color:#FFFFFF!important}
[data-testid="stBaseButton-primary"]:hover{background-position:100% 50%!important;transform:translateY(-3px) scale(1.015);box-shadow:0 16px 34px rgba(20,150,210,.50),inset 0 1px 0 rgba(255,255,255,.4)}
[data-testid^="stBaseButton"]::after{content:"";position:absolute;top:0;left:-70%;width:45%;height:100%;pointer-events:none;
background:linear-gradient(100deg,transparent,rgba(255,255,255,.55),transparent);transform:skewX(-20deg);transition:left .6s ease}
[data-testid^="stBaseButton"]:hover::after{left:130%}
[data-testid^="stBaseButton"]:active{transform:translateY(0) scale(.97)}
:focus-visible{outline:3px solid rgba(20,180,224,.55)!important;outline-offset:2px}
/* ── Tarjetas, métricas, formularios, pestañas, tablas ── */
[data-testid="stForm"]{border:1px solid var(--glass-brd)!important;border-radius:var(--r)!important;background:var(--glass);
backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);box-shadow:var(--sh);padding:1.1rem}
[data-testid="stExpander"] details{border:1px solid var(--glass-brd)!important;border-radius:var(--r)!important;background:var(--glass);
backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);box-shadow:var(--sh);transition:box-shadow .25s,transform .25s}
[data-testid="stExpander"] details:hover{box-shadow:var(--sh-hi)}
[data-testid="stExpander"] summary{font-weight:700}
[data-testid="stMetric"]{position:relative;background:var(--glass);border:1px solid var(--glass-brd);border-radius:var(--r);padding:1rem 1.1rem;
box-shadow:var(--sh);backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);overflow:hidden;transition:transform .25s cubic-bezier(.2,.8,.2,1),box-shadow .25s}
[data-testid="stMetric"]::before{content:"";position:absolute;left:0;top:0;bottom:0;width:5px;background:var(--grad)}
[data-testid="stMetric"]:hover{transform:translateY(-4px);box-shadow:var(--sh-hi)}
[data-testid="stMetricValue"]{font-weight:800;letter-spacing:-.03em;color:var(--ink)}
[data-testid="stMetricLabel"] p{color:var(--ink2);font-weight:700}
[data-testid="stAlert"]{border-radius:16px;border:1px solid var(--glass-brd);backdrop-filter:blur(10px)}
[data-baseweb="tab-list"]{overflow-x:auto;gap:.35rem;background:rgba(255,255,255,.55);padding:.35rem;border-radius:16px;border:1px solid var(--glass-brd)}
button[data-baseweb="tab"]{min-height:44px;padding:0 1rem;white-space:nowrap;border-radius:12px;font-weight:700;color:var(--ink2);transition:all .2s ease}
button[data-baseweb="tab"]:hover{background:rgba(20,180,224,.10);color:var(--ix)}
button[data-baseweb="tab"][aria-selected="true"]{background:var(--grad);color:#FFFFFF!important;box-shadow:0 6px 16px rgba(20,150,210,.35)}
[data-baseweb="tab-highlight"],[data-baseweb="tab-border"]{display:none!important}
[data-testid="stDataFrame"],[data-testid="stTable"]{max-width:100%;overflow-x:auto;border-radius:var(--r);box-shadow:var(--sh)}
.stMarkdown table{display:block;max-width:100%;overflow-x:auto}
[data-testid="stProgress"] [role="progressbar"]>div{background:var(--grad)!important}
hr{border:0;height:1px;background:linear-gradient(90deg,transparent,var(--line2),transparent)}
::-webkit-scrollbar{width:10px;height:10px}::-webkit-scrollbar-thumb{background:linear-gradient(var(--em),var(--cy));border-radius:10px}
/* ── Estado vacío ── */
.vacio{text-align:center;padding:1.8rem 1rem;border:1.5px dashed var(--line2);border-radius:var(--r);background:var(--glass);color:var(--ink2);margin:.5rem 0 1rem}
.vacio b{display:block;color:var(--ink);font-size:1.08rem;margin-bottom:.25rem}
/* ── Login / marca ── */
.st-key-login_card{background:var(--glass);backdrop-filter:blur(26px) saturate(1.6);-webkit-backdrop-filter:blur(26px) saturate(1.6);
border:1px solid var(--glass-brd);border-radius:26px;box-shadow:var(--sh-hi);padding:1.4rem 1.3rem;animation:gos-up .6s cubic-bezier(.2,.8,.2,1) both}
.gos-hero{display:flex;flex-direction:column;align-items:center;text-align:center;gap:.6rem;margin:1.2rem 0 1.2rem}
.gos-hero-logo{width:112px;height:112px;border-radius:30px;box-shadow:0 18px 50px rgba(20,150,210,.50);animation:gos-float 5s ease-in-out infinite}
.gos-hero-logo.fallback{display:inline-flex;align-items:center;justify-content:center;background:var(--grad);font-size:3rem}
.gos-hero-name{font-size:2.3rem;font-weight:800;letter-spacing:-.04em;color:var(--ink);line-height:1}
.gos-hero-os{display:inline-block;margin-left:.4rem;padding:.12rem .7rem;border-radius:999px;background:var(--cy);color:#fff;font-size:1.4rem;font-weight:800;vertical-align:middle}
.gos-hero-tag{color:var(--ink2);font-weight:600;font-size:.95rem}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important;animation:none!important}}
"""


_EXTRA_IOS = """@media(max-width:680px){[data-testid='stMainBlockContainer'],.block-container{padding:.5rem .7rem 4rem!important}[data-testid='stHorizontalBlock']:has(.bento-kpi),[data-testid='stHorizontalBlock']:has([class*='st-key-qa_']){flex-wrap:wrap!important;gap:.55rem!important}[data-testid='stHorizontalBlock']:has(.bento-kpi)>[data-testid='stColumn'],[data-testid='stHorizontalBlock']:has([class*='st-key-qa_'])>[data-testid='stColumn']{flex:1 1 calc(50% - .55rem)!important;min-width:calc(50% - .55rem)!important;width:calc(50% - .55rem)!important}.bento-kpi{padding:11px 13px!important}.bk-val{font-size:1.55rem!important}.login-hero{padding:1.4rem 1.2rem!important;border-radius:18px!important}.login-hero h1{font-size:1.35rem!important}.login-panel{padding:1.3rem 1.1rem!important;border-radius:18px!important}}.bento-kpi{background:#FFFFFF!important;border:1px solid #E2E8F0!important;border-radius:18px!important;padding:14px 18px!important;box-shadow:0 4px 14px rgba(15,23,42,.05)!important;margin-bottom:8px!important}.bk-lbl{font-size:.78rem!important;font-weight:700!important;color:#64748B!important;text-transform:uppercase;letter-spacing:.03em}.bk-val{font-size:1.95rem!important;font-weight:800!important;color:#0B132B!important;line-height:1.1!important;margin:4px 0!important}.bk-sub{font-size:.78rem!important;color:#64748B!important;font-weight:500!important}button[data-testid='stBaseButton-secondary']{background:#FFFFFF!important;border:1px solid #E2E8F0!important;border-radius:14px!important;box-shadow:0 3px 10px rgba(15,23,42,.04)!important;color:#0B132B!important;font-weight:700!important;min-height:48px!important}button[data-testid='stBaseButton-secondary']:hover{border-color:#007AFF!important;color:#007AFF!important;transform:translateY(-1px)}.res-row{background:#FFFFFF;border:1px solid #E2E8F0;border-radius:16px;padding:12px 16px;margin-bottom:8px;display:flex;justify-content:space-between;align-items:center;box-shadow:0 2px 10px rgba(15,23,42,.04)}.res-av{width:42px;height:42px;border-radius:50%;background:linear-gradient(135deg,#007AFF,#0F9D7A);color:#FFFFFF;font-weight:800;font-size:.95rem;display:flex;align-items:center;justify-content:center;flex:0 0 auto}.login-hero{background:linear-gradient(155deg,#0B132B 0%,#1C2541 100%)!important;color:#FFFFFF!important;border-radius:24px;padding:2.4rem 2rem;box-shadow:0 20px 40px rgba(11,19,43,.28)}.login-hero h1,.login-hero p,.login-hero div,.login-hero b{color:#FFFFFF!important}.login-panel{background:#FFFFFF!important;border:1px solid #E2E8F0;border-radius:24px;padding:2rem 1.8rem;box-shadow:0 8px 30px rgba(0,0,0,.06)}"""


_CSS += '\n/* === ESTILO 3D CLINICO + CINTAS DESLIZANTES (ESTILO VITALMARKET) === */\ndiv.stButton > button, div.stFormSubmitButton > button, div.stDownloadButton > button {\n    border-radius: 14px !important; font-weight: 700 !important; font-size: .83rem !important; padding: 6px 10px !important;\n    transition: transform .12s ease, box-shadow .12s ease !important;\n}\ndiv.stButton > button[kind="secondary"] {\n    background: #FFFFFF !important; color: #0A1A33 !important;\n    border: 1.5px solid #CBD5E1 !important; box-shadow: 0 4px 0 #CBD5E1 !important;\n}\ndiv.stButton > button[kind="secondary"]:active { transform: translateY(3px) !important; box-shadow: 0 1px 0 #CBD5E1 !important; }\ndiv.stButton > button[kind="primary"], div.stFormSubmitButton > button {\n    background: linear-gradient(135deg, #12C48B 0%, #14B4E0 100%) !important; color: #FFFFFF !important;\n    border: none !important; box-shadow: 0 4px 0 #0D9488 !important;\n}\ndiv.stButton > button[kind="primary"]:active { transform: translateY(3px) !important; box-shadow: 0 1px 0 #0D9488 !important; }\n.gos-rail { display: flex; flex-wrap: nowrap; overflow-x: auto; gap: 8px; padding: 6px 2px 10px 2px; scrollbar-width: none; }\n.gos-rail::-webkit-scrollbar { display: none; }\n.gos-pill3d {\n    flex: 0 0 auto; display: inline-flex; align-items: center; gap: 6px; padding: 8px 14px;\n    border-radius: 999px; background: rgba(255,255,255,.92); color: #0A1A33 !important;\n    font-size: .83rem; font-weight: 700; text-decoration: none !important; white-space: nowrap;\n    border: 1.5px solid #CBD5E1; box-shadow: 0 4px 0 #CBD5E1; transition: all .12s ease;\n}\n.gos-pill3d:active { transform: translateY(3px); box-shadow: 0 1px 0 #CBD5E1; }\n.gos-pill3d.act {\n    background: linear-gradient(135deg, #12C48B 0%, #14B4E0 100%); color: #FFFFFF !important;\n    border-color: #0D9488; box-shadow: 0 4px 0 #087F5B;\n}\n.gos-pill3d.sub { padding: 6px 12px; font-size: .80rem; }\n.gos-pill3d.sub.act { background: #0A1A33; border-color: #0A1A33; box-shadow: 0 4px 0 #020617; }\n'

def inyectar_tema():
    css = _CSS.replace("__HEART__", _SVG_CORAZON).replace("__ECG__", _SVG_ECG)
    css = "\n".join(l.strip() for l in css.splitlines() if l.strip())  # sin líneas en blanco: Markdown no lo corta
    st.markdown(f"<style>{_EXTRA_IOS}\n{css}\n</style>", unsafe_allow_html=True)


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
            col.button(f"{icono} {nombre}", key=f"{prefijo}{clave}", on_click=ir, args=(clave,),
                       type="primary" if actual == clave else "secondary", **KW)


def vacio(titulo, texto):
    st.markdown(f"<div class='vacio'><b>{escape(titulo)}</b>{escape(texto)}</div>", unsafe_allow_html=True)


def marca_login(subtitulo="Gestión geriátrica inteligente"):
    """OPCIONAL: bloque de marca (logo grande + nombre) para poner encima de la tarjeta de login."""
    st.markdown(
        f"<div class='gos-hero'>{_logo_html('gos-hero-logo', 'logo_icono.png')}"
        f"<div class='gos-hero-name'>Geriatría<span class='gos-hero-os'>OS</span></div>"
        f"<div class='gos-hero-tag'>{escape(subtitulo)}</div></div>",
        unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# Cabecera de cristal (logo, página, usuario/rol, estado de conexión)
# ══════════════════════════════════════════════════════════════
_SEC_ICO = {"Inicio": "🏠", "Clínica": "🩺", "Operación": "🍽️", "Familias": "👨‍👩‍👧", "Dirección": "⚙️", "Clientes": "🏢", "Ecosistema": "🛒", "Sistema": "📊"}

_SEC_ICO = {"Inicio": "🏠", "Clínica": "🩺", "Operación": "🍽️", "Familias": "👨‍👩‍👧", "Dirección": "⚙️", "Clientes": "🏢", "Ecosistema": "🛒", "Sistema": "📊"}

_SEC_ICO = {"Inicio": "🏠", "Clínica": "🩺", "Operación": "🍽️", "Familias": "👨‍👩‍👧", "Dirección": "⚙️", "Clientes": "🏢", "Ecosistema": "🛒", "Sistema": "📊"}

def cabecera(pagina_txt, marca, alias, rol, conectado):
    st_cls, st_txt = ("ok", "Conectado") if conectado else ("crit", "Modo local")
    c1, c2 = st.columns([6.2, 1], vertical_alignment="center")
    c1.markdown(
        f"<div class='gh' style='margin-bottom:4px'><div class='gh-left'>{_logo_html('gh-logo')}"
        f"<div class='gh-main'><div class='gh-brand'><b>Geriatría OS</b> · {escape(alias)} ({escape(rol)})</div>"
        f"<div class='gh-page'>{escape(pagina_txt)}</div></div></div>"
        f"<div class='gh-meta'><span class='gh-time'>{escape(marca)} · {ahora_utc5().strftime('%d/%m %H:%M')}</span>"
        f"<span class='gh-pill {st_cls}'><i></i><span>{st_txt}</span></span></div></div>",
        unsafe_allow_html=True)
    if c2.button("🚪 Salir", key="btn_salir_top", **KW):
        st.session_state._pedir_salir = True
def barra_navegacion_3d(secciones, actual):
    sec_act = next((s for s, items in secciones.items() if any(k == actual for k, _, _ in items)), next(iter(secciones), "Inicio"))
    secs_v = [(s, items) for s, items in secciones.items() if items]
    if len(secs_v) > 1:
        cols = st.columns(len(secs_v))
        for col, (s, items) in zip(cols, secs_v):
            k0 = next(iter(next(iter(items))))
            col.button(f"{_SEC_ICO.get(s, '📌')} {s}", key=f"sec_{s}", on_click=ir, args=(k0,),
                       type="primary" if s == sec_act else "secondary", **KW)
    sub = secciones.get(sec_act, [])
    if len(sub) > 1:
        cols2 = st.columns(len(sub))
        for col, (k, ico, nom) in zip(cols2, sub):
            col.button(f"{ico} {nom}", key=f"sub_{k}", on_click=ir, args=(k,),
                       type="primary" if k == actual else "secondary", **KW)

def panel_menu(paginas, actual, sec_de, es_owner):
    return bool(st.session_state.pop("_pedir_salir", False))
