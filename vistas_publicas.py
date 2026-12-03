import tienda_publica as TP
# -*- coding: utf-8 -*-
"""vistas_publicas.py · Tienda, directorio de hogares y portal de familias DENTRO de la app principal.
Se abren con enlaces: ?vista=tienda  ·  ?vista=directorio  ·  ?vista=familia
(no hace falta desplegar apps aparte)."""
import streamlit as st

import nucleo as N
import nucleo_extra as X
import notificaciones as NT
import ui as U

VOLVER = "<a href='?' target='_self' style='text-decoration:none'>← Volver al inicio</a>"


def _cabecera():
    try:
        import shell
        shell.inyectar_tema()
    except Exception:
        pass
    st.markdown(VOLVER, unsafe_allow_html=True)


def render_directorio():
    _cabecera()
    import directorio_hogares as DP
    DP.render_directorio_publico()

def render_familia():
    _cabecera()
    import portal_familia as PF
    PF.render_vinculo_familiar()

def render_tienda_vm():
    _cabecera()
    N.conectar(U.cfg())
    TP.render_marketplace_publico()

VISTAS = {"tienda": render_tienda_vm, "directorio": render_directorio, "familia": render_familia}


def mostrar(nombre):
    VISTAS[nombre]()
