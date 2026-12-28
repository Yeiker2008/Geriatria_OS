# -*- coding: utf-8 -*-
"""
nucleo_extra.py · Geriatría OS
------------------------------
Extiende nucleo.py SIN modificarlo: registra tablas nuevas y añade la lógica de
protocolos, emergencias, actividades, rondas, pagos, marketplace, servicios,
referidos y portal de familias.

Uso: en app.py, justo después de `import nucleo`, añade `import nucleo_extra`
(debe cargarse ANTES de conectar con Google para que se creen las pestañas).

Regla de diseño:
  * ESQUEMA_EXTRA_TENANT  -> datos de UN geriátrico (su propia bóveda).
  * ESQUEMA_EXTRA_CONTROL -> datos transversales del propietario (marketplace,
                             servicios, referidos, directorio de hogares).
"""
import hashlib
from html import escape as _esc_html
import secrets as _s
from datetime import timedelta

import nucleo as N

# ──────────────────────────────────────────────────────────────
# Esquemas nuevos
# ──────────────────────────────────────────────────────────────
ESQUEMA_EXTRA_TENANT = {
    # Protocolos clínicos/operativos (por ciudad o por EPS/entidad que los exija)
    "protocolos": ["ID", "Titulo", "Categoria", "Ciudad", "Entidad", "Contenido", "Version",
                   "Activo", "Autor", "Fecha_Hora"],
    # Líneas de emergencia editables por ciudad
    "emergencias": ["ID", "Ciudad", "Servicio", "Telefono", "Notas", "Orden", "Activo"],
    # Actividades que el geriátrico programa / compra
    "actividades": ["ID", "Titulo", "Descripcion", "Frecuencia", "Turno", "Rol_Responsable",
                    "Origen", "Activa"],
    # Cada ejecución: inicio -> evidencia -> fin
    "act_ejecucion": ["ID", "ID_Actividad", "Fecha", "Responsable", "Hora_Inicio", "Hora_Fin",
                      "Estado", "Evidencia_IDs", "Nota"],
    # Rondas (nocturnas, cada 1h/2h, diarias) con evidencia obligatoria
    "rondas": ["ID", "Fecha_Hora", "Tipo", "Turno", "Responsable", "Cedula", "Hallazgo",
               "Evidencia_ID", "Estado"],
    # Cuentas / QR donde la familia le paga al geriátrico
    "cuentas_pago": ["ID", "Tipo", "Titular", "Numero", "QR_Archivo_ID", "WhatsApp", "Activa"],
    # Usuario temporal de familiares (portal aparte, solo lectura)
    "acceso_familia": ["Usuario", "Password", "Cedula", "Parentesco", "Correo", "Consentimiento",
                       "Activo", "Creado"],
    # Evidencias que ve la familia hoy; se purgan a medianoche
    "evidencia_familia": ["ID", "Cedula", "Fecha", "Tipo", "Descripcion", "Archivo_ID",
                          "Autor", "Fecha_Hora"],
    # Fotos comprimidas guardadas en la propia hoja (gratis y no se pierden al reiniciar la app)
    "fotos": ["ID", "Parte", "Datos"],
    # Marca de la última purga diaria
    "purgas": ["Fecha", "Borradas"],
    "notas_soapie_adendums": ["ID_Adendum", "ID_Nota_Original", "Cedula", "Fecha_Hora",
                              "Autor", "Rol", "Motivo", "Contenido", "Sello_Adendum"],
}

ESQUEMA_EXTRA_CONTROL = {
    "vendedores": ["ID", "Nombre_Tienda", "Titular", "Documento", "Pais", "Ciudad", "Correo", "WhatsApp", "Cuenta_Pago", "Password_Hash", "Doc_Verif_URL", "Soporte_Verif_URL", "Especialidad", "Nota_Auditoria", "Nivel_Verificacion", "Calificacion", "Ventas_OK", "Activo", "Creado"],
    "reportes_mk": ["ID", "ID_Producto", "Motivo", "Fecha_Hora"],
    "comentarios_mk": ["ID", "ID_Producto", "Autor", "Comentario", "Fecha_Hora"],
    "directorio_hogares": ["Codigo", "Nombre", "NIT", "Director", "Correo", "Pais", "Departamento",
                           "Ciudad", "Barrio", "Direccion", "Modalidad", "Tarifa_Desde", "Tarifa_Hasta",
                           "Servicios", "Condiciones", "Descripcion", "Certificaciones", "Requisitos",
                           "Cupos", "Destacado", "Verificado", "Puntaje_Interno", "Telefono", "WhatsApp",
                           "Foto_URL", "Soporte_URL", "Firma_TyC", "Activo", "Creado"],
    "leads_directorio": ["ID", "Codigo_Hogar", "Nombre_Hogar", "Solicitante", "Parentesco", "WhatsApp",
                         "Correo", "Ciudad", "Presupuesto", "Tipo_Estadia", "Condicion_Adulto",
                         "Fecha_Preferida", "Notas", "Estado", "Fecha_Hora"],
    "solicitudes_visita": ["ID", "Codigo_Hogar", "Nombre_Hogar", "Solicitante", "WhatsApp", "Correo",
                           "Ciudad", "Presupuesto", "Condicion_Adulto", "Fecha_Preferida", "Notas",
                           "Estado", "Fecha_Hora"],
    "resenas_hogares": ["ID", "Codigo_Hogar", "Autor", "Parentesco", "Calificacion", "Comentario", "Fecha_Hora"],
    "productos": ["ID", "Vendedor", "ID_Vendedor", "Nombre", "Categoria", "Descripcion", "Pais", "Ciudad",
                  "Precio", "Stock", "Foto_URL", "Cobra_Envio", "Costo_Envio", "Destacado", "Activo", "Tipo", "Modalidad"],
    "ordenes": ["ID", "ID_Producto", "Vendedor", "ID_Vendedor", "Comprador", "Cantidad", "Total", "Comision",
                "Neto_Vendedor", "Envio", "Estado_Pago", "Comprobante_URL", "Comprobante_Hash", "Estado_Envio", "Guia", "Transportadora",
                "Fecha_Hora"],
    "servicios_pro": ["ID", "Profesional", "Profesion", "Resumen_CV", "Tarifa", "Disponibilidad",
                      "Ciudad", "Activo"],
    "reservas_pro": ["ID", "ID_Servicio", "Cliente", "Fecha", "Monto", "Comision", "Neto_Profesional",
                     "Estado_Pago", "Estado_Servicio", "Liquidado"],
    "referidos": ["ID", "Codigo_Ref", "Dueno", "Referido", "Fecha", "Estado", "Recompensa"],
    "codigos_ref": ["Codigo_Ref", "Dueno", "Tipo_Recompensa", "Valor", "Usos", "Activo"],
    "optin_correos": ["ID", "Correo", "Usuario", "Nombre", "Rol", "Ciudad", "Zona",
                      "Origen", "Estado", "Fecha_Hora", "Actualizado_En"],
    "campanas_correo_log": ["ID_Campana", "Fecha_Hora", "Remitente_Marca", "Asunto",
                            "Total_Candidatos", "Enviados_OK", "Fallidos", "Detalle", "Actor"],
    "config_membresias_roles": ["Rol", "Membresia_Ciclo_COP", "Cuota_Por_Cita_COP",
                                "Dias_Ciclo", "Destaque_Extra_COP", "Actualizado_En"],
    "cobros_membresia_citas": ["ID_Cobro", "ID_Reserva_O_Cita", "Usuario_O_Pro", "Rol",
                               "Monto_Bruto_COP", "Descuento_Membresia_COP", "Neto_COP",
                               "Acumulado_Membresia_COP", "Saldo_Pendiente_COP", "Fecha_Hora"],
    "solicitudes_auxiliares": ["ID_Solicitud", "Nombre", "Documento", "Rol", "Especialidad",
                             "Ciudad", "Zona_Localidad", "Es_Ciudad_Grande", "Dias_Disp",
                             "Franjas_Disp", "Soporte_URL", "Estado_Verificacion",
                             "Observacion_Verif", "Calificacion_Prom", "Resenas_Count",
                             "Tasa_Cumplimiento", "Destacado_Activo", "Fecha_Hora"],
    "destaques_membresias": ["ID_Destaque", "Entidad_Tipo", "Entidad_ID", "Titulo",
                             "Categoria", "Ciudad", "Zona", "Plan_Nombre", "Monto_COP",
                             "Inicio_En", "Vence_En", "Estado", "Creado_En"],
    "tickets_custodia_qr": ["ID_Ticket", "ID_Servicio_O_Cita", "Prestador", "Cliente",
                            "Fecha_Servicio", "Franja_Horaria", "Modalidad",
                            "Minutos_Pactados", "Monto_Custodia_COP", "Estado_Custodia",
                            "QR_Apertura", "QR_Cierre", "Escaneado_Apertura_En",
                            "Escaneado_Cierre_En", "Minutos_Reales", "Condiciones_OK",
                            "Motivo_Retencion", "Creado_En"],
    "intermediacion_hogares": ["ID_Caso", "Codigo_Hogar", "Nombre_Hogar", "Solicitante",
                               "Parentesco", "Ciudad", "Fecha_Visita", "Estado_Proceso",
                               "Contacto_Directo_Habilitado", "Ingreso_Confirmado",
                               "Fecha_Ingreso", "Base_Comision_COP", "Comision_25_Topada_COP",
                               "Creado_En"],
}

N.ESQUEMA.update(ESQUEMA_EXTRA_TENANT)
N.ESQUEMA_CONTROL.update(ESQUEMA_EXTRA_CONTROL)
# Registros que no deben poder editarse una vez escritos
# ordenes y reservas_pro NO son protegidas: cambian de estado (pago, envío, guía)
N.PROTEGIDAS.update({"act_ejecucion", "rondas", "notas_soapie_adendums"})

# Comisión de la plataforma. Cámbiala aquí (o léela de Secrets).
COMISION_FIJA_COP = 10_000        # ej: venta de 150.000 -> vendedor 140.000
COMISION_PORCENTAJE = 0.0         # si prefieres %, pon 0.07 y deja la fija en 0


# ──────────────────────────────────────────────────────────────
# Protocolos y emergencias
# ──────────────────────────────────────────────────────────────
EMERGENCIAS_DEFECTO = {
    "Bogotá": [("Línea de emergencias", "123"), ("Cruz Roja", "132"), ("Bomberos", "119")],
    "Medellín": [("Línea de emergencias", "123"), ("Cruz Roja", "132"), ("Bomberos", "119")],
    "Cali": [("Línea de emergencias", "123"), ("Cruz Roja", "132"), ("Bomberos", "119")],
}


def sembrar_emergencias(ciudad):
    """Crea los números base de la ciudad si aún no existen (el admin puede editarlos)."""
    df = N.leer("emergencias")
    if not df.empty and (df["Ciudad"] == ciudad).any():
        return 0
    n = 0
    for i, (serv, tel) in enumerate(EMERGENCIAS_DEFECTO.get(ciudad, EMERGENCIAS_DEFECTO["Bogotá"])):
        N.agregar("emergencias", {"ID": N.nueva_id("EM"), "Ciudad": ciudad, "Servicio": serv,
                                  "Telefono": tel, "Notas": "", "Orden": i, "Activo": "SI"})
        n += 1
    return n


def emergencias_de(ciudad):
    df = N.leer("emergencias")
    df = df[(df["Ciudad"] == ciudad) & (df["Activo"].str.upper() != "NO")]
    df = df.assign(_o=df["Orden"].map(N._num)).sort_values("_o")
    return df.drop(columns=["_o"]).to_dict("records")


def protocolos_para(ciudad="", entidad="", categoria=""):
    """Protocolos aplicables: los generales + los de esa ciudad + los que pida esa entidad (EPS, Secretaría)."""
    df = N.leer("protocolos")
    df = df[df["Activo"].str.upper() != "NO"]
    ok = (df["Ciudad"].isin(["", ciudad])) & (df["Entidad"].isin(["", entidad]))
    if categoria:
        ok &= df["Categoria"] == categoria
    return df[ok].to_dict("records")


def guardar_protocolo(titulo, contenido, autor, categoria="General", ciudad="", entidad=""):
    pid = N.nueva_id("PR")
    N.agregar("protocolos", {"ID": pid, "Titulo": titulo, "Categoria": categoria, "Ciudad": ciudad,
                             "Entidad": entidad, "Contenido": contenido, "Version": "1",
                             "Activo": "SI", "Autor": autor, "Fecha_Hora": N.fmt_fh()})
    return pid


# ──────────────────────────────────────────────────────────────
# Actividades: inicio / fin con evidencia obligatoria
# ──────────────────────────────────────────────────────────────
def iniciar_actividad(id_actividad, responsable):
    eid = N.nueva_id("AE")
    N.agregar("act_ejecucion", {"ID": eid, "ID_Actividad": id_actividad, "Fecha": N.hoy().isoformat(),
                                "Responsable": responsable, "Hora_Inicio": N.fmt_fh(), "Hora_Fin": "",
                                "Estado": "En curso", "Evidencia_IDs": "", "Nota": ""})
    return eid


def finalizar_actividad(id_ejecucion, evidencia_ids, nota=""):
    """No deja finalizar sin evidencia. Nota: act_ejecucion es PROTEGIDA, así que
    el cierre se registra como una fila nueva (append-only), no editando la de inicio."""
    if not evidencia_ids:
        raise ValueError("Debes subir al menos una evidencia para finalizar la actividad.")
    ini = N.leer("act_ejecucion")
    ini = ini[ini["ID"] == id_ejecucion]
    if ini.empty:
        raise KeyError(id_ejecucion)
    base = ini.iloc[0]
    N.agregar("act_ejecucion", {"ID": id_ejecucion + "-FIN", "ID_Actividad": base["ID_Actividad"],
                                "Fecha": base["Fecha"], "Responsable": base["Responsable"],
                                "Hora_Inicio": base["Hora_Inicio"], "Hora_Fin": N.fmt_fh(),
                                "Estado": "Finalizada", "Evidencia_IDs": ",".join(evidencia_ids),
                                "Nota": nota})


# ──────────────────────────────────────────────────────────────
# Rondas con evidencia
# ──────────────────────────────────────────────────────────────
def registrar_ronda(tipo, turno, responsable, cedula, hallazgo, evidencia_id):
    if not evidencia_id:
        raise ValueError("La ronda requiere evidencia (foto).")
    rid = N.nueva_id("RD")
    N.agregar("rondas", {"ID": rid, "Fecha_Hora": N.fmt_fh(), "Tipo": tipo, "Turno": turno,
                         "Responsable": responsable, "Cedula": cedula, "Hallazgo": hallazgo,
                         "Evidencia_ID": evidencia_id, "Estado": "Cumplida"})
    return rid


def rondas_pendientes(intervalo_horas=2, desde="22:00", hasta="06:00"):
    """Horas de ronda de la ventana nocturna actual que aún no tienen registro.
    Ventana: de `desde` a `hasta` (cruza la medianoche). Fuera de la ventana devuelve []."""
    from datetime import datetime
    ahora = N.ahora().replace(tzinfo=None)
    hd, hh = int(desde[:2]), int(hasta[:2])
    if ahora.hour >= hd:
        ini = ahora.replace(hour=hd, minute=0, second=0, microsecond=0)
    elif ahora.hour < hh:
        ini = (ahora - timedelta(days=1)).replace(hour=hd, minute=0, second=0, microsecond=0)
    else:
        return []
    largo = ((hh - hd) % 24) or 24
    fin_ventana = ini + timedelta(hours=largo)
    df = N.leer("rondas")
    marcas = []
    if not df.empty:
        for f in df["Fecha_Hora"]:
            try:
                marcas.append(datetime.strptime(str(f)[:16], "%Y-%m-%d %H:%M"))
            except ValueError:
                continue
    pendientes, slot = [], ini
    while slot <= ahora and slot < fin_ventana:
        sig = slot + timedelta(hours=intervalo_horas)
        if sig <= ahora and not any(slot <= m < sig for m in marcas):
            pendientes.append(slot.strftime("%H:%M"))
        slot = sig
    return pendientes


# ──────────────────────────────────────────────────────────────
# Portal de familias (solo lectura) + purga a medianoche
# ──────────────────────────────────────────────────────────────
def crear_acceso_familia(cedula, parentesco, consentimiento, correo="", usuario_custom="", clave_custom=""):
    if not consentimiento:
        raise ValueError("Se requiere el consentimiento informado de tratamiento de datos.")
    usuario = (usuario_custom.strip().lower() if usuario_custom.strip() else "fam-" + _s.token_hex(3))
    df = N.leer("acceso_familia")
    if not df.empty and "Usuario" in df.columns and (df["Usuario"].str.lower() == usuario).any():
        raise ValueError("Ese nombre de usuario ya existe. Elige otro.")
    clave = clave_custom.strip() if len(clave_custom.strip()) >= 6 else N.clave_temporal()
    N.agregar("acceso_familia", {"Usuario": usuario, "Password": N.hash_pw(clave), "Cedula": cedula,
                                 "Parentesco": parentesco, "Correo": correo.strip().lower(),
                                 "Consentimiento": N.fmt_fh(), "Activo": "SI", "Creado": N.hoy().isoformat()})
    return usuario, clave

def actualizar_credenciales_familia(usuario_actual, nuevo_usuario="", nueva_clave="", nuevo_correo=""):
    df = N.leer("acceso_familia")
    if df.empty or "Usuario" not in df.columns:
        raise ValueError("No se encontró el perfil familiar.")
    u_act = usuario_actual.strip().lower()
    if not (df["Usuario"].str.lower() == u_act).any():
        raise ValueError("Usuario actual no encontrado.")
    cambios, u_fin = {}, u_act
    if nuevo_usuario.strip() and nuevo_usuario.strip().lower() != u_act:
        u_new = nuevo_usuario.strip().lower()
        if (df["Usuario"].str.lower() == u_new).any():
            raise ValueError("Ese nombre de usuario ya está en uso.")
        cambios["Usuario"], u_fin = u_new, u_new
    if nueva_clave.strip():
        if len(nueva_clave.strip()) < 6:
            raise ValueError("La contraseña debe tener al menos 6 caracteres.")
        cambios["Password"] = N.hash_pw(nueva_clave.strip())
    if nuevo_correo.strip():
        if "@" not in nuevo_correo or "." not in nuevo_correo.split("@")[-1]:
            raise ValueError("Ingresa un correo electrónico válido.")
        cambios["Correo"] = nuevo_correo.strip().lower()
        try:
            tid_t, _ = N._resolver("acceso_familia")
            if N._libro(tid_t) is not None:
                ws = N._hoja(tid_t, "acceso_familia"); h = ws.row_values(1)
                if "Correo" not in h:
                    ws.update(range_name="A1", values=[h + ["Correo"]], value_input_option="RAW")
                    N.limpiar_cache()
        except Exception:
            pass
    if cambios:
        u_orig = df.loc[df["Usuario"].str.lower() == u_act, "Usuario"].iloc[0]
        N.actualizar("acceso_familia", "Usuario", u_orig, cambios)
    return u_fin


def autenticar_familia(usuario, password):
    import seguridad as _SEG
    _cubo = f"login_fam_{str(usuario).strip().lower()}"
    _SEG.verificar_limite_intentos(_cubo)
    df = N.leer("acceso_familia")
    f = df[(df["Usuario"].str.lower() == usuario.strip().lower()) & (df["Activo"].str.upper() != "NO")]
    if f.empty:
        N.verificar_pw(password, N._DUMMY)
        return None
    reg = f.iloc[0]
    if N.verificar_pw(password, reg["Password"]):
        _SEG.limpiar_intentos(_cubo)
        return reg.to_dict()
    _SEG.registrar_fallo(_cubo)
    return None


def evidencias_de_hoy(cedula):
    """Evidencias del día del residente vinculado MÁS las grupales (TODOS)."""
    df = N.leer("evidencia_familia")
    if df.empty:
        return []
    ceds = df["Cedula"].astype(str).str.strip()
    return df[ceds.isin([str(cedula), "TODOS"]) & (df["Fecha"] == N.hoy().isoformat())].to_dict("records")


def guardar_video_familia(datos, nombre_archivo, cedula, autor, mime="video/mp4"):
    """Guarda un video corto de evidencia en Google Drive (o disco local) y devuelve VID:<ID>."""
    import streamlit as _st
    cfg = N.cargar_config(_st.secrets) if hasattr(N, "cargar_config") else dict(_st.secrets)
    nom_res = "Grupo_General" if str(cedula) == "TODOS" else str(cedula)
    fila = N.guardar_archivo(cfg, str(cedula), nom_res, "Evidencia_Familia_Video", nombre_archivo, datos, mime, autor)
    return f"VID:{fila['ID']}"


def bytes_video_familia(archivo_id):
    """Recupera los bytes de un video guardado con prefijo VID:<ID>."""
    try:
        import streamlit as _st
        vid_id = str(archivo_id).replace("VID:", "", 1).strip()
        fila = N.buscar_archivo(vid_id)
        if not fila:
            return None
        cfg = N.cargar_config(_st.secrets) if hasattr(N, "cargar_config") else dict(_st.secrets)
        return N.leer_archivo(cfg, fila)
    except Exception:
        return None


def _borrar_video_id(archivo_id):
    """Elimina el video físico de Google Drive y/o disco local en la purga nocturna."""
    try:
        import os as _os, streamlit as _st
        vid_id = str(archivo_id).replace("VID:", "", 1).strip()
        fila = N.buscar_archivo(vid_id)
        if not fila:
            return
        rl = str(fila.get("Ruta_Local", "") or "")
        if rl and _os.path.exists(rl):
            try:
                _os.remove(rl)
            except Exception:
                pass
        did = str(fila.get("Drive_ID", "") or "")
        if did and did not in ("hoja", "local", ""):
            try:
                cfg = N.cargar_config(_st.secrets) if hasattr(N, "cargar_config") else dict(_st.secrets)
                a = N._auth(cfg)
                a["drive"].delete(f"https://www.googleapis.com/drive/v3/files/{did}")
            except Exception:
                pass
    except Exception:
        pass


def purgar_evidencia_familia(borrar_archivo=None):
    """Llamar a las 00:00 (cron / GitHub Actions / Cloud Scheduler). Borra SOLO evidencia_familia
    de días anteriores. NO toca notas clínicas (la ley exige conservarlas).
    `borrar_archivo(archivo_id)` es un callback para borrar el archivo físico (Drive/local)."""
    df = N.leer("evidencia_familia", fresco=True)
    viejas = df[df["Fecha"] < N.hoy().isoformat()]
    aids_viejas = [str(a) for a in viejas["Archivo_ID"] if a]
    aids_vid = [a for a in aids_viejas if a.startswith("VID:")]
    aids_fot = [a for a in aids_viejas if not a.startswith("VID:")]
    for av in aids_vid:
        _borrar_video_id(av)
    if borrar_archivo:
        for aid in aids_fot:
            borrar_archivo(aid)
    else:
        borrar_fotos(aids_fot)
    if not hasattr(N, "reescribir_tabla"):
        raise RuntimeError("Falta añadir reescribir_tabla() a nucleo.py (ver GUIA.md, paso 3).")
    _reescribir_tabla("evidencia_familia", df[df["Fecha"] >= N.hoy().isoformat()])
    return len(viejas)


# ──────────────────────────────────────────────────────────────
# Dinero: comisiones, marketplace, servicios, referidos
# ──────────────────────────────────────────────────────────────
def calcular_comision(total):
    total = N._num(total)
    com = COMISION_FIJA_COP + total * COMISION_PORCENTAJE
    com = min(com, total)
    return round(com), round(total - com)


def crear_orden(id_producto, comprador, cantidad=1):
    p = N.leer("productos")
    p = p[p["ID"] == id_producto]
    if p.empty:
        raise KeyError(id_producto)
    p = p.iloc[0]
    cant = int(cantidad)
    if cant < 1 or cant > 500:
        raise ValueError("La cantidad debe estar entre 1 y 500.")
    stk = int(N._num(p["Stock"]))
    if cant > stk:
        raise ValueError("No hay stock suficiente.")
    envio = N._num(p["Costo_Envio"]) if str(p["Cobra_Envio"]).upper() == "SI" else 0
    subtotal = N._num(p["Precio"]) * cant
    com, neto = calcular_comision(subtotal)           # comisión solo sobre el producto
    oid = N.nueva_id("OR")
    N.agregar("ordenes", {"ID": oid, "ID_Producto": id_producto, "Vendedor": p["Vendedor"],
                          "Comprador": comprador, "Cantidad": cant, "Total": subtotal + envio,
                          "Comision": com, "Neto_Vendedor": neto + envio, "Envio": envio,
                          "Estado_Pago": "Pendiente", "Estado_Envio": "Por despachar", "Guia": "",
                          "Transportadora": "", "Fecha_Hora": N.fmt_fh()})
    try:
        N.actualizar("productos", "ID", id_producto, {"Stock": max(0, stk - cant)})
    except Exception:
        pass
    return oid          # aquí se dispara la notificación al vendedor (WhatsApp/correo)


def reservar_servicio(id_servicio, cliente, fecha):
    s = N.leer("servicios_pro")
    s = s[s["ID"] == id_servicio]
    if s.empty:
        raise KeyError(id_servicio)
    monto = N._num(s.iloc[0]["Tarifa"])
    com, neto = calcular_comision(monto)
    rid = N.nueva_id("RS")
    N.agregar("reservas_pro", {"ID": rid, "ID_Servicio": id_servicio, "Cliente": cliente,
                               "Fecha": fecha, "Monto": monto, "Comision": com,
                               "Neto_Profesional": neto, "Estado_Pago": "Pendiente",
                               "Estado_Servicio": "Programado", "Liquidado": "NO"})
    return rid


def generar_codigo_ref(dueno, tipo="descuento", valor=10):
    cod = "REF-" + "".join(_s.choice(N._ALF) for _ in range(6))
    N.agregar("codigos_ref", {"Codigo_Ref": cod, "Dueno": dueno, "Tipo_Recompensa": tipo,
                              "Valor": valor, "Usos": 0, "Activo": "SI"})
    return cod


def usar_codigo_ref(codigo, nuevo_cliente):
    df = N.leer("codigos_ref")
    f = df[(df["Codigo_Ref"].str.upper() == codigo.strip().upper()) & (df["Activo"] == "SI")]
    if f.empty:
        raise KeyError("Código de referido inválido.")
    r = f.iloc[0]
    if r["Dueno"] == nuevo_cliente:
        raise ValueError("No puedes usar tu propio código.")
    N.agregar("referidos", {"ID": N.nueva_id("RF"), "Codigo_Ref": r["Codigo_Ref"], "Dueno": r["Dueno"],
                            "Referido": nuevo_cliente, "Fecha": N.hoy().isoformat(),
                            "Estado": "Pendiente de pago", "Recompensa": f"{r['Tipo_Recompensa']}:{r['Valor']}"})
    N.actualizar("codigos_ref", "Codigo_Ref", r["Codigo_Ref"], {"Usos": int(N._num(r["Usos"])) + 1})


# ──────────────────────────────────────────────────────────────
# Directorio de hogares (estilo seniior.co) con recomendación
# ──────────────────────────────────────────────────────────────
def recomendar_hogares(ciudad="", presupuesto=None, servicios_req=(), top=10):
    """Ranking propio: destacados (pagan) + puntaje interno + ajuste a lo que la persona necesita."""
    df = N.leer("directorio_hogares")
    df = df[df["Activo"].str.upper() != "NO"]
    if ciudad:
        df = df[df["Ciudad"].str.lower() == ciudad.lower()]
    filas = []
    try:   # bono por puntualidad de pago, reutiliza tu ranking existente
        bono = {x["Nombre"]: min(25, N._num(x["Puntaje"]) / 4) for x in N.ranking_puntualidad() if x.get("Elegible")}
    except Exception:
        bono = {}
    for r in df.to_dict("records"):
        ptos = N._num(r["Puntaje_Interno"])
        if str(r["Destacado"]).upper() == "SI":
            ptos += 20
        tiene = {x.strip().lower() for x in str(r["Servicios"]).split(",")}
        ptos += 10 * sum(1 for x in servicios_req if x.lower() in tiene)
        if presupuesto and N._num(r["Tarifa_Desde"]) > presupuesto:
            ptos -= 30
        if int(N._num(r["Cupos"])) <= 0:
            ptos -= 15
        ptos += bono.get(r["Nombre"], 0)
        filas.append((ptos, r))
    return [r for _, r in sorted(filas, key=lambda x: -x[0])][:top]


# ──────────────────────────────────────────────────────────────
# Enlace de cobro por WhatsApp
# ──────────────────────────────────────────────────────────────
def link_cobro_whatsapp(telefono_destino, residente, monto, cuenta_txt):
    from urllib.parse import quote
    msg = (f"Hola, le recordamos el pago de la mensualidad de {residente} por {N.cop(monto)}. "
           f"Puede pagar en: {cuenta_txt}. Cuando pague, envíenos el comprobante por aquí. Gracias.")
    tel = "".join(c for c in str(telefono_destino) if c.isdigit())
    if len(tel) == 10:
        tel = "57" + tel
    return f"https://wa.me/{tel}?text={quote(msg)}"


# ──────────────────────────────────────────────────────────────
# AUTO-INSTALACIÓN: lo que antes había que pegar a mano en nucleo.py
# ──────────────────────────────────────────────────────────────
import os


def _reescribir_tabla(nombre, df, tid=None):
    """Reemplaza todo el contenido de una tabla (purgas). Respeta las tablas protegidas."""
    tid, cols = N._resolver(nombre, tid)
    if nombre in N.PROTEGIDAS:
        raise PermissionError(f"'{nombre}' es inalterable.")
    df = N._normalizar(df, cols)
    if N._libro(tid) is None:
        N._guardar_csv(tid, nombre, df)
    else:
        ws = N._hoja(tid, nombre)
        N._con_reintento(lambda: ws.clear())
        N._con_reintento(lambda: ws.update(range_name="A1", values=[list(cols)] + df.values.tolist(), value_input_option="RAW"))
    N._store(tid)["tablas"].pop(nombre, None)


if not hasattr(N, "reescribir_tabla"):
    N.reescribir_tabla = _reescribir_tabla

_PAG_NUEVAS = [
    ("Protocolos", "📋", "Protocolos y emergencias", None, {N.R_ADMIN, N.R_ENF, N.R_AUX, N.R_MED}),
    ("Actividades", "🎯", "Actividades y rondas", "Enfermeria", {N.R_ADMIN, N.R_ENF, N.R_AUX}),
    ("PortalFamilia", "👨‍👩‍👧", "Portal de familias (admin)", "Familias", {N.R_ADMIN, N.R_FAM}),
    ("Chatbot", "💬", "Asistente", None, None),
]
for _p in _PAG_NUEVAS:
    if not any(x[0] == _p[0] for x in N.PAGINAS_GERIATRICO):
        # se insertan antes de «Admin» (última entrada)
        N.PAGINAS_GERIATRICO.insert(max(len(N.PAGINAS_GERIATRICO) - 1, 0), _p)


# ──────────────────────────────────────────────────────────────
# Evidencias (fotos) — GRATIS y persistentes.
# La foto se comprime (~30 KB), se convierte a texto y se guarda en la pestaña `fotos` de la hoja
# de Google del geriátrico. Así NO se pierde cuando Streamlit Cloud reinicia y no cuesta nada.
# (Si no se puede comprimir, usa el disco local como antes.)
# ──────────────────────────────────────────────────────────────
import base64
import io

_TROZO = 40_000          # límite seguro por celda de Google Sheets (50.000 caracteres)
_MAX_B64 = 120_000       # máx. ~3 celdas por foto


def _comprimir(contenido):
    """Devuelve JPEG pequeño (bytes) o None si no se pudo."""
    try:
        from PIL import Image, ImageOps
        im = Image.open(io.BytesIO(contenido))
        im = ImageOps.exif_transpose(im).convert("RGB")
        for lado, calidad in ((720, 70), (600, 62), (480, 55), (360, 50)):
            c = im.copy()
            c.thumbnail((lado, lado))
            buf = io.BytesIO()
            c.save(buf, "JPEG", quality=calidad, optimize=True)
            if len(base64.b64encode(buf.getvalue())) <= _MAX_B64:
                return buf.getvalue()
    except Exception:
        return None
    return None


def guardar_evidencia(contenido, nombre, cedula="", categoria="Evidencia", autor=""):
    from PIL import Image
    from io import BytesIO
    try:
        _im = Image.open(BytesIO(contenido))
        _im.verify()
    except Exception:
        raise ValueError("Archivo rechazado: solo se permiten imágenes reales (JPG, PNG, WEBP).")
    aid = N.nueva_id("EV")
    jpg = _comprimir(contenido)
    ruta, drive, tam = "", "", len(contenido)
    if jpg is not None:
        b64 = base64.b64encode(jpg).decode("ascii")
        for k in range(0, len(b64), _TROZO):
            N.agregar("fotos", {"ID": aid, "Parte": k // _TROZO, "Datos": b64[k:k + _TROZO]})
        drive, tam, nombre = "hoja", len(jpg), os.path.splitext(os.path.basename(nombre))[0] + ".jpg"
    else:
        tid = N.tenant_actual() or "demo"
        carpeta = os.path.join(N.DATA_DIR, "".join(c if c.isalnum() or c in "-_" else "_" for c in tid), "evidencias")
        os.makedirs(carpeta, exist_ok=True)
        ruta = os.path.join(carpeta, f"{aid}_{os.path.basename(nombre)}")
        with open(ruta, "wb") as f:
            f.write(contenido)
    N.agregar("archivos", {"ID": aid, "Cedula": cedula, "Categoria": categoria, "Nombre": os.path.basename(nombre),
                           "Drive_ID": drive, "Ruta_Local": ruta, "Fecha_Hora": N.fmt_fh(), "Autor": autor,
                           "Tamano": tam})
    return aid


def bytes_evidencia(aid):
    if not aid:
        return None
    df = N.leer("archivos")
    f = df[df["ID"] == aid]
    if f.empty:
        return None
    reg = f.iloc[0]
    if reg["Drive_ID"] == "hoja":
        ft = N.leer("fotos")
        ft = ft[ft["ID"] == aid]
        if ft.empty:
            return None
        ft = ft.assign(_p=ft["Parte"].map(lambda x: int(N._num(x)))).sort_values("_p")
        try:
            return base64.b64decode("".join(ft["Datos"].tolist()))
        except Exception:
            return None
    if reg["Ruta_Local"] and os.path.exists(reg["Ruta_Local"]):
        with open(reg["Ruta_Local"], "rb") as fh:
            return fh.read()
    return None


def borrar_archivo_local(aid):
    """Borra la foto (hoja o disco). Para purgas puntuales."""
    borrar_fotos([aid])


def borrar_fotos(ids):
    ids = {i for i in ids if i}
    if not ids:
        return
    ar = N.leer("archivos", fresco=True)
    for r in ar[ar["ID"].isin(ids)].to_dict("records"):
        if r["Ruta_Local"]:
            try:
                os.remove(r["Ruta_Local"])
            except OSError:
                pass
    ft = N.leer("fotos", fresco=True)
    if not ft.empty and ft["ID"].isin(ids).any():
        _reescribir_tabla("fotos", ft[~ft["ID"].isin(ids)])
    # `archivos` puede ser protegida (auditoría); si lo es, se deja el índice y solo se borra el contenido
    try:
        if ar["ID"].isin(ids).any():
            _reescribir_tabla("archivos", ar[~ar["ID"].isin(ids)])
    except PermissionError:
        pass


def purga_diaria_si_toca():
    """BORRADO DE LAS 12 DE LA NOCHE, GRATIS y sin programador de tareas.
    Se llama cada vez que alguien entra a la app o al portal: si todavía no se ha hecho la purga de HOY,
    borra las evidencias de familias de días anteriores (fotos incluidas). No toca notas clínicas."""
    try:
        hoy = N.hoy().isoformat()
        pg = N.leer("purgas")
        if not pg.empty and (pg["Fecha"] == hoy).any():
            return 0
        n = purgar_evidencia_familia(borrar_archivo=None)
        N.agregar("purgas", {"Fecha": hoy, "Borradas": n})
        return n
    except Exception:
        return 0


def publicar_a_familia(cedula, tipo, descripcion, aid, autor):
    N.agregar("evidencia_familia", {"ID": N.nueva_id("EF"), "Cedula": cedula, "Fecha": N.hoy().isoformat(), "Tipo": tipo,
                                    "Descripcion": descripcion, "Archivo_ID": aid, "Autor": autor, "Fecha_Hora": N.fmt_fh()})


# ──────────────────────────────────────────────────────────────
# NUEVO · Cambio de turno, pagos de familia + certificado, paquetes de actividades,
#         descuento de referidos y textos legales
# ──────────────────────────────────────────────────────────────
N.ESQUEMA.update({
    "turnos_entrega": ["ID", "Fecha_Hora", "Turno_Sale", "Responsable_Sale", "Turno_Entra",
                       "Responsable_Entra", "Novedades", "Pendientes"],
})
N.ESQUEMA_CONTROL.update({
    "paquetes_actividades": ["ID", "Nombre", "Descripcion", "Precio", "Frecuencia", "Actividades", "Activo"],
    "compras_paquetes": ["ID", "Geriatrico", "ID_Paquete", "Precio_Lista", "Descuento", "Precio_Final",
                         "Codigo_Ref", "Estado_Pago", "Instalado", "Fecha_Hora"],
})
N.PROTEGIDAS.update({"turnos_entrega", "pagos_familia"})   # solo-anexar: son registros de auditoría

for _p in [
    ("Turnos", "🔄", "Cambio de turno", None, {N.R_ADMIN, N.R_ENF, N.R_AUX, N.R_MED}),
    ("PagosFamilia", "🧾", "Pagos y certificados", "Familias", {N.R_ADMIN}),
    ("Paquetes", "📦", "Paquetes de actividades", None, {N.R_ADMIN}),
]:
    if not any(x[0] == _p[0] for x in N.PAGINAS_GERIATRICO):
        N.PAGINAS_GERIATRICO.insert(max(len(N.PAGINAS_GERIATRICO) - 1, 0), _p)


# ── Cambio de turno ──────────────────────────────────────────
def pendientes_del_dia():
    """Texto con lo que el turno entrante debe saber: actividades sin finalizar y rondas pendientes."""
    out = []
    act = N.leer("actividades")
    ej = N.leer("act_ejecucion")
    hoy = N.hoy().isoformat()
    if not act.empty:
        hechas = set(ej[(ej["Fecha"] == hoy) & (ej["Estado"] == "Finalizada")]["ID_Actividad"]) if not ej.empty else set()
        for a in act[act["Activa"].str.upper() != "NO"].to_dict("records"):
            if a["ID"] not in hechas:
                out.append(f"Actividad pendiente: {a['Titulo']}")
    try:
        for h in rondas_pendientes(2):
            out.append(f"Ronda sin registrar: {h}")
    except Exception:
        pass
    return "; ".join(out)


def registrar_entrega_turno(turno_sale, resp_sale, turno_entra, resp_entra, novedades, pendientes):
    if not novedades.strip():
        raise ValueError("Escriba las novedades del turno (si no hubo, escriba «Sin novedades»).")
    tid = N.nueva_id("TE")
    N.agregar("turnos_entrega", {"ID": tid, "Fecha_Hora": N.fmt_fh(), "Turno_Sale": turno_sale,
                                 "Responsable_Sale": resp_sale, "Turno_Entra": turno_entra,
                                 "Responsable_Entra": resp_entra, "Novedades": novedades.strip(),
                                 "Pendientes": pendientes})
    return tid


# ── Pagos de familia y certificado ───────────────────────────
def registrar_pago_familia(cedula, mes, monto, referencia, usuario):
    if N._num(monto) <= 0:
        raise ValueError("El monto debe ser mayor a cero.")
    res = N.leer("residentes")
    f = res[res["Cedula"] == str(cedula)]
    pagado_hasta, atraso = "", ""
    if not f.empty:
        ant = N.parsear_fecha(f.iloc[0].get("Pagado_Hasta", ""))
        atraso = (N.hoy() - ant).days if ant else ""
        nueva = N.sumar_meses(max(ant or N.hoy(), N.hoy()), 1)
        pagado_hasta = nueva.isoformat()
        N.actualizar("residentes", "Cedula", str(cedula), {"Pagado_Hasta": pagado_hasta})
    pid = N.nueva_id("PF")
    N.agregar("pagos_familia", {
        "ID": pid,
        "Cedula": str(cedula),
        "Fecha": N.hoy().isoformat(),
        "Mes": mes,
        "Monto": monto,
        "Metodo": referencia or "Otro",
        "Referencia": referencia,
        "Pagado_Hasta": pagado_hasta,
        "Dias_Atraso": atraso,
        "Fecha_Hora": N.fmt_fh(),
        "Autor": usuario,
        "Registrado_Por": usuario,
    })
    return pid


def certificado_pago_html(pago_id, nombre_geriatrico, nombre_residente):
    """Constancia de pago imprimible (HTML). NO es factura electrónica ni documento tributario."""
    df = N.leer("pagos_familia")
    f = df[df["ID"] == pago_id]
    if f.empty:
        raise KeyError(pago_id)
    r = f.iloc[0]
    return f"""<!doctype html><html lang="es"><meta charset="utf-8"><title>Constancia de pago {r['ID']}</title>
<body style="font-family:Arial,sans-serif;max-width:640px;margin:40px auto;color:#222">
<h2 style="text-align:center">{_esc_html(nombre_geriatrico)}</h2>
<h3 style="text-align:center">CONSTANCIA DE PAGO</h3>
<p>El hogar <b>{_esc_html(nombre_geriatrico)}</b> hace constar que recibió el pago correspondiente al mes de <b>{_esc_html(r.get('Mes') or r.get('Fecha', ''))}</b>
por valor de <b>{N.cop(N._num(r['Monto']))}</b>, a favor del residente <b>{_esc_html(nombre_residente)}</b>.</p>
<p>Referencia: {_esc_html(r.get('Referencia') or r.get('Metodo') or '—')}<br>Constancia N.º: {_esc_html(r['ID'])}<br>Fecha de registro: {_esc_html(r.get('Fecha_Hora') or r.get('Fecha', ''))}</p>
<p style="margin-top:60px">_______________________________<br>Firma y sello de administración</p>
<p style="font-size:12px;color:#666">Este documento es una constancia de pago y no reemplaza una factura de venta.</p>
</body></html>"""


# ── Paquetes de actividades (el propietario las vende a los geriátricos) ──
def crear_paquete(nombre, descripcion, precio, frecuencia, actividades_texto):
    """`actividades_texto`: una actividad por línea con formato  Título | Descripción | Turno"""
    lineas = [l.strip() for l in actividades_texto.splitlines() if l.strip()]
    if not nombre.strip() or N._num(precio) <= 0 or not lineas:
        raise ValueError("Nombre, precio y al menos una actividad son obligatorios.")
    pid = N.nueva_id("PQ")
    N.agregar("paquetes_actividades", {"ID": pid, "Nombre": nombre.strip(), "Descripcion": descripcion.strip(),
                                       "Precio": precio, "Frecuencia": frecuencia,
                                       "Actividades": "\n".join(lineas), "Activo": "SI"})
    return pid


def solicitar_paquete(id_paquete, geriatrico, codigo_ref=""):
    df = N.leer("paquetes_actividades")
    f = df[df["ID"] == id_paquete]
    if f.empty:
        raise KeyError(id_paquete)
    lista = N._num(f.iloc[0]["Precio"])
    if codigo_ref.strip():
        final, desc, cod = aplicar_descuento_ref(codigo_ref, lista, geriatrico)
    else:
        final, desc, cod = lista, 0, ""
    cid = N.nueva_id("CP")
    N.agregar("compras_paquetes", {"ID": cid, "Geriatrico": geriatrico, "ID_Paquete": id_paquete,
                                   "Precio_Lista": lista, "Descuento": desc, "Precio_Final": final,
                                   "Codigo_Ref": cod, "Estado_Pago": "Pendiente", "Instalado": "NO",
                                   "Fecha_Hora": N.fmt_fh()})
    return cid, final


def instalar_paquete(id_compra, geriatrico):
    """Copia las actividades del paquete pagado a la tabla `actividades` del geriátrico."""
    cp = N.leer("compras_paquetes")
    c = cp[(cp["ID"] == id_compra) & (cp["Geriatrico"] == geriatrico)]
    if c.empty:
        raise KeyError(id_compra)
    c = c.iloc[0]
    if c["Estado_Pago"] != "Pagado":
        raise ValueError("El paquete aún no está pagado.")
    if str(c["Instalado"]).upper() == "SI":
        raise ValueError("Este paquete ya fue instalado.")
    pq = N.leer("paquetes_actividades")
    pq = pq[pq["ID"] == c["ID_Paquete"]].iloc[0]
    n = 0
    for linea in str(pq["Actividades"]).splitlines():
        partes = [x.strip() for x in linea.split("|")]
        N.agregar("actividades", {"ID": N.nueva_id("AC"), "Titulo": partes[0],
                                  "Descripcion": partes[1] if len(partes) > 1 else "",
                                  "Frecuencia": pq["Frecuencia"], "Turno": partes[2] if len(partes) > 2 else "Mañana",
                                  "Rol_Responsable": N.R_ENF, "Origen": f"Paquete {pq['Nombre']}", "Activa": "SI"})
        n += 1
    N.actualizar("compras_paquetes", "ID", id_compra, {"Instalado": "SI"})
    return n


# ── Descuento de referidos aplicado al facturar ──────────────
def aplicar_descuento_ref(codigo, monto, cliente):
    """Devuelve (monto_final, descuento, codigo). Tipos: descuento (%), dinero (COP), mes gratis (100 %)."""
    df = N.leer("codigos_ref")
    f = df[(df["Codigo_Ref"].str.upper() == codigo.strip().upper()) & (df["Activo"] == "SI")]
    if f.empty:
        raise KeyError("Código de referido inválido.")
    r = f.iloc[0]
    if r["Dueno"] == cliente:
        raise ValueError("No puedes usar tu propio código.")
    monto = N._num(monto)
    tipo, val = str(r["Tipo_Recompensa"]).lower(), N._num(r["Valor"])
    if "mes" in tipo:
        desc = monto
    elif "dinero" in tipo:
        desc = min(val, monto)
    else:
        desc = round(monto * min(val, 100) / 100)
    N.agregar("referidos", {"ID": N.nueva_id("RF"), "Codigo_Ref": r["Codigo_Ref"], "Dueno": r["Dueno"],
                            "Referido": cliente, "Fecha": N.hoy().isoformat(), "Estado": "Descuento aplicado",
                            "Recompensa": f"{r['Tipo_Recompensa']}:{r['Valor']}"})
    N.actualizar("codigos_ref", "Codigo_Ref", r["Codigo_Ref"], {"Usos": int(N._num(r["Usos"])) + 1})
    return monto - desc, desc, r["Codigo_Ref"]


# ── Textos legales (BORRADOR: que los revise un abogado) ─────
TEXTO_CONSENTIMIENTO = (
    "AUTORIZACIÓN DE TRATAMIENTO DE DATOS Y USO DE IMÁGENES. En cumplimiento de la Ley 1581 de 2012 y el "
    "Decreto 1377 de 2013, yo, acudiente del residente, autorizo de manera previa, expresa e informada al hogar "
    "geriátrico a tratar los datos personales y de salud (datos sensibles) del residente y a tomar y publicar, "
    "únicamente en el portal privado de la familia, fotografías de las actividades del día, con la finalidad de "
    "informar a la familia sobre su cuidado. Las imágenes se eliminan automáticamente al día siguiente. "
    "Entiendo que no estoy obligado a autorizar el tratamiento de datos sensibles, que puedo conocer, actualizar, "
    "rectificar y suprimir mis datos y revocar esta autorización en cualquier momento escribiendo al hogar, y que "
    "las notas clínicas se conservan por el término que exige la ley."
)


def sello_adendum(ad):
    import hashlib, hmac
    campos = ('ID_Adendum', 'ID_Nota_Original', 'Cedula', 'Fecha_Hora', 'Autor', 'Rol', 'Motivo', 'Contenido')
    base = '|'.join(str(ad.get(k, '')).replace('\r\n', '\n').strip() for k in campos)
    clave = N._clave_sello() if hasattr(N, '_clave_sello') else b''
    if clave:
        return 'H$' + hmac.new(clave, base.encode('utf-8'), hashlib.sha256).hexdigest()[:20].upper()
    return hashlib.sha256(base.encode('utf-8')).hexdigest()[:20].upper()


def registrar_adendum_soapie(id_nota_original, cedula, autor, rol, motivo, contenido):
    id_orig = str(id_nota_original or '').strip()
    ced_s = str(cedula or '').strip()
    mot_s = str(motivo or '').strip()
    txt_s = str(contenido or '').strip()
    if not id_orig or not ced_s:
        raise ValueError('Falta ID de nota original o cedula del residente.')
    if len(mot_s) < 5:
        raise ValueError('Indique un motivo claro para el adendum (minimo 5 caracteres).')
    if len(txt_s) < 10:
        raise ValueError('El contenido del adendum debe tener al menos 10 caracteres.')
    df_notas = N.leer('notas_soapie')
    if df_notas.empty or not (df_notas['ID_Nota'].astype(str).str.strip() == id_orig).any():
        raise ValueError('No se encontro la nota SOAPIE original sellada.')
    ad = {
        'ID_Adendum': N.nueva_id('ADENDUM'),
        'ID_Nota_Original': id_orig,
        'Cedula': ced_s,
        'Fecha_Hora': N.fmt_fh(),
        'Autor': str(autor or '').strip(),
        'Rol': str(rol or '').strip(),
        'Motivo': mot_s,
        'Contenido': txt_s,
    }
    ad['Sello_Adendum'] = sello_adendum(ad)
    N.agregar('notas_soapie_adendums', ad)
    N.log(ad['Autor'] or '?', 'ADENDUM_SOAPIE', f"{ced_s} · orig={id_orig} · {ad['ID_Adendum']}")
    return ad


def _es_correo_valido(correo):
    import re
    c = str(correo or '').strip().lower()
    return bool(re.match(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', c))


def registrar_optin_correo(correo, aceptado, usuario='', nombre='', rol='', ciudad='', zona='', origen='post_tyc'):
    c = str(correo or '').strip().lower()
    if not _es_correo_valido(c):
        raise ValueError('Ingrese un correo electrónico válido.')
    estado = 'activo' if bool(aceptado) else 'baja'
    ahora_str = N.fmt_fh()
    df = N.leer('optin_correos', tid=N.CONTROL)
    fila = {
        'ID': N.nueva_id('OPTIN'),
        'Correo': c,
        'Usuario': str(usuario or '').strip(),
        'Nombre': str(nombre or '').strip(),
        'Rol': str(rol or '').strip() or 'Usuario',
        'Ciudad': str(ciudad or '').strip(),
        'Zona': str(zona or '').strip(),
        'Origen': str(origen or 'post_tyc').strip(),
        'Estado': estado,
        'Fecha_Hora': ahora_str,
        'Actualizado_En': ahora_str,
    }
    if df is not None and not df.empty and 'Correo' in df.columns:
        mask = df['Correo'].astype(str).str.strip().str.lower() == c
        if mask.any():
            idx = df.index[mask][0]
            fila['ID'] = str(df.loc[idx, 'ID']).strip() or fila['ID']
            fila['Fecha_Hora'] = str(df.loc[idx, 'Fecha_Hora']).strip() or ahora_str
            for col in fila:
                if col not in df.columns:
                    df[col] = ''
                df.loc[idx, col] = fila[col]
            _reescribir_tabla('optin_correos', df, tid=N.CONTROL)
        else:
            N.agregar('optin_correos', fila, tid=N.CONTROL)
    else:
        N.agregar('optin_correos', fila, tid=N.CONTROL)
    try:
        N.log_control(fila['Usuario'] or c, 'OPTIN_CORREO', f"{c} · rol={fila['Rol']} · estado={estado} · origen={fila['Origen']}")
    except Exception:
        pass
    return fila


def listar_optin_correos(rol='', ciudad='', zona='', estado=''):
    df = N.leer('optin_correos', tid=N.CONTROL)
    if df is None or df.empty:
        return df
    res = df.copy()
    if rol and rol != 'Todos' and 'Rol' in res.columns:
        res = res[res['Rol'].astype(str).str.strip().str.lower() == str(rol).strip().lower()]
    if ciudad and ciudad.strip() and 'Ciudad' in res.columns:
        res = res[res['Ciudad'].astype(str).str.lower().str.contains(ciudad.strip().lower(), na=False)]
    if zona and zona.strip() and 'Zona' in res.columns:
        res = res[res['Zona'].astype(str).str.lower().str.contains(zona.strip().lower(), na=False)]
    if estado and estado != 'Todos' and 'Estado' in res.columns:
        res = res[res['Estado'].astype(str).str.strip().str.lower() == str(estado).strip().lower()]
    return res


def construir_campana_vitalmarket(asunto='', cuerpo_base=''):
    sub = str(asunto or '').strip() or 'Oportunidades, turnos y servicios activos en VitalMarket · Geriatría OS'
    cuerpo = str(cuerpo_base or '').strip() or (
        'Hola,\n\n'
        'En VitalMarket (ecosistema Geriatría OS) conectamos profesionales de salud y cuidado '
        '(auxiliares, enfermería, cuidadores, fisioterapeutas, médicos y prestadores) con familias, '
        'hogares geriátricos y pacientes que buscan atención confiable.\n\n'
        '• Publica o actualiza tu perfil y disponibilidad de horarios/zonas.\n'
        '• Toma oportunidades y citas con respaldo y reglas claras de custodia.\n'
        '• Destaca tu servicio para aparecer en los primeros resultados de tu zona.\n\n'
        'Ingresa a VitalMarket / Geriatría OS para activar tu presencia hoy mismo.'
    )
    return sub, cuerpo


def enviar_campana_vitalmarket(secretos, actor, rol='', ciudad='', zona='', asunto='', cuerpo_base='', _sender=None):
    import notificaciones as NT
    sub, cuerpo = construir_campana_vitalmarket(asunto, cuerpo_base)
    df = listar_optin_correos(rol=rol, ciudad=ciudad, zona=zona, estado='activo')
    if df is None or df.empty:
        return {'id_campana': '', 'total': 0, 'enviados': 0, 'fallidos': 0, 'errores': []}
    correos = []
    vistos = set()
    for r in df.to_dict('records'):
        c = str(r.get('Correo', '')).strip().lower()
        if _es_correo_valido(c) and c not in vistos:
            vistos.add(c)
            correos.append(c)
    sender_fn = _sender if callable(_sender) else (
        lambda dest, a, b: NT.enviar_correo(secretos, dest, a, b)
    )
    enviados = 0
    fallidos = 0
    errores = []
    for dest in correos:
        try:
            ok = bool(sender_fn(dest, sub, cuerpo))
        except Exception as exc:
            ok = False
            errores.append(f'{dest}: {type(exc).__name__}:{exc}')
        if ok:
            enviados += 1
        else:
            fallidos += 1
            if len(errores) < 25:
                err_smtp = ''
                try:
                    import streamlit as _st
                    err_smtp = str(_st.session_state.get('_smtp_err', '') or '')
                except Exception:
                    err_smtp = ''
                errores.append(f'{dest}: {err_smtp or "envio_no_confirmado"}')
    id_camp = N.nueva_id('CAMP_VM')
    log_fila = {
        'ID_Campana': id_camp,
        'Fecha_Hora': N.fmt_fh(),
        'Remitente_Marca': 'VitalMarket',
        'Asunto': sub,
        'Total_Candidatos': len(correos),
        'Enviados_OK': enviados,
        'Fallidos': fallidos,
        'Detalle': ' | '.join(errores[:10]) if errores else 'Lote completado',
        'Actor': str(actor or 'admin').strip(),
    }
    N.agregar('campanas_correo_log', log_fila, tid=N.CONTROL)
    try:
        N.log_control(log_fila['Actor'], 'CAMPANA_VITALMARKET', f"{id_camp} · ok={enviados}/{len(correos)} · fallidos={fallidos}")
    except Exception:
        pass
    return {
        'id_campana': id_camp,
        'total': len(correos),
        'enviados': enviados,
        'fallidos': fallidos,
        'errores': errores,
        'asunto': sub,
        'cuerpo': cuerpo,
    }


MEMBRESIA_DEFECTO_POR_ROL = {
    'auxiliar': {'membresia_ciclo': 30_000.0, 'cuota_cita': 15_000.0, 'dias_ciclo': 30, 'destaque_extra': 15_000.0},
    'cuidador': {'membresia_ciclo': 30_000.0, 'cuota_cita': 15_000.0, 'dias_ciclo': 30, 'destaque_extra': 15_000.0},
    'enfermeria': {'membresia_ciclo': 45_000.0, 'cuota_cita': 15_000.0, 'dias_ciclo': 30, 'destaque_extra': 20_000.0},
    'fisioterapia': {'membresia_ciclo': 45_000.0, 'cuota_cita': 22_500.0, 'dias_ciclo': 30, 'destaque_extra': 20_000.0},
    'medico': {'membresia_ciclo': 60_000.0, 'cuota_cita': 30_000.0, 'dias_ciclo': 30, 'destaque_extra': 25_000.0},
    'prestador': {'membresia_ciclo': 35_000.0, 'cuota_cita': 17_500.0, 'dias_ciclo': 30, 'destaque_extra': 15_000.0},
}

TOPE_COMISION_GERIATRICO_COP = 600_000.0
PORCENTAJE_COMISION_GERIATRICO = 0.25

CIUDADES_GRANDES_CO = {
    'bogota', 'bogotá', 'bogota d.c.', 'bogotá d.c.', 'medellin', 'medellín',
    'cali', 'barranquilla', 'cartagena', 'bucaramanga'
}

ZONAS_MERCADO_CO = {
    'usaquen': {'nivel': 'alto', 'factor_min': 1.20, 'factor_max': 1.35},
    'chapinero': {'nivel': 'alto', 'factor_min': 1.15, 'factor_max': 1.30},
    'suba': {'nivel': 'medio_alto', 'factor_min': 1.00, 'factor_max': 1.15},
    'puente aranda': {'nivel': 'medio', 'factor_min': 0.95, 'factor_max': 1.05},
    'ciudad bolivar': {'nivel': 'base', 'factor_min': 0.80, 'factor_max': 0.92},
    'ciudad bolívar': {'nivel': 'base', 'factor_min': 0.80, 'factor_max': 0.92},
}

TARIFA_BASE_ROL_COP = {
    'auxiliar': (45_000.0, 130_000.0),
    'cuidador': (45_000.0, 130_000.0),
    'enfermeria': (65_000.0, 180_000.0),
    'fisioterapia': (70_000.0, 200_000.0),
    'medico': (90_000.0, 320_000.0),
    'prestador': (50_000.0, 220_000.0),
}


def calcular_comision_geriatrico(monto_base):
    base = max(0.0, N._num(monto_base, 0.0))
    comision = base * PORCENTAJE_COMISION_GERIATRICO
    return round(min(comision, TOPE_COMISION_GERIATRICO_COP), 2)


def obtener_config_membresia_rol(rol):
    clave = str(rol or '').strip().lower()
    base = MEMBRESIA_DEFECTO_POR_ROL.get(
        clave,
        {'membresia_ciclo': 30_000.0, 'cuota_cita': 15_000.0, 'dias_ciclo': 30, 'destaque_extra': 15_000.0},
    ).copy()
    try:
        df = N.leer('config_membresias_roles', tid=N.CONTROL)
        if df is not None and not df.empty and 'Rol' in df.columns:
            m = df[df['Rol'].astype(str).str.strip().str.lower() == clave]
            if not m.empty:
                fila = m.iloc[-1].to_dict()
                base['membresia_ciclo'] = max(0.0, N._num(fila.get('Membresia_Ciclo_COP'), base['membresia_ciclo']))
                base['cuota_cita'] = max(0.0, N._num(fila.get('Cuota_Por_Cita_COP'), base['cuota_cita']))
                base['dias_ciclo'] = max(1, int(N._num(fila.get('Dias_Ciclo'), base['dias_ciclo'])))
                base['destaque_extra'] = max(0.0, N._num(fila.get('Destaque_Extra_COP'), base['destaque_extra']))
    except Exception:
        pass
    return base


def guardar_config_membresia_rol(rol, membresia_ciclo, cuota_cita, dias_ciclo=30, destaque_extra=0.0):
    clave = str(rol or '').strip().lower()
    if not clave:
        raise ValueError('Debe indicar el rol o especialidad.')
    ciclo_v = max(0.0, N._num(membresia_ciclo, 0.0))
    cuota_v = max(0.0, N._num(cuota_cita, 0.0))
    dias_v = max(1, int(N._num(dias_ciclo, 30)))
    dest_v = max(0.0, N._num(destaque_extra, 0.0))
    fila = {
        'Rol': clave,
        'Membresia_Ciclo_COP': ciclo_v,
        'Cuota_Por_Cita_COP': cuota_v,
        'Dias_Ciclo': dias_v,
        'Destaque_Extra_COP': dest_v,
        'Actualizado_En': N.fmt_fh(),
    }
    df = N.leer('config_membresias_roles', tid=N.CONTROL)
    if df is not None and not df.empty and 'Rol' in df.columns:
        mask = df['Rol'].astype(str).str.strip().str.lower() == clave
        if mask.any():
            idx = df.index[mask][-1]
            for k, val in fila.items():
                df.loc[idx, k] = val
            _reescribir_tabla('config_membresias_roles', df, tid=N.CONTROL)
            return fila
    N.agregar('config_membresias_roles', fila, tid=N.CONTROL)
    return fila


def calcular_cobro_diferido_cita(monto_bruto, acumulado_previo=0.0, membresia_total=30_000.0, cuota_sugerida=15_000.0, comision_adicional=0.0):
    bruto = max(0.0, N._num(monto_bruto, 0.0))
    total_m = max(0.0, N._num(membresia_total, 0.0))
    acum_prev = max(0.0, min(total_m, N._num(acumulado_previo, 0.0)))
    pendiente_antes = max(0.0, total_m - acum_prev)
    cuota_tope = max(0.0, N._num(cuota_sugerida, 0.0))
    com_extra = max(0.0, N._num(comision_adicional, 0.0))
    if pendiente_antes <= 0.0 or cuota_tope <= 0.0:
        descuento_m = 0.0
    else:
        descuento_m = min(pendiente_antes, cuota_tope)
    max_descontable = max(0.0, bruto - com_extra)
    descuento_m = min(descuento_m, max_descontable)
    acumulado_nuevo = round(acum_prev + descuento_m, 2)
    saldo_pendiente = round(max(0.0, total_m - acumulado_nuevo), 2)
    neto = round(max(0.0, bruto - com_extra - descuento_m), 2)
    return {
        'monto_bruto': round(bruto, 2),
        'descuento_membresia': round(descuento_m, 2),
        'comision_adicional': round(com_extra, 2),
        'neto': neto,
        'acumulado_membresia': acumulado_nuevo,
        'saldo_pendiente': saldo_pendiente,
        'membresia_completada': saldo_pendiente <= 0.0,
    }


def registrar_cobro_diferido_cita(id_cita, usuario_o_pro, rol, monto_bruto, comision_adicional=0.0):
    cfg_m = obtener_config_membresia_rol(rol)
    clave_u = str(usuario_o_pro or '').strip().lower()
    acum_prev = 0.0
    df_h = N.leer('cobros_membresia_citas', tid=N.CONTROL)
    if df_h is not None and not df_h.empty and 'Usuario_O_Pro' in df_h.columns:
        sub = df_h[df_h['Usuario_O_Pro'].astype(str).str.strip().str.lower() == clave_u]
        if not sub.empty and 'Acumulado_Membresia_COP' in sub.columns:
            acum_prev = max((N._num(x, 0.0) for x in sub['Acumulado_Membresia_COP'].tolist()), default=0.0)
    calc = calcular_cobro_diferido_cita(
        monto_bruto=monto_bruto,
        acumulado_previo=acum_prev,
        membresia_total=cfg_m['membresia_ciclo'],
        cuota_sugerida=cfg_m['cuota_cita'],
        comision_adicional=comision_adicional,
    )
    fila = {
        'ID_Cobro': N.nueva_id('COBRO_M'),
        'ID_Reserva_O_Cita': str(id_cita or '').strip(),
        'Usuario_O_Pro': str(usuario_o_pro or '').strip(),
        'Rol': str(rol or '').strip(),
        'Monto_Bruto_COP': calc['monto_bruto'],
        'Descuento_Membresia_COP': calc['descuento_membresia'],
        'Neto_COP': calc['neto'],
        'Acumulado_Membresia_COP': calc['acumulado_membresia'],
        'Saldo_Pendiente_COP': calc['saldo_pendiente'],
        'Fecha_Hora': N.fmt_fh(),
    }
    N.agregar('cobros_membresia_citas', fila, tid=N.CONTROL)
    return fila


def resolver_geolocalizacion_servicio(ciudad, localidad_o_zona='', referencia=''):
    ciu_clean = str(ciudad or '').strip()
    ciu_low = ciu_clean.lower()
    es_grande = any(x in ciu_low for x in CIUDADES_GRANDES_CO)
    zona_clean = str(localidad_o_zona or '').strip()
    ref_clean = str(referencia or '').strip()
    if es_grande:
        modo = 'ciudad_grande'
        zona_efectiva = zona_clean or 'Zona general'
        requiere_localidad = True
    else:
        modo = 'municipio_o_pueblo'
        zona_efectiva = ciu_clean or 'Municipio'
        requiere_localidad = False
    return {
        'ciudad': ciu_clean,
        'modo': modo,
        'es_ciudad_grande': es_grande,
        'requiere_localidad': requiere_localidad,
        'zona_objetivo': zona_efectiva,
        'referencia': ref_clean,
    }


def evaluar_tope_tarifa_oculto(rol, zona, tarifa_propuesta):
    r_low = str(rol or '').strip().lower()
    z_low = str(zona or '').strip().lower()
    p_min, p_max = TARIFA_BASE_ROL_COP.get(r_low, (50_000.0, 220_000.0))
    fac = {'factor_min': 1.0, 'factor_max': 1.0}
    for clave_z, cfg_z in ZONAS_MERCADO_CO.items():
        if clave_z in z_low:
            fac = cfg_z
            break
    min_oc = round(p_min * fac['factor_min'], 2)
    max_oc = round(p_max * fac['factor_max'], 2)
    tar = max(0.0, N._num(tarifa_propuesta, 0.0))
    dentro_rango = (min_oc <= tar <= max_oc)
    sugerida = min(max(tar, min_oc), max_oc)
    return {
        'min_oculto_cop': min_oc,
        'max_oculto_cop': max_oc,
        'tarifa_evaluada_cop': round(tar, 2),
        'dentro_rango': dentro_rango,
        'tarifa_ajustada_cop': round(sugerida, 2),
    }


def calcular_ranking_estrellas(calificacion_prom=4.5, resenas_count=0, verificacion_estado='Pendiente', tasa_cumplimiento=0.8, destacado_activo=False):
    cal = max(1.0, min(5.0, N._num(calificacion_prom, 4.5)))
    res_n = max(0, int(N._num(resenas_count, 0)))
    cumpl = max(0.0, min(1.0, N._num(tasa_cumplimiento, 0.8)))
    verif_map = {'verificado': 1.0, 'en revision': 0.5, 'en revisión': 0.5, 'pendiente': 0.2, 'observado': 0.0}
    verif_score = verif_map.get(str(verificacion_estado or '').strip().lower(), 0.2)
    dest_score = 1.0 if bool(destacado_activo) else 0.0
    confianza_res = min(1.0, res_n / 10.0)
    cal_efectiva = (cal * confianza_res) + (4.2 * (1.0 - confianza_res))
    puntaje_5 = (0.45 * cal_efectiva) + (0.25 * (verif_score * 5.0)) + (0.20 * (cumpl * 5.0)) + (0.10 * (dest_score * 5.0))
    return round(max(1.0, min(5.0, puntaje_5)), 2)


def _firmar_token_qr(ticket_id, tramo):
    import hashlib, hmac
    base = f'{ticket_id}|{tramo}'.encode('utf-8')
    clave = N._clave_sello() if hasattr(N, '_clave_sello') else b''
    if clave:
        dig = hmac.new(clave, base, hashlib.sha256).hexdigest()[:12].upper()
    else:
        dig = hashlib.sha256(base).hexdigest()[:12].upper()
    return f'QR-{tramo.upper()}-{ticket_id}-{dig}'


def activar_destaque_membresia(entidad_tipo, entidad_id, titulo, categoria='', ciudad='', zona='', plan_nombre='Destacado Plus', monto_cop=20_000.0, dias_vigencia=30):
    from datetime import timedelta
    ini_dt = N.ahora()
    fin_dt = ini_dt + timedelta(days=max(1, int(N._num(dias_vigencia, 30))))
    fila = {
        'ID_Destaque': N.nueva_id('DEST'),
        'Entidad_Tipo': str(entidad_tipo or 'servicio').strip(),
        'Entidad_ID': str(entidad_id or '').strip(),
        'Titulo': str(titulo or '').strip(),
        'Categoria': str(categoria or '').strip(),
        'Ciudad': str(ciudad or '').strip(),
        'Zona': str(zona or '').strip(),
        'Plan_Nombre': str(plan_nombre or 'Destacado').strip(),
        'Monto_COP': max(0.0, N._num(monto_cop, 0.0)),
        'Inicio_En': N.fmt_fh(ini_dt),
        'Vence_En': N.fmt_fh(fin_dt),
        'Estado': 'Activo',
        'Creado_En': N.fmt_fh(ini_dt),
    }
    N.agregar('destaques_membresias', fila, tid=N.CONTROL)
    return fila


def ordenar_con_destaque_vigente(items, clave_id='ID', clave_ranking='ranking', ahora_str=''):
    ref_fh = str(ahora_str or N.fmt_fh()).strip()
    activos = set()
    try:
        df_d = N.leer('destaques_membresias', tid=N.CONTROL)
        if df_d is not None and not df_d.empty:
            for r in df_d.to_dict('records'):
                if str(r.get('Estado', '')).strip().lower() == 'activo':
                    vence = str(r.get('Vence_En', '')).strip()
                    if not vence or vence >= ref_fh:
                        activos.add(str(r.get('Entidad_ID', '')).strip())
    except Exception:
        pass
    enriquecidos = []
    for it in list(items or []):
        d_it = dict(it)
        eid = str(d_it.get(clave_id, '')).strip()
        es_dest = bool(d_it.get('destacado_vigente')) or (eid in activos)
        d_it['destacado_vigente'] = es_dest
        d_it['etiqueta_destaque'] = 'Destacado' if es_dest else ''
        enriquecidos.append(d_it)
    enriquecidos.sort(key=lambda x: (1 if x.get('destacado_vigente') else 0, N._num(x.get(clave_ranking), 0.0)), reverse=True)
    return enriquecidos


def crear_ticket_custodia_doble_qr(id_servicio_o_cita, prestador, cliente, fecha_servicio, franja_horaria, modalidad='Presencial', minutos_pactados=60, monto_custodia_cop=80_000.0, referencia_pago=''):
    pres_s = str(prestador or '').strip()
    cli_s = str(cliente or '').strip()
    fec_s = str(fecha_servicio or '').strip()
    fra_s = str(franja_horaria or '').strip()
    monto_v = N._num(monto_custodia_cop, 0.0)
    min_p = max(15, int(N._num(minutos_pactados, 60)))
    if not pres_s or not cli_s or not fec_s or not fra_s:
        raise ValueError('Complete prestador, cliente, fecha de servicio y franja horaria.')
    if monto_v <= 0:
        raise ValueError('El monto en custodia debe ser mayor a cero.')
    df_t = N.leer('tickets_custodia_qr', tid=N.CONTROL)
    if df_t is not None and not df_t.empty:
        choque = df_t[
            (df_t['Prestador'].astype(str).str.strip().str.lower() == pres_s.lower()) &
            (df_t['Fecha_Servicio'].astype(str).str.strip() == fec_s) &
            (df_t['Franja_Horaria'].astype(str).str.strip().str.lower() == fra_s.lower()) &
            (~df_t['Estado_Custodia'].astype(str).str.lower().isin(['cancelado', 'rechazado']))
        ]
        if not choque.empty:
            raise ValueError('El prestador ya tiene una reserva activa en esa fecha y franja horaria.')
    tid_qr = N.nueva_id('TCKQ')
    fila = {
        'ID_Ticket': tid_qr,
        'ID_Servicio_O_Cita': str(id_servicio_o_cita or '').strip(),
        'Prestador': pres_s,
        'Cliente': cli_s,
        'Fecha_Servicio': fec_s,
        'Franja_Horaria': fra_s,
        'Modalidad': str(modalidad or 'Presencial').strip(),
        'Minutos_Pactados': min_p,
        'Monto_Custodia_COP': round(monto_v, 2),
        'Estado_Custodia': 'En custodia',
        'QR_Apertura': _firmar_token_qr(tid_qr, 'APERTURA'),
        'QR_Cierre': _firmar_token_qr(tid_qr, 'CIERRE'),
        'Escaneado_Apertura_En': '',
        'Escaneado_Cierre_En': '',
        'Minutos_Reales': 0,
        'Condiciones_OK': 'NO',
        'Motivo_Retencion': str(referencia_pago or '').strip(),
        'Creado_En': N.fmt_fh(),
    }
    assert fila['QR_Apertura'] != fila['QR_Cierre'], 'Los códigos QR de apertura y cierre deben ser distintos'
    N.agregar('tickets_custodia_qr', fila, tid=N.CONTROL)
    return fila


def escanear_qr_ticket(id_ticket, codigo_qr, actor='', minutos_reales=None, condiciones_cumplidas=True):
    tid_s = str(id_ticket or '').strip()
    qr_s = str(codigo_qr or '').strip()
    df = N.leer('tickets_custodia_qr', tid=N.CONTROL)
    if df is None or df.empty or 'ID_Ticket' not in df.columns:
        raise ValueError('No se encontraron tickets de custodia.')
    mask = df['ID_Ticket'].astype(str).str.strip() == tid_s
    if not mask.any():
        raise ValueError('Ticket de custodia no encontrado.')
    idx = df.index[mask][-1]
    row = df.loc[idx].to_dict()
    qr_ap = str(row.get('QR_Apertura', '')).strip()
    qr_ci = str(row.get('QR_Cierre', '')).strip()
    esc_ap = str(row.get('Escaneado_Apertura_En', '')).strip()
    esc_ci = str(row.get('Escaneado_Cierre_En', '')).strip()
    min_pact = max(1, int(N._num(row.get('Minutos_Pactados'), 60)))
    ahora_s = N.fmt_fh()
    if qr_s == qr_ap:
        if esc_ap:
            raise ValueError('El QR de Apertura / Inicio ya fue escaneado anteriormente (doble escaneo bloqueado).')
        df.loc[idx, 'Escaneado_Apertura_En'] = ahora_s
        df.loc[idx, 'Estado_Custodia'] = 'En curso / Iniciado'
        _reescribir_tabla('tickets_custodia_qr', df, tid=N.CONTROL)
        return df.loc[idx].to_dict()
    if qr_s == qr_ci:
        if esc_ci:
            raise ValueError('El QR de Cierre / Salida ya fue escaneado anteriormente (doble escaneo bloqueado).')
        if not esc_ap:
            df.loc[idx, 'Escaneado_Cierre_En'] = ahora_s
            df.loc[idx, 'Estado_Custodia'] = 'Retenido / Revisión'
            df.loc[idx, 'Motivo_Retencion'] = 'Intento de cierre sin QR de apertura previo.'
            _reescribir_tabla('tickets_custodia_qr', df, tid=N.CONTROL)
            return df.loc[idx].to_dict()
        m_real = min_pact if minutos_reales is None else max(0, int(N._num(minutos_reales, 0)))
        cumple_tiempo = m_real >= int(round(min_pact * 0.85))
        ok_cond = bool(condiciones_cumplidas) and cumple_tiempo
        df.loc[idx, 'Escaneado_Cierre_En'] = ahora_s
        df.loc[idx, 'Minutos_Reales'] = str(m_real)
        df.loc[idx, 'Condiciones_OK'] = 'SI' if ok_cond else 'NO'
        if ok_cond:
            df.loc[idx, 'Estado_Custodia'] = 'Listo para liberar / Liquidable'
            df.loc[idx, 'Motivo_Retencion'] = ''
        else:
            df.loc[idx, 'Estado_Custodia'] = 'Retenido / Revisión'
            df.loc[idx, 'Motivo_Retencion'] = f'Tiempo o condiciones incompletas ({m_real}/{min_pact} min).'
        _reescribir_tabla('tickets_custodia_qr', df, tid=N.CONTROL)
        return df.loc[idx].to_dict()
    raise ValueError('Código QR no válido para este ticket.')


def simular_liquidacion_neta(monto_servicio, rol='auxiliar', acumulado_membresia_previo=0.0, comision_pct=0.0, qr_salida_validado=False, condiciones_ok=False):
    bruto = max(0.0, N._num(monto_servicio, 0.0))
    cfg_m = obtener_config_membresia_rol(rol)
    comision = round(bruto * max(0.0, N._num(comision_pct, 0.0)), 2)
    calc = calcular_cobro_diferido_cita(
        monto_bruto=bruto,
        acumulado_previo=acumulado_membresia_previo,
        membresia_total=cfg_m['membresia_ciclo'],
        cuota_sugerida=cfg_m['cuota_cita'],
        comision_adicional=comision,
    )
    puede_liberar = bool(qr_salida_validado) and bool(condiciones_ok)
    return {
        'monto_bruto': calc['monto_bruto'],
        'comision': calc['comision_adicional'],
        'descuento_membresia': calc['descuento_membresia'],
        'neto_a_recibir': calc['neto'],
        'saldo_membresia_pendiente': calc['saldo_pendiente'],
        'estado_liberacion': 'Listo para liberar / Liquidable' if puede_liberar else 'Retenido / En espera de cierre válido',
    }


def obtener_banners_ads_internos(contexto='vitalmarket'):
    return [
        {
            'id': 'ad_mejores_hogares',
            'etiqueta': 'Patrocinado · Hogares Destacados',
            'titulo': 'Los mejores hogares geriátricos verificados cerca de tu familia',
            'descripcion': 'Compara cupos, modalidades y cuidados con acompañamiento intermediado y seguro.',
            'cta': 'Explorar hogares geriátricos',
            'destino': 'directorio',
        },
        {
            'id': 'ad_asesoria_hogar',
            'etiqueta': 'Acompañamiento · Asesoría Familiar',
            'titulo': '¿Buscas el hogar ideal para tu adulto mayor sin perder tiempo ni riesgos?',
            'descripcion': 'Te guiamos paso a paso según necesidades médicas, ubicación, presupuesto y visita previa.',
            'cta': 'Solicitar asesoría guiada',
            'destino': 'asesoria_hogar',
        },
        {
            'id': 'ad_planes_geriatria_os',
            'etiqueta': 'Software · Geriatría OS',
            'titulo': 'Digitaliza tu hogar geriátrico con Geriatría OS',
            'descripcion': 'Historias clínicas selladas, medicación, portal familiar, directorio y control total.',
            'cta': 'Ver planes de Geriatría OS',
            'destino': 'planes_geriatria_os',
        },
    ]


def crear_solicitud_intermediada_hogar(codigo_hogar, nombre_hogar, solicitante, parentesco='', ciudad='', fecha_visita=''):
    if not str(codigo_hogar or '').strip() or not str(solicitante or '').strip():
        raise ValueError('Indique el hogar y el nombre del solicitante.')
    fila = {
        'ID_Caso': N.nueva_id('INT_HOG'),
        'Codigo_Hogar': str(codigo_hogar).strip(),
        'Nombre_Hogar': str(nombre_hogar or '').strip(),
        'Solicitante': str(solicitante).strip(),
        'Parentesco': str(parentesco or '').strip(),
        'Ciudad': str(ciudad or '').strip(),
        'Fecha_Visita': str(fecha_visita or '').strip(),
        'Estado_Proceso': 'Intermediado · Visita / Seguimiento',
        'Contacto_Directo_Habilitado': 'NO',
        'Ingreso_Confirmado': 'NO',
        'Fecha_Ingreso': '',
        'Base_Comision_COP': '0',
        'Comision_25_Topada_COP': '0',
        'Creado_En': N.fmt_fh(),
    }
    N.agregar('intermediacion_hogares', fila, tid=N.CONTROL)
    return fila


def registrar_ingreso_geriatrico_comision(id_caso, monto_base_cop, fecha_ingreso=''):
    cid = str(id_caso or '').strip()
    base_v = max(0.0, N._num(monto_base_cop, 0.0))
    if base_v <= 0:
        raise ValueError('El monto base para calcular la comisión debe ser mayor a cero.')
    df = N.leer('intermediacion_hogares', tid=N.CONTROL)
    if df is None or df.empty or 'ID_Caso' not in df.columns:
        raise ValueError('No existen registros de intermediación de hogares.')
    mask = df['ID_Caso'].astype(str).str.strip() == cid
    if not mask.any():
        raise ValueError('Caso de intermediación no encontrado.')
    idx = df.index[mask][-1]
    comision = calcular_comision_geriatrico(base_v)
    df.loc[idx, 'Ingreso_Confirmado'] = 'SI'
    df.loc[idx, 'Fecha_Ingreso'] = str(fecha_ingreso or N.hoy()).strip()
    df.loc[idx, 'Base_Comision_COP'] = str(round(base_v, 2))
    df.loc[idx, 'Comision_25_Topada_COP'] = str(comision)
    df.loc[idx, 'Estado_Proceso'] = 'Ingreso Confirmado · Comisión Liquidable'
    _reescribir_tabla('intermediacion_hogares', df, tid=N.CONTROL)
    return df.loc[idx].to_dict()
