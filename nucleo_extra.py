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
    "acceso_familia": ["Usuario", "Password", "Cedula", "Parentesco", "Consentimiento",
                       "Activo", "Creado"],
    # Evidencias que ve la familia hoy; se purgan a medianoche
    "evidencia_familia": ["ID", "Cedula", "Fecha", "Tipo", "Descripcion", "Archivo_ID",
                          "Autor", "Fecha_Hora"],
}

ESQUEMA_EXTRA_CONTROL = {
    "directorio_hogares": ["Codigo", "Nombre", "Ciudad", "Barrio", "Tarifa_Desde", "Servicios",
                           "Cupos", "Destacado", "Puntaje_Interno", "Telefono", "WhatsApp",
                           "Foto_URL", "Activo"],
    "productos": ["ID", "Vendedor", "Nombre", "Categoria", "Precio", "Stock", "Foto_URL",
                  "Cobra_Envio", "Costo_Envio", "Activo"],
    "ordenes": ["ID", "ID_Producto", "Vendedor", "Comprador", "Cantidad", "Total", "Comision",
                "Neto_Vendedor", "Envio", "Estado_Pago", "Estado_Envio", "Guia", "Transportadora",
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
    """Devuelve las horas de ronda de hoy que aún no tienen registro (para alertar al turno)."""
    ahora = N.ahora()
    df = N.leer("rondas")
    hechas = [N.parsear_fecha(f) and f for f in df["Fecha_Hora"]] if not df.empty else []
    horas = []
    h = int(desde[:2])
    for _ in range(24):
        horas.append(h % 24)
        h += intervalo_horas
        if h % 24 == int(hasta[:2]) or len(horas) * intervalo_horas >= 24:
            break
    pendientes = []
    for hh in horas:
        slot = ahora.replace(hour=hh, minute=0, second=0, microsecond=0)
        if slot > ahora:
            continue
        ini, fin = slot, slot + timedelta(hours=intervalo_horas)
        cumplida = any(ini.strftime("%Y-%m-%d %H") <= f[:13] < fin.strftime("%Y-%m-%d %H") for f in hechas if f)
        if not cumplida:
            pendientes.append(slot.strftime("%H:%M"))
    return pendientes


# ──────────────────────────────────────────────────────────────
# Portal de familias (solo lectura) + purga a medianoche
# ──────────────────────────────────────────────────────────────
def crear_acceso_familia(cedula, parentesco, consentimiento):
    """Crea usuario/clave temporal. Exige consentimiento informado (Ley 1581 de 2012)."""
    if not consentimiento:
        raise ValueError("Se requiere el consentimiento informado de tratamiento de datos.")
    usuario = "fam-" + _s.token_hex(3)
    clave = N.clave_temporal()
    N.agregar("acceso_familia", {"Usuario": usuario, "Password": N.hash_pw(clave), "Cedula": cedula,
                                 "Parentesco": parentesco, "Consentimiento": N.fmt_fh(),
                                 "Activo": "SI", "Creado": N.hoy().isoformat()})
    return usuario, clave          # la clave en claro se muestra UNA sola vez


def autenticar_familia(usuario, password):
    df = N.leer("acceso_familia")
    f = df[(df["Usuario"].str.lower() == usuario.strip().lower()) & (df["Activo"].str.upper() != "NO")]
    if f.empty:
        N.verificar_pw(password, N._DUMMY)
        return None
    reg = f.iloc[0]
    return reg.to_dict() if N.verificar_pw(password, reg["Password"]) else None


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
    if not hasattr(N, "reescribir_tabla"):
        raise RuntimeError("Falta añadir reescribir_tabla() a nucleo.py (ver GUIA.md, paso 3).")
    N.reescribir_tabla("evidencia_familia", df[df["Fecha"] >= N.hoy().isoformat()])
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
    if cant > int(N._num(p["Stock"])):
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
        ws.clear()
        ws.update(range_name="A1", values=[list(cols)] + df.values.tolist(), value_input_option="RAW")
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
# Evidencias (fotos). Se guardan en una carpeta del servidor y se indexan en `archivos`.
# OJO: en Streamlit Cloud el disco se borra al reiniciar; para producción sube a Drive.
# ──────────────────────────────────────────────────────────────
def guardar_evidencia(contenido, nombre, cedula="", categoria="Evidencia", autor=""):
    tid = N.tenant_actual() or "demo"
    carpeta = os.path.join(N.DATA_DIR, "".join(c if c.isalnum() or c in "-_" else "_" for c in tid), "evidencias")
    os.makedirs(carpeta, exist_ok=True)
    aid = N.nueva_id("EV")
    ruta = os.path.join(carpeta, f"{aid}_{os.path.basename(nombre)}")
    with open(ruta, "wb") as f:
        f.write(contenido)
    N.agregar("archivos", {"ID": aid, "Cedula": cedula, "Categoria": categoria, "Nombre": os.path.basename(nombre),
                           "Drive_ID": "", "Ruta_Local": ruta, "Fecha_Hora": N.fmt_fh(), "Autor": autor,
                           "Tamano": len(contenido)})
    return aid


def bytes_evidencia(aid):
    df = N.leer("archivos")
    f = df[df["ID"] == aid]
    if f.empty or not os.path.exists(f.iloc[0]["Ruta_Local"]):
        return None
    with open(f.iloc[0]["Ruta_Local"], "rb") as fh:
        return fh.read()


def borrar_archivo_local(aid):
    df = N.leer("archivos")
    f = df[df["ID"] == aid]
    if not f.empty:
        try:
            os.remove(f.iloc[0]["Ruta_Local"])
        except OSError:
            pass


def publicar_a_familia(cedula, tipo, descripcion, aid, autor):
    N.agregar("evidencia_familia", {"ID": N.nueva_id("EF"), "Cedula": cedula, "Fecha": N.hoy().isoformat(), "Tipo": tipo,
                                    "Descripcion": descripcion, "Archivo_ID": aid, "Autor": autor, "Fecha_Hora": N.fmt_fh()})
