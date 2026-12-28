"""
tutorial_v3.py — Tutorial Interactivo tipo Videojuego v3 (4-Panel Clickable Spotlight)
para Geriatría OS (Streamlit).

Mejoras v3:
- Coherencia estricta por página: cada paso explica y resalta SOLO controles
  que realmente están visibles en la pantalla actual (no salta a páginas ajenas en medio del tour).
- Panel compacto inferior `panel_guia_compacto(pagina, es_owner)` para:
    * Repetir la guía de la pantalla actual.
    * Saltar al tutorial de cualquier sección específica (Owner o Geriátrico).
    * Reiniciar todos los tutoriales si la persona quiere verlos desde cero.
- `TOUR_VERSION = "v3"` con persistencia por `usuario` en `localStorage`:
  cada nuevo administrador creado desde el panel ve automáticamente todo el tour en su 1er ingreso.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List

import streamlit as st
import streamlit.components.v1 as components


TOUR_VERSION = "v3"


# ==============================================================================
# GUÍAS POR PÁGINA (100% ENFOCADAS EN LO QUE EXISTE EN CADA PANTALLA)
# ==============================================================================
TOURS_POR_PAGINA: Dict[str, Dict[str, Any]] = {
    # ==========================================================================
    # PANEL DE PROPIETARIOS (OWNER)
    # ==========================================================================
    "OwnerHub": {
        "nombre": "Owner · Resumen",
        "ambito": "Propietario",
        "pasos": [
            {
                "titulo": "📈 Resumen ejecutivo de tu SaaS",
                "como": (
                    "Aquí tienes el estado actual de todos tus geriátricos clientes en una sola vista. "
                    "Revisa estos indicadores primero para saber cuántos hogares están activos y si hay pagos pendientes."
                ),
                "selector": {"tipo": "texto", "contiene": "Resumen"},
            },
            {
                "titulo": "📊 Qué revisar en tus métricas",
                "como": (
                    "Compara tus hogares <b>Activos</b> frente a los próximos a vencer o en mora. "
                    "Cuando detectes alertas aquí, el siguiente paso es abrir la pantalla de <b>Clientes</b> o <b>Pagos</b>."
                ),
                "selector": {"tipo": "texto", "contiene": "Activos"},
            },
            {
                "titulo": "👥 Tu equipo administrador",
                "como": (
                    "Desde la sección <b>Sistema</b> (en la barra superior) ahora puedes crear cuentas "
                    "adicionales de administrador para darle acceso a socios o personal sin tocar los Secrets de Streamlit."
                ),
                "mision": "Si quieres crear otro admin ahora, al terminar abre 'Sistema' desde arriba.",
                "esperar_clic": False,
                "selector": {"tipo": "texto", "contiene": "Sistema"},
            },
            {
                "titulo": "➕ Cómo registrar un geriátrico nuevo",
                "como": (
                    "Para crear un nuevo cliente usa <b>Nuevo cliente</b> en la navegación superior. "
                    "Si necesitas ver o repetir la guía de cualquier módulo después, usa la barra pequeña "
                    "<b>🎓 Ayuda y tutoriales</b> que quedó al final de esta pantalla."
                ),
                "selector": {"tipo": "texto", "contiene": "Nuevo cliente"},
            },
        ],
    },
    "Clientes": {
        "nombre": "Owner · Clientes",
        "ambito": "Propietario",
        "pasos": [
            {
                "titulo": "💳 Pestaña 1: Estado y pagos",
                "como": (
                    "Selecciona un hogar cliente, verifica su fecha de vencimiento y registra su pago "
                    "o suspende/reactiva el servicio."
                ),
                "mision": "Haz clic en 'Estado y pagos' para ver el control de cobros.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Estado y pagos"},
            },
            {
                "titulo": "📝 Pestaña 2: Plan y datos",
                "como": (
                    "Aquí actualizas el plan contratado (Esencial, Profesional, Institucional o módulos extra), "
                    "nombre del hogar y datos de contacto."
                ),
                "mision": "Haz clic en 'Plan y datos'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Plan y datos"},
            },
            {
                "titulo": "👥 Pestaña 3: Accesos del hogar",
                "como": (
                    "Revisa los usuarios de ese geriátrico o restablece su contraseña temporal si el director la olvidó."
                ),
                "mision": "Haz clic en 'Accesos'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Accesos"},
            },
            {
                "titulo": "🗄 Pestaña 4: Bóveda y certificaciones",
                "como": (
                    "Consulta los archivos del cliente en <b>Bóveda</b> y el estado de sus soportes en <b>Certificaciones</b>."
                ),
                "mision": "Haz clic en 'Bóveda'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Bóveda"},
            },
        ],
    },
    "NuevoCliente": {
        "nombre": "Owner · Nuevo cliente",
        "ambito": "Propietario",
        "pasos": [
            {
                "titulo": "1️⃣ Datos del geriátrico",
                "como": (
                    "Empieza llenando el <b>nombre del hogar</b>, ciudad, plan base y contacto del responsable. "
                    "Estos datos crean la ficha en <code>OS_Control</code>."
                ),
                "selector": {"tipo": "texto", "contiene": "Nombre"},
            },
            {
                "titulo": "2️⃣ Guardar y generar acceso inicial",
                "como": (
                    "Al pulsar el botón de crear, la app genera el código <code>GER-...</code> y el usuario "
                    "administrador del hogar. Cuando el cliente entre por primera vez, se le pedirá cambiar clave "
                    "y aceptar términos."
                ),
                "selector": {"tipo": "boton", "contiene": "Crear"},
            },
        ],
    },
    "Pagos": {
        "nombre": "Owner · Pagos",
        "ambito": "Propietario",
        "pasos": [
            {
                "titulo": "💳 Registrar un pago de suscripción",
                "como": (
                    "Elige el hogar cliente, valida el comprobante recibido, escribe el monto y confirma "
                    "la fecha para extender automáticamente la vigencia del servicio."
                ),
                "selector": {"tipo": "texto", "contiene": "Pago"},
            },
        ],
    },
    "OwnerSistema": {
        "nombre": "Owner · Sistema y Equipo",
        "ambito": "Propietario",
        "pasos": [
            {
                "titulo": "🔌 Pestaña 1: Conexión",
                "como": "Confirma que Google Sheets y Google Drive respondan en verde antes de atender cualquier reporte.",
                "mision": "Haz clic en 'Conexión'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Conexión"},
            },
            {
                "titulo": "🧾 Pestaña 2: Auditoría",
                "como": "Revisa inicios de sesión, errores (`ERR-GER-...`) y acciones críticas de todo el sistema.",
                "mision": "Haz clic en 'Auditoría'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Auditoría"},
            },
            {
                "titulo": "🤖 Pestaña 3: Asistente IA",
                "como": "Configura las respuestas base y parámetros del chatbot asistente.",
                "mision": "Haz clic en 'Asistente IA'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Asistente IA"},
            },
            {
                "titulo": "👥 Crear nuevos administradores",
                "como": (
                    "Debajo en esta misma pantalla está <b>Equipo Administrador</b>: crea allí usuario, "
                    "nombre y clave temporal para que otros socios administren y creen geriátricos. "
                    "Cuando entren por primera vez, verán automáticamente este tutorial."
                ),
                "selector": {"tipo": "texto", "contiene": "Equipo Administrador"},
            },
        ],
    },
    "Marketplace": {
        "nombre": "Owner · Marketplace",
        "ambito": "Propietario",
        "pasos": [
            {
                "titulo": "🛍 Controlar VitalMarket",
                "como": "Aprueba vendedores, modera productos y revisa pedidos en custodia y comisiones desde esta vista.",
                "selector": {"tipo": "texto", "contiene": "Marketplace"},
            },
        ],
    },
    "ServiciosPro": {
        "nombre": "Owner · Servicios Pro",
        "ambito": "Propietario",
        "pasos": [
            {
                "titulo": "🩺 Profesionales",
                "como": "Valida documentos y habilita perfiles de profesionales.",
                "mision": "Haz clic en 'Profesionales'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Profesionales"},
            },
            {
                "titulo": "📅 Reservas",
                "como": "Supervisa citas agendadas y su estado.",
                "mision": "Haz clic en 'Reservas'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Reservas"},
            },
            {
                "titulo": "💵 Liquidar",
                "como": "Liquida el pago al profesional descontando tu comisión.",
                "mision": "Haz clic en 'Liquidar'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Liquidar"},
            },
        ],
    },
    "Referidos": {
        "nombre": "Owner · Referidos",
        "ambito": "Propietario",
        "pasos": [
            {
                "titulo": "🎁 Validar códigos y recompensas",
                "como": "Comprueba qué hogar llegó por referido, confirma su pago y marca la recompensa otorgada.",
                "selector": {"tipo": "texto", "contiene": "Referidos"},
            },
        ],
    },
    "PaquetesOwner": {
        "nombre": "Owner · Paquetes",
        "ambito": "Propietario",
        "pasos": [
            {
                "titulo": "📦 Paquetes",
                "como": "Crea o edita los paquetes disponibles para las sedes.",
                "mision": "Haz clic en 'Paquetes'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Paquetes"},
            },
            {
                "titulo": "🧾 Compras",
                "como": "Verifica las compras registradas por cada geriátrico.",
                "mision": "Haz clic en 'Compras'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Compras"},
            },
        ],
    },
    "Ranking": {
        "nombre": "Owner · Ranking",
        "ambito": "Propietario",
        "pasos": [
            {
                "titulo": "🏆 Detectar tus mejores hogares",
                "como": "Usa esta tabla para ver qué geriátricos tienen mayor uso y cuáles necesitan acompañamiento.",
                "selector": {"tipo": "texto", "contiene": "Ranking"},
            },
        ],
    },
    "Directorio": {
        "nombre": "Owner · Directorio",
        "ambito": "Propietario",
        "pasos": [
            {
                "titulo": "⭐ Recomendar",
                "como": "Destaca hogares verificados para que salgan primero.",
                "mision": "Haz clic en 'Recomendar'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Recomendar"},
            },
            {
                "titulo": "🗂 Gestionar hogares",
                "como": "Aprueba, edita o pausa fichas del directorio público.",
                "mision": "Haz clic en 'Gestionar hogares'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Gestionar hogares"},
            },
            {
                "titulo": "📩 Visitas y Asesorías",
                "como": "Atiende las solicitudes enviadas por familias interesadas.",
                "mision": "Haz clic en 'Visitas'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Visitas"},
            },
        ],
    },

    # ==========================================================================
    # PANEL DEL GERIÁTRICO (ENFOCADO EN LO QUE SE VE EN `Hub` Y CADA PANTALLA)
    # ==========================================================================
    "Hub": {
        "nombre": "Inicio (Tablero del hogar)",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "📊 1. Tu Radar Clínico de hoy",
                "como": (
                    "En este bloque revisas primero el estado del día en el geriátrico: "
                    "residentes activos, pendientes críticos y dosis por dar. Úsalo al arrancar cada turno."
                ),
                "selector": {"tipo": "texto", "contiene": "Radar"},
            },
            {
                "titulo": "⚡ 2. Tus Accesos Directos",
                "como": (
                    "Estos botones te llevan directo a las tareas más repetidas del turno "
                    "para no tener que buscarlas en la barra de navegación."
                ),
                "selector": {"tipo": "texto", "contiene": "Accesos"},
            },
            {
                "titulo": "🚦 3. Semáforo de Alertas",
                "como": (
                    "<b>Rojo</b> = urgente (atender ya). <b>Amarillo</b> = revisar hoy (ej. stock bajo). "
                    "<b>Verde</b> = todo al día."
                ),
                "selector": {"tipo": "texto", "contiene": "Alertas"},
            },
            {
                "titulo": "🔄 4. Relevo de Turno en 1 clic",
                "como": (
                    "Cuando cierres jornada, deja constancia aquí del estado general para que el siguiente "
                    "turno reciba todo organizado."
                ),
                "selector": {"tipo": "texto", "contiene": "Relevo"},
            },
            {
                "titulo": "🔑 5. Cambiar tu contraseña",
                "como": (
                    "Abre este desplegable, escribe tu nueva clave dos veces y guarda. "
                    "Y abajo de la pantalla tienes la barra <b>🎓 Ayuda y tutoriales</b> para abrir la guía "
                    "de <b>Residentes</b>, <b>Dosis</b>, <b>Vitales</b> o cualquier otro módulo."
                ),
                "selector": {"tipo": "texto", "contiene": "Cambiar mi contraseña"},
            },
        ],
    },
    "Residentes": {
        "nombre": "Residentes",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "📋 Paso 1: Buscar y abrir un residente",
                "como": "Filtra por nombre y abre la ficha clínica para ver sus datos, alergias y contacto de acudiente.",
                "mision": "Haz clic en 'Ver residentes'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Ver residentes"},
            },
            {
                "titulo": "➕ Paso 2: Crear un nuevo residente",
                "como": "Llena sus datos personales, identificación, acudiente, teléfono y diagnósticos, luego guarda. Quedará listo para dosis, vitales y Kardex.",
                "mision": "Haz clic en 'Nuevo ingreso' para abrir el formulario.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Nuevo ingreso"},
            },
            {
                "titulo": "📎 Paso 3: Subir documentos (anexos)",
                "como": "Elige al residente, selecciona el tipo de soporte y sube el PDF o foto para guardarlo en Drive.",
                "mision": "Haz clic en 'Documentos'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Documentos"},
            },
        ],
    },
    "Medicamentos": {
        "nombre": "Dosis (Medicamentos)",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "👥 Paso 1: Elegir a quién ver",
                "como": "Usa <b>A todos</b> para la ronda por horario o <b>A uno solo</b> si estás atendiendo a un residente puntual.",
                "selector": {"tipo": "texto", "contiene": "A quién quiere ver"},
            },
            {
                "titulo": "⏰ Paso 2: Marcar solo pendientes",
                "como": "Deja <b>Las que faltan</b> para ver lo pendiente de hoy. Al marcar una dosis dada, se descuenta automáticamente del stock.",
                "selector": {"tipo": "texto", "contiene": "Las que faltan"},
            },
        ],
    },
    "Vitales": {
        "nombre": "Signos vitales",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "🩺 Paso 1: Seleccionar residente y digitar signos",
                "como": "Elige al residente e ingresa tensión, pulso, temperatura, SpO₂ y glicemia.",
                "selector": {"tipo": "texto", "contiene": "Residente"},
            },
            {
                "titulo": "💾 Paso 2: Guardar la toma",
                "como": "Confirma con el botón guardar: si hay valores fuera de rango, la app genera alerta y actualiza el Portal Familiar.",
                "selector": {"tipo": "boton", "contiene": "Guardar"},
            },
        ],
    },
    "SOAPIE": {
        "nombre": "Notas SOAPIE",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "✍ Hacer nota",
                "como": "Elige al residente, completa S-O-A-P-I-E y guarda: queda firmada con tu usuario y hora.",
                "mision": "Haz clic en 'Hacer nota'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Hacer nota"},
            },
            {
                "titulo": "📚 Notas anteriores",
                "como": "Filtra por residente o fecha para leer evoluciones pasadas.",
                "mision": "Haz clic en 'Notas anteriores'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Notas anteriores"},
            },
        ],
    },
    "Kardex": {
        "nombre": "Kardex y medicinas",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "💊 Tarjetas y Stock",
                "como": "Consulta fórmulas vigentes, horarios y unidades restantes antes de que se agoten.",
                "mision": "Haz clic en 'Tarjetas de Medicación'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Tarjetas de Medicación"},
            },
            {
                "titulo": "➕ Recetar / Suspender",
                "como": "Agrega nuevas órdenes médicas o suspende medicamentos indicando motivo.",
                "mision": "Haz clic en 'Recetar'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Recetar"},
            },
            {
                "titulo": "🗂 Historial",
                "como": "Consulta cambios y suspensiones previas.",
                "mision": "Haz clic en 'Historial'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Historial"},
            },
        ],
    },
    "Escalas": {
        "nombre": "Escalas geriátricas",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "📊 Cómo aplicar una escala",
                "como": "Elige residente, selecciona <b>Barthel</b>, <b>Braden</b>, <b>Downton</b> o <b>Pfeiffer</b>, responde cada ítem y guarda para calcular el riesgo.",
                "selector": {"tipo": "texto", "contiene": "Barthel"},
            },
        ],
    },
    "Pertenencias": {
        "nombre": "Pertenencias",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "🎒 Ropa y objetos",
                "como": "Registra prendas, gafas, prótesis y objetos con su cantidad y estado.",
                "mision": "Haz clic en 'Ropa y objetos'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Ropa y objetos"},
            },
            {
                "titulo": "🧴 Aseo personal",
                "como": "Controla pañales, cremas e insumos individuales.",
                "mision": "Haz clic en 'Aseo personal'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Aseo personal"},
            },
        ],
    },
    "Salidas": {
        "nombre": "Salidas y regresos",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "🚪 Va a salir",
                "como": "Anota quién recoge al residente, destino y hora estimada de retorno.",
                "mision": "Haz clic en 'Va a salir'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Va a salir"},
            },
            {
                "titulo": "↩ Ya regresó",
                "como": "Registra su llegada y observaciones.",
                "mision": "Haz clic en 'Ya regresó'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Ya regresó"},
            },
            {
                "titulo": "📚 Historial y acta",
                "como": "Consulta salidas previas y descarga el acta.",
                "mision": "Haz clic en 'Historial y acta'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Historial y acta"},
            },
        ],
    },
    "Cocina": {
        "nombre": "Cocina",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "📦 Mercado e inventario",
                "como": "Adentro usa <b>Llegó producto</b> (entradas), <b>Se gastó</b> (salidas) o <b>Producto nuevo</b>.",
                "mision": "Haz clic en 'Mercado e inventario'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Mercado e inventario"},
            },
            {
                "titulo": "🧽 Aseo y trabajo",
                "como": "Marca la limpieza diaria de cocina.",
                "mision": "Haz clic en 'Aseo y trabajo'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Aseo y trabajo"},
            },
            {
                "titulo": "📢 Indicaciones",
                "como": "Lee dietas especiales o notas de dirección.",
                "mision": "Haz clic en 'Indicaciones'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Indicaciones"},
            },
        ],
    },
    "Aseo": {
        "nombre": "Servicios generales",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "🧹 Lo que hice hoy",
                "como": "Registra las zonas limpiadas y novedades de mantenimiento.",
                "mision": "Haz clic en 'Lo que hice hoy'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Lo que hice hoy"},
            },
            {
                "titulo": "🧴 Productos de aseo",
                "como": "Suma entradas, descuenta consumos o crea un insumo nuevo.",
                "mision": "Haz clic en 'Productos de aseo'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Productos de aseo"},
            },
            {
                "titulo": "📢 Indicaciones",
                "como": "Consulta avisos de administración.",
                "mision": "Haz clic en 'Indicaciones'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Indicaciones"},
            },
        ],
    },
    "Familias": {
        "nombre": "Familias",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "💰 Pagos",
                "como": "Registra mensualidades o genera cobro rápido por WhatsApp / QR.",
                "mision": "Haz clic en 'Pagos'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Pagos"},
            },
            {
                "titulo": "📨 Mensajes",
                "como": "Envía comunicaciones oficiales al acudiente.",
                "mision": "Haz clic en 'Mensajes'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Mensajes"},
            },
            {
                "titulo": "📄 Reporte semanal (PDF)",
                "como": "Genera el informe semanal en PDF con la evolución del residente.",
                "mision": "Haz clic en 'Reporte semanal'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Reporte semanal"},
            },
            {
                "titulo": "🧾 Historial",
                "como": "Revisa pagos y reportes ya emitidos.",
                "mision": "Haz clic en 'Historial'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Historial"},
            },
        ],
    },
    "PortalFamilia": {
        "nombre": "Accesos Familias",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "🔑 Accesos",
                "como": "Crea o gestiona el usuario/clave de cada familiar.",
                "mision": "Haz clic en 'Accesos'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Accesos"},
            },
            {
                "titulo": "📸 Publicar evidencia",
                "como": "Comparte fotos del día (se depuran solas a medianoche).",
                "mision": "Haz clic en 'Publicar evidencia'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Publicar evidencia"},
            },
            {
                "titulo": "💳 Cuentas de pago",
                "como": "Configura tus cuentas bancarias o QR visibles para acudientes.",
                "mision": "Haz clic en 'Cuentas de pago'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Cuentas de pago"},
            },
        ],
    },
    "Contratos": {
        "nombre": "Contratos",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "📤 Subir mi contrato",
                "como": "Carga contratos firmados previamente en PDF o imagen.",
                "mision": "Haz clic en 'Subir mi contrato'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Subir mi contrato"},
            },
            {
                "titulo": "🖨 Hacer un contrato",
                "como": "Llena la plantilla guiada para generar el contrato listo para firmar.",
                "mision": "Haz clic en 'Hacer un contrato'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Hacer un contrato"},
            },
            {
                "titulo": "📚 Contratos hechos",
                "como": "Consulta y descarga contratos archivados.",
                "mision": "Haz clic en 'Contratos hechos'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Contratos hechos"},
            },
        ],
    },
    "Protocolos": {
        "nombre": "Protocolos y emergencias",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "📋 Protocolos Clínicos",
                "como": "Abre la guía paso a paso según la urgencia.",
                "mision": "Haz clic en 'Protocolos Clínicos'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Protocolos Clínicos"},
            },
            {
                "titulo": "🚨 Líneas de Emergencia",
                "como": "Consulta los teléfonos locales de ambulancia y socorro.",
                "mision": "Haz clic en 'Líneas de Emergencia'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Líneas de Emergencia"},
            },
        ],
    },
    "Actividades": {
        "nombre": "Actividades y rondas",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "🎯 Actividades",
                "como": "Registra actividades realizadas con los residentes hoy.",
                "mision": "Haz clic en 'Actividades'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Actividades"},
            },
            {
                "titulo": "🌙 Rondas",
                "como": "Registra rondas programadas con verificación fotográfica.",
                "mision": "Haz clic en 'Rondas'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Rondas"},
            },
            {
                "titulo": "⚙ Programar",
                "como": "Define qué actividades y rondas se deben cumplir cada día.",
                "mision": "Haz clic en 'Programar'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Programar"},
            },
        ],
    },
    "Monitor": {
        "nombre": "Auditoría",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "🖥 Todo junto",
                "como": "Cronología completa de acciones del equipo.",
                "mision": "Haz clic en 'Todo junto'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Todo junto"},
            },
            {
                "titulo": "👤 Por persona",
                "como": "Audita lo que registró cada trabajador.",
                "mision": "Haz clic en 'Por persona'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Por persona"},
            },
            {
                "titulo": "🔐 Seguridad",
                "como": "Revisa accesos y eventos sensibles.",
                "mision": "Haz clic en 'Seguridad'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Seguridad"},
            },
        ],
    },
    "Admin": {
        "nombre": "Sede y Plan (Admin)",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "👥 Usuarios",
                "como": "Crea cuentas de enfermería, cocina, aseo o administración y asigna sus permisos.",
                "mision": "Haz clic en 'Usuarios'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Usuarios"},
            },
            {
                "titulo": "📢 Indicaciones",
                "como": "Publica instrucciones visibles para todo el equipo operativo.",
                "mision": "Haz clic en 'Indicaciones'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Indicaciones"},
            },
            {
                "titulo": "📦 Mi plan y respaldo",
                "como": "Consulta tu plan actual y descarga copias de seguridad en <b>Respaldo</b>.",
                "mision": "Haz clic en 'Mi plan'.",
                "esperar_clic": True,
                "selector": {"tipo": "tab", "contiene": "Mi plan"},
            },
        ],
    },
    "Novedades": {
        "nombre": "Novedades",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "📣 Novedades del sistema",
                "como": "Lee aquí las nuevas funciones y avisos publicados para tu hogar.",
                "selector": {"tipo": "texto", "contiene": "Novedades"},
            },
        ],
    },
    "Chatbot": {
        "nombre": "Asistente IA",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "💬 Preguntar al Asistente",
                "como": "Escribe tu duda en español normal para resolver pasos operativos en segundos.",
                "selector": {"tipo": "texto", "contiene": "Asistente"},
            },
        ],
    },
    "Turnos": {
        "nombre": "Cambio de turno",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "🔄 Registrar entrega de turno",
                "como": "Escribe novedades y pendientes por residente y confirma para dejar trazabilidad digital.",
                "selector": {"tipo": "texto", "contiene": "turno"},
            },
        ],
    },
    "PagosFamilia": {
        "nombre": "Pagos y certificados",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "🧾 Certificados y comprobantes",
                "como": "Busca al acudiente, valida su soporte y genera el comprobante o certificado.",
                "selector": {"tipo": "texto", "contiene": "Pagos"},
            },
        ],
    },
    "Paquetes": {
        "nombre": "Paquetes de actividades",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "📦 Activar paquetes",
                "como": "Revisa los paquetes disponibles para estimulación y recreación y activa los que necesites.",
                "selector": {"tipo": "texto", "contiene": "Paquetes"},
            },
        ],
    },
    "Archivos": {
        "nombre": "Bóveda de Archivos",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "🗂 Guardar documentos del hogar",
                "como": "Sube habilitaciones, pólizas y actas para respaldarlas en Google Drive.",
                "selector": {"tipo": "texto", "contiene": "Archivos"},
            },
        ],
    },
    "Destinatarios": {
        "nombre": "Correos",
        "ambito": "Geriátrico",
        "pasos": [
            {
                "titulo": "✉ Configurar correos receptores",
                "como": "Agrega los correos que recibirán reportes y alertas automáticas.",
                "selector": {"tipo": "texto", "contiene": "Correo"},
            },
        ],
    },
}


def _slug_seguro(texto: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", (texto or "anon")).strip("_")[:48] or "anon"


def _clave_base(pagina: str, usuario: str) -> str:
    return f"gos_tour_{TOUR_VERSION}_{_slug_seguro(usuario)}_{_slug_seguro(pagina)}"


def _construir_html_overlay(
    pasos: List[Dict[str, Any]],
    nombre_pagina: str,
    storage_key: str,
    forzar: bool = False,
    nonce: int = 0,
) -> str:
    payload = json.dumps(
        {
            "pasos": pasos,
            "nombrePagina": nombre_pagina,
            "storageKey": storage_key,
            "stepKey": storage_key + "_step",
            "forzar": bool(forzar),
            "nonce": nonce,
        },
        ensure_ascii=False,
    )

    return f"""<!DOCTYPE html>
<html lang="es">
<head><meta charset="utf-8" /></head>
<body>
<script>
(function() {{
  const DATA = {payload};
  let pWin, pDoc;
  try {{
    pWin = window.parent;
    pDoc = pWin.document;
    void pDoc.body;
  }} catch (e) {{
    return;
  }}

  const DONE_KEY = DATA.storageKey + "_done";
  const STEP_KEY = DATA.stepKey;
  const GLOBAL_OFF = "gos_tour_disabled_{TOUR_VERSION}";

  if (!DATA.forzar) {{
    try {{
      if (pWin.localStorage.getItem(GLOBAL_OFF) === "1") return;
      if (pWin.localStorage.getItem(DONE_KEY) === "1") return;
    }} catch (e) {{}}
  }}

  const ROOT_ID = "gos-v3-root";
  const STYLE_ID = "gos-v3-style";

  const prev = pDoc.getElementById(ROOT_ID);
  if (prev && prev.getAttribute("data-key") === DATA.storageKey && prev.getAttribute("data-nonce") === String(DATA.nonce)) {{
    return;
  }}
  if (prev) prev.remove();

  if (!pDoc.getElementById(STYLE_ID)) {{
    const st = pDoc.createElement("style");
    st.id = STYLE_ID;
    st.textContent = `
      #${{ROOT_ID}} {{
        position: fixed; inset: 0; z-index: 999990; pointer-events: none;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      }}
      .gos-mask-panel {{
        position: fixed; background: rgba(6, 13, 24, 0.78);
        backdrop-filter: blur(1.5px); pointer-events: auto; z-index: 999991;
        transition: all 0.22s cubic-bezier(0.22, 1, 0.36, 1);
      }}
      #gos-v3-ring {{
        position: fixed; border: 3px solid #2dd4bf; border-radius: 12px;
        box-shadow: 0 0 0 4px rgba(45,212,191,.22), 0 0 26px rgba(20,184,166,.85);
        pointer-events: none; z-index: 999993;
        animation: gosV3Pulse 1.6s ease-in-out infinite;
        transition: all 0.22s cubic-bezier(0.22, 1, 0.36, 1);
      }}
      @keyframes gosV3Pulse {{
        0%, 100% {{ box-shadow: 0 0 0 3px rgba(45,212,191,.2), 0 0 18px rgba(20,184,166,.65); }}
        50% {{ box-shadow: 0 0 0 7px rgba(45,212,191,.32), 0 0 34px rgba(45,212,191,.95); }}
      }}
      #gos-v3-pointer {{
        position: fixed; z-index: 999994; pointer-events: none;
        background: #14b8a6; color: #052326; font-size: 11px; font-weight: 800;
        padding: 3px 9px; border-radius: 999px; box-shadow: 0 8px 20px rgba(0,0,0,.35);
        white-space: nowrap;
      }}
      #gos-v3-card {{
        position: fixed; z-index: 999996; pointer-events: auto;
        width: min(410px, calc(100vw - 28px));
        background: linear-gradient(180deg, #0f172a 0%, #101b30 100%);
        color: #f8fafc; border: 1.5px solid rgba(45,212,191,.55);
        border-radius: 16px; padding: 16px 18px 14px 18px;
        box-shadow: 0 24px 60px rgba(0,0,0,.62);
        transition: top 0.24s cubic-bezier(0.22,1,0.36,1), left 0.24s cubic-bezier(0.22,1,0.36,1);
      }}
      #gos-v3-meta {{ display:flex; align-items:center; justify-content:space-between; gap:8px; margin-bottom:8px; }}
      .gos-v3-badges {{ display:flex; gap:6px; flex-wrap:wrap; align-items:center; }}
      .gos-v3-badge {{
        font-size:10.5px; font-weight:700; letter-spacing:.04em; text-transform:uppercase;
        padding:3px 8px; border-radius:999px; color:#5eead4;
        background:rgba(20,184,166,.16); border:1px solid rgba(45,212,191,.32);
      }}
      .gos-v3-badge-m {{ color:#fde68a; background:rgba(245,158,11,.18); border:1px solid rgba(251,191,36,.45); }}
      #gos-v3-close {{ background:transparent; border:none; color:#94a3b8; font-size:19px; cursor:pointer; line-height:1; padding:2px 6px; border-radius:6px; }}
      #gos-v3-close:hover {{ color:#fff; background:rgba(255,255,255,.08); }}
      #gos-v3-title {{ margin:0 0 7px 0; font-size:16.5px; font-weight:700; color:#fff; line-height:1.3; }}
      #gos-v3-body {{ margin:0; font-size:13.4px; line-height:1.55; color:#cbd5e1; }}
      #gos-v3-body b {{ color:#fff; }}
      #gos-v3-body code {{ background:rgba(148,163,184,.18); padding:1px 5px; border-radius:5px; font-size:12px; color:#7dd3fc; }}
      #gos-v3-mission {{ margin-top:10px; padding:8px 10px; border-radius:8px; font-size:12.6px; color:#fef3c7; background:rgba(245,158,11,.15); border-left:3px solid #f59e0b; }}
      #gos-v3-ok {{ margin-top:10px; padding:7px 10px; border-radius:8px; font-size:12.6px; font-weight:700; color:#bbf7d0; background:rgba(34,197,94,.2); border-left:3px solid #22c55e; }}
      #gos-v3-progress {{ height:4px; background:rgba(148,163,184,.22); border-radius:999px; overflow:hidden; margin:13px 0 11px 0; }}
      #gos-v3-progress > div {{ height:100%; background:linear-gradient(90deg,#14b8a6,#38bdf8); transition:width .25s ease; }}
      #gos-v3-actions {{ display:flex; align-items:center; justify-content:space-between; gap:8px; }}
      .gos-v3-btn {{ appearance:none; border:1px solid rgba(148,163,184,.35); background:rgba(255,255,255,.06); color:#e2e8f0; font-size:12.8px; font-weight:600; padding:7px 12px; border-radius:9px; cursor:pointer; }}
      .gos-v3-btn:disabled {{ opacity:.35; cursor:not-allowed; }}
      .gos-v3-btn-p {{ background:linear-gradient(135deg,#14b8a6,#0ea5e9); border-color:transparent; color:#052126; font-weight:700; }}
      .gos-v3-link {{ background:transparent; border:none; color:#94a3b8; font-size:11.8px; cursor:pointer; text-decoration:underline; padding:4px 2px; }}
    `;
    pDoc.head.appendChild(st);
  }}

  const root = pDoc.createElement("div");
  root.id = ROOT_ID;
  root.setAttribute("data-key", DATA.storageKey);
  root.setAttribute("data-nonce", String(DATA.nonce));

  const mTop = pDoc.createElement("div");
  const mBot = pDoc.createElement("div");
  const mLeft = pDoc.createElement("div");
  const mRight = pDoc.createElement("div");
  [mTop, mBot, mLeft, mRight].forEach(m => {{ m.className = "gos-mask-panel"; root.appendChild(m); }});

  const ring = pDoc.createElement("div"); ring.id = "gos-v3-ring"; ring.style.display = "none"; root.appendChild(ring);
  const ptr = pDoc.createElement("div"); ptr.id = "gos-v3-pointer"; ptr.style.display = "none"; root.appendChild(ptr);
  const card = pDoc.createElement("div"); card.id = "gos-v3-card"; root.appendChild(card);
  pDoc.body.appendChild(root);

  let idx = 0;
  try {{
    const saved = parseInt(pWin.localStorage.getItem(STEP_KEY) || "0", 10);
    if (!DATA.forzar && !isNaN(saved) && saved >= 0 && saved < DATA.pasos.length) idx = saved;
    else if (DATA.forzar) pWin.localStorage.removeItem(STEP_KEY);
  }} catch (e) {{}}

  let activeTarget = null, activeHandler = null;
  function clearListener() {{
    if (activeTarget && activeHandler) activeTarget.removeEventListener("click", activeHandler, true);
    activeTarget = null; activeHandler = null;
  }}
  function norm(s) {{
    return (s || "").toLowerCase().normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").replace(/\\s+/g, " ").trim();
  }}
  function isVisible(el) {{
    if (!el || root.contains(el)) return false;
    const r = el.getBoundingClientRect();
    if (r.width < 6 || r.height < 6) return false;
    const cs = pWin.getComputedStyle(el);
    return cs.visibility !== "hidden" && cs.display !== "none" && parseFloat(cs.opacity || "1") > 0;
  }}
  function findTarget(sel) {{
    if (!sel || sel.tipo === "centro") return null;
    if (sel.tipo === "css" && sel.valor) {{
      const el = pDoc.querySelector(sel.valor);
      return isVisible(el) ? el : null;
    }}
    const q = norm(sel.contiene || "");
    if (!q) return null;
    if (sel.tipo === "tab") {{
      const tabs = Array.from(pDoc.querySelectorAll('[role="tab"], button[data-baseweb="tab"]'));
      return tabs.find(el => isVisible(el) && norm(el.innerText).includes(q)) || null;
    }}
    if (sel.tipo === "boton") {{
      const btns = Array.from(pDoc.querySelectorAll("button, a[role='button']"));
      return btns.find(el => isVisible(el) && norm(el.innerText).includes(q)) || null;
    }}
    if (sel.tipo === "texto") {{
      const els = Array.from(pDoc.querySelectorAll("h1,h2,h3,h4,summary,[role='tab'],button,label,p,div[data-testid='stExpander'],div[data-testid='stMetric']"));
      let best = null, bestLen = Infinity;
      for (const el of els) {{
        if (!isVisible(el)) continue;
        const t = norm(el.innerText);
        if (!t.includes(q)) continue;
        const r = el.getBoundingClientRect();
        if (r.width > pWin.innerWidth * 0.96 || r.height > pWin.innerHeight * 0.72) continue;
        if (t.length < bestLen) {{ best = el; bestLen = t.length; }}
      }}
      return best;
    }}
    return null;
  }}
  function apply4Mask(sr) {{
    const vw = pWin.innerWidth, vh = pWin.innerHeight;
    if (!sr) {{
      mTop.style.cssText = `top:0;left:0;width:${{vw}}px;height:${{vh}}px;display:block;`;
      mBot.style.display = mLeft.style.display = mRight.style.display = ring.style.display = ptr.style.display = "none";
      return;
    }}
    mTop.style.cssText = `top:0;left:0;width:${{vw}}px;height:${{Math.max(0,sr.top)}}px;display:block;`;
    mBot.style.cssText = `top:${{Math.max(0,sr.bottom)}}px;left:0;width:${{vw}}px;height:${{Math.max(0,vh-sr.bottom)}}px;display:block;`;
    mLeft.style.cssText = `top:${{Math.max(0,sr.top)}}px;left:0;width:${{Math.max(0,sr.left)}}px;height:${{Math.max(0,sr.height)}}px;display:block;`;
    mRight.style.cssText = `top:${{Math.max(0,sr.top)}}px;left:${{Math.max(0,sr.right)}}px;width:${{Math.max(0,vw-sr.right)}}px;height:${{Math.max(0,sr.height)}}px;display:block;`;
    ring.style.cssText = `display:block;left:${{sr.left}}px;top:${{sr.top}}px;width:${{sr.width}}px;height:${{sr.height}}px;`;
    ptr.style.display = "block";
    ptr.style.top = (sr.top > 34 ? sr.top - 28 : sr.bottom + 8) + "px";
    ptr.style.left = Math.min(vw - 170, Math.max(10, sr.left)) + "px";
  }}
  function positionCard(sr) {{
    const vw = pWin.innerWidth, vh = pWin.innerHeight;
    const cw = Math.min(410, vw - 28), ch = card.offsetHeight || 240, gap = 18;
    if (!sr) {{
      card.style.left = Math.max(14, (vw - cw) / 2) + "px";
      card.style.top = Math.max(14, (vh - ch) / 2) + "px";
      return;
    }}
    let top = sr.bottom + gap, left = sr.left + sr.width / 2 - cw / 2;
    if (top + ch + 14 > vh) top = sr.top - ch - gap > 14 ? sr.top - ch - gap : Math.max(14, vh - ch - 14);
    if (left < 14) left = 14;
    if (left + cw + 14 > vw) left = vw - cw - 14;
    card.style.left = left + "px"; card.style.top = top + "px";
  }}
  function saveStep(n) {{ try {{ pWin.localStorage.setItem(STEP_KEY, String(n)); }} catch (e) {{}} }}
  function finish(globalOff) {{
    clearListener();
    try {{
      pWin.localStorage.removeItem(STEP_KEY);
      pWin.localStorage.setItem(DONE_KEY, "1");
      if (globalOff) pWin.localStorage.setItem(GLOBAL_OFF, "1");
    }} catch (e) {{}}
    pDoc.removeEventListener("keydown", onKey, true);
    pWin.removeEventListener("resize", onResize);
    pWin.removeEventListener("scroll", onResize, true);
    root.remove();
  }}
  function advanceWithOk() {{
    const ok = card.querySelector("#gos-v3-ok"); if (ok) ok.style.display = "block";
    const nx = idx + 1;
    if (nx >= DATA.pasos.length) {{ saveStep(0); setTimeout(() => finish(false), 620); }}
    else {{ saveStep(nx); setTimeout(() => {{ idx = nx; render(); }}, 460); }}
  }}
  function onKey(e) {{
    if (e.key === "Escape") {{ e.preventDefault(); finish(false); }}
    else if (e.key === "ArrowRight") {{ e.preventDefault(); if (idx < DATA.pasos.length - 1) {{ idx++; saveStep(idx); render(); }} else finish(false); }}
    else if (e.key === "ArrowLeft") {{ e.preventDefault(); if (idx > 0) {{ idx--; saveStep(idx); render(); }} }}
  }}
  let rt = null;
  function onResize() {{ clearTimeout(rt); rt = setTimeout(render, 80); }}
  function render() {{
    clearListener();
    const paso = DATA.pasos[idx], total = DATA.pasos.length;
    const pct = Math.round(((idx + 1) / total) * 100), ult = idx === total - 1;
    card.innerHTML = `
      <div id="gos-v3-meta">
        <div class="gos-v3-badges">
          <span class="gos-v3-badge">${{DATA.nombrePagina}} · ${{idx + 1}}/${{total}}</span>
          ${{paso.mision ? `<span class="gos-v3-badge gos-v3-badge-m">🎮 Misión</span>` : ""}}
        </div>
        <button id="gos-v3-close" title="Cerrar (Esc)">×</button>
      </div>
      <h3 id="gos-v3-title">${{paso.titulo || ""}}</h3>
      <p id="gos-v3-body">${{paso.como || ""}}</p>
      ${{paso.mision ? `<div id="gos-v3-mission"><b>Tu turno:</b> ${{paso.mision}}</div>` : ""}}
      <div id="gos-v3-ok" style="display:none;">✅ ¡Bien hecho! Siguiente paso…</div>
      <div id="gos-v3-progress"><div style="width:${{pct}}%"></div></div>
      <div id="gos-v3-actions">
        <div style="display:flex;gap:10px;align-items:center;">
          <button class="gos-v3-link" id="gos-skip">Saltar guía</button>
          <button class="gos-v3-link" id="gos-off">No mostrar más</button>
        </div>
        <div style="display:flex;gap:7px;">
          <button class="gos-v3-btn" id="gos-prev" ${{idx === 0 ? "disabled" : ""}}>← Atrás</button>
          <button class="gos-v3-btn gos-v3-btn-p" id="gos-next">${{ult ? "Finalizar ✓" : "Siguiente →"}}</button>
        </div>
      </div>`;
    card.querySelector("#gos-v3-close").onclick = () => finish(false);
    card.querySelector("#gos-skip").onclick = () => finish(false);
    card.querySelector("#gos-off").onclick = () => finish(true);
    card.querySelector("#gos-prev").onclick = () => {{ if (idx > 0) {{ idx--; saveStep(idx); render(); }} }};
    card.querySelector("#gos-next").onclick = () => {{ if (ult) finish(false); else {{ idx++; saveStep(idx); render(); }} }};

    const target = findTarget(paso.selector);
    if (target) {{
      target.scrollIntoView({{ behavior: "smooth", block: "center", inline: "center" }});
      setTimeout(() => {{
        const r = target.getBoundingClientRect(), pad = 7;
        const sr = {{
          left: Math.max(4, r.left - pad),
          top: Math.max(4, r.top - pad),
          width: Math.min(pWin.innerWidth - 8, r.width + pad * 2),
          height: Math.min(pWin.innerHeight - 8, r.height + pad * 2),
        }};
        sr.right = sr.left + sr.width; sr.bottom = sr.top + sr.height;
        ptr.textContent = paso.esperar_clic ? "👇 HAZ CLIC AQUÍ" : "📍 MIRA AQUÍ";
        apply4Mask(sr); positionCard(sr);
        if (paso.esperar_clic) {{
          activeTarget = target;
          activeHandler = () => advanceWithOk();
          target.addEventListener("click", activeHandler, true);
        }}
      }}, 200);
    }} else {{
      apply4Mask(null); positionCard(null);
    }}
  }}
  pDoc.addEventListener("keydown", onKey, true);
  pWin.addEventListener("resize", onResize);
  pWin.addEventListener("scroll", onResize, true);
  render();
}})();
</script>
</body>
</html>
"""


def render_tutorial(pagina: str, usuario: str = "anon", habilitado: bool = True) -> None:
    """Lanza el tutorial interactivo v3 la primera vez que `usuario` entra a `pagina`."""
    if not habilitado:
        return
    cfg = TOURS_POR_PAGINA.get(pagina)
    if not cfg or not cfg.get("pasos"):
        return
    forzar = st.session_state.get("_gos_tour_forzar_pag") == pagina
    nonce = int(st.session_state.get("_gos_tour_nonce", 0))
    if forzar:
        st.session_state["_gos_tour_forzar_pag"] = None
    html = _construir_html_overlay(
        pasos=cfg["pasos"],
        nombre_pagina=cfg.get("nombre", pagina),
        storage_key=_clave_base(pagina, usuario),
        forzar=forzar,
        nonce=nonce,
    )
    components.html(html, height=0, width=0)


def panel_guia_compacto(pagina: str, es_owner: bool = False) -> None:
    """
    Barra compacta al final de la pantalla para repetir la guía actual,
    elegir cualquier sección específica o reiniciar todos los tutoriales.
    """
    ambito = "Propietario" if es_owner else "Geriátrico"
    opciones = {k: v["nombre"] for k, v in TOURS_POR_PAGINA.items() if v.get("ambito") == ambito}
    if not opciones:
        return

    with st.expander("🎓 Ayuda y tutoriales (ver guía o elegir sección)", expanded=False):
        c1, c2, c3 = st.columns([1.4, 2.2, 1.2])
        with c1:
            if pagina in opciones:
                if st.button("▶️ Repetir esta pantalla", key=f"_gos_rep_{pagina}"):
                    st.session_state["_gos_tour_forzar_pag"] = pagina
                    st.session_state["_gos_tour_nonce"] = int(st.session_state.get("_gos_tour_nonce", 0)) + 1
                    st.rerun()
        with c2:
            keys = list(opciones.keys())
            sel = st.selectbox(
                "Ir a la guía de:",
                keys,
                format_func=lambda k: opciones[k],
                index=keys.index(pagina) if pagina in keys else 0,
                label_visibility="collapsed",
                key=f"_gos_sel_guia_{pagina}",
            )
            if st.button("🧭 Abrir guía elegida", key=f"_gos_go_{pagina}"):
                st.session_state["pagina"] = sel
                st.session_state["_gos_tour_forzar_pag"] = sel
                st.session_state["_gos_tour_nonce"] = int(st.session_state.get("_gos_tour_nonce", 0)) + 1
                st.rerun()
        with c3:
            if st.button("🔄 Reiniciar todos", key=f"_gos_rst_{pagina}"):
                st.session_state["_gos_tour_nonce"] = int(st.session_state.get("_gos_tour_nonce", 0)) + 1
                st.session_state["_gos_tour_forzar_pag"] = "OwnerHub" if es_owner else "Hub"
                components.html(
                    """<script>
                    try {
                      const ls = window.parent.localStorage;
                      Object.keys(ls).forEach(k => { if (k.startsWith("gos_tour_")) ls.removeItem(k); });
                    } catch (e) {}
                    </script>""",
                    height=0,
                    width=0,
                )
                st.toast("Tutoriales reiniciados.", icon="🎓")
                st.rerun()


def boton_repetir(pagina: str, etiqueta: str = "🎮 Practicar guía de esta pantalla", key_suffix: str = "default") -> None:
    """Compatibilidad con llamadas existentes en app.py."""
    panel_guia_compacto(pagina, es_owner=st.session_state.get("rol") == "Propietario")