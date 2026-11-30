# -*- coding: utf-8 -*-
import nucleo as N
import nucleo_extra as X

PROTOCOLOS_BASE = [
    {"Titulo": "Prevención y Atención de Caídas", "Categoria": "Caídas", "Ciudad": "", "Entidad": "Secretaría de Salud",
     "Contenido": "1. Pisos secos, iluminación adecuada y calzado antideslizante.\n2. Evaluar riesgo con **Escala Downton**.\n3. Ante caída: no levantar de golpe; si hay golpe en cabeza o sangrado llamar **YA al 123**.\n4. Registrar vitales en **Vitales** y nota en **SOAPIE**."},
    {"Titulo": "Emergencia Médica y Línea 123", "Categoria": "Emergencia médica", "Ciudad": "", "Entidad": "Red de Urgencias",
     "Contenido": "1. Dolor de pecho, ahogo (SatO2 < 90%), pérdida de conciencia o signos de ACV: llamar **YA al 123**.\n2. Tomar signos vitales mientras llega ambulancia.\n3. Preparar cédula, carné EPS, **Kardex** y última nota **SOAPIE**."},
    {"Titulo": "Prevención de Úlceras por Presión", "Categoria": "Úlceras por presión", "Ciudad": "", "Entidad": "Secretaría de Salud",
     "Contenido": "1. Aplicar **Escala Braden** semanal.\n2. **Cambios de posición cada 2 horas**.\n3. Revisar sacro, talones y caderas; mantener piel limpia, seca e hidratada."},
    {"Titulo": "Administración Segura de Medicamentos", "Categoria": "Medicamentos", "Ciudad": "", "Entidad": "INVIMA",
     "Contenido": "1. Verificar los **10 correctos** (residente, medicamento, dosis, vía, hora, vencimiento).\n2. Confirmar deglución completa y registrar en **Kardex / Medicamentos**."},
    {"Titulo": "Plan de Evacuación y Emergencias", "Categoria": "Evacuación", "Ciudad": "", "Entidad": "Bomberos",
     "Contenido": "1. Mantener salidas despejadas.\n2. Evacuar primero autónomos, luego apoyo parcial y residentes en silla/cama.\n3. Hacer conteo nominal y llamar a **Bomberos (119)** o **123**."},
    {"Titulo": "Bioseguridad y Control de Infecciones", "Categoria": "Infecciones", "Ciudad": "", "Entidad": "Secretaría de Salud",
     "Contenido": "1. Lavado de manos clínico antes y después de cada atención.\n2. Aislar casos respiratorios o digestivos sospechosos y usar EPP."},
]

EMERGENCIAS_BASE = [
    {"Ciudad": "Nacional", "Servicio": "Línea Única de Emergencias (Policía, Ambulancia, Bomberos)", "Telefono": "123", "Notas": "24/7 en toda Colombia"},
    {"Ciudad": "Nacional", "Servicio": "Bomberos", "Telefono": "119", "Notas": "Incendios y rescates"},
    {"Ciudad": "Nacional", "Servicio": "Cruz Roja Colombiana", "Telefono": "132", "Notas": "Urgencias y ambulancias"},
    {"Ciudad": "Nacional", "Servicio": "Defensa Civil", "Telefono": "144", "Notas": "Evacuación y riesgo"},
    {"Ciudad": "Nacional", "Servicio": "Toxicología MinSalud", "Telefono": "018000 916012", "Notas": "Intoxicaciones 24/7"},
    {"Ciudad": "Bogotá", "Servicio": "CRUE Bogotá (Ambulancias)", "Telefono": "123", "Notas": "Secretaría Distrital de Salud"},
    {"Ciudad": "Bogotá", "Servicio": "Línea Púrpura Distrital", "Telefono": "018000 112137", "Notas": "Atención 24 horas"},
]

def protocolos_con_base(ciudad="", entidad="", categoria=""):
    guardados = X.protocolos_para(ciudad, entidad, categoria)
    if guardados:
        return guardados
    res = []
    for i, p in enumerate(PROTOCOLOS_BASE, 1):
        if categoria and p["Categoria"] != categoria:
            continue
        res.append({"ID": f"BASE-{i}", "Titulo": p["Titulo"], "Categoria": p["Categoria"],
                    "Ciudad": ciudad or "Todas", "Entidad": p["Entidad"], "Contenido": p["Contenido"],
                    "Version": "Base 1.0", "Activo": "SI", "Autor": "Geriatría OS", "Fecha_Hora": "Estándar", "_es_plantilla": True})
    return res

def emergencias_con_base(ciudad=""):
    guardadas = X.emergencias_de(ciudad)
    if guardadas:
        return guardadas
    c = (ciudad or "").strip().lower()
    return [e for e in EMERGENCIAS_BASE if e["Ciudad"].lower() in ("nacional", c) or not c]

def sembrar_protocolos_base(autor="Sistema", ciudad=""):
    df = N.leer("protocolos")
    exist = set(df["Titulo"].str.strip().str.lower()) if not df.empty else set()
    n = 0
    for p in PROTOCOLOS_BASE:
        if p["Titulo"].strip().lower() not in exist:
            X.guardar_protocolo(p["Titulo"], p["Contenido"], autor, p["Categoria"], ciudad, p["Entidad"])
            n += 1
    return n
