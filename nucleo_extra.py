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
}

N.ESQUEMA.update(ESQUEMA_EXTRA_TENANT)
N.ESQUEMA_CONTROL.update(ESQUEMA_EXTRA_CONTROL)
# Registros que no deben poder editarse una vez escritos
# ordenes y reservas_pro NO son protegidas: cambian de estado (pago, envío, guía)
N.PROTEGIDAS.update({"act_ejecucion", "rondas"})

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
    """Lo ÚNICO que ve la familia: evidencias del día del residente vinculado."""
    df = N.leer("evidencia_familia")
    return df[(df["Cedula"] == str(cedula)) & (df["Fecha"] == N.hoy().isoformat())].to_dict("records")


def purgar_evidencia_familia(borrar_archivo=None):
    """Llamar a las 00:00 (cron / GitHub Actions / Cloud Scheduler). Borra SOLO evidencia_familia
    de días anteriores. NO toca notas clínicas (la ley exige conservarlas).
    `borrar_archivo(archivo_id)` es un callback para borrar el archivo físico (Drive/local)."""
    df = N.leer("evidencia_familia", fresco=True)
    viejas = df[df["Fecha"] < N.hoy().isoformat()]
    if borrar_archivo:
        for aid in viejas["Archivo_ID"]:
            if aid:
                borrar_archivo(aid)
    else:
        borrar_fotos(viejas["Archivo_ID"].tolist())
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
