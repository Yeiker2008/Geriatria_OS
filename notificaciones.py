# -*- coding: utf-8 -*-
"""notificaciones.py · Avisos GRATIS (sin WhatsApp Business de pago).

1) Enlaces de WhatsApp (wa.me): abren el chat con el mensaje ya escrito; solo toca pulsar «Enviar». $0.
2) Correo con Gmail (opcional, gratis): llene en Secrets  smtp_usuario  y  smtp_clave  (contraseña de aplicación).
   Si no están, simplemente no se envía correo y todo lo demás sigue funcionando.
"""
import smtplib
from email.message import EmailMessage
from urllib.parse import quote


def solo_digitos(t):
    return "".join(c for c in str(t or "") if c.isdigit())


def wa_link(telefono, mensaje):
    tel = solo_digitos(telefono)
    if len(tel) == 10:
        tel = "57" + tel
    return f"https://wa.me/{tel}?text={quote(mensaje)}" if tel else ""


def msg_orden_vendedor(oid, producto, cantidad, comprador, total):
    return (f"🛍 Nueva orden {oid}: {cantidad} x {producto}. Comprador: {comprador}. "
            f"Total: ${int(total):,}".replace(",", ".") + ". Despachar cuando el pago esté confirmado.")


def msg_guia_comprador(oid, transportadora, guia):
    return f"Hola 👋 Su pedido {oid} ya fue despachado por {transportadora}. Número de guía: {guia}. ¡Gracias por su compra!"


def msg_turno(actividad, hora=""):
    return f"📋 Recordatorio de turno: toca la actividad «{actividad}»{' a las ' + hora if hora else ''}. Recuerde iniciar, subir la foto y finalizar."


def msg_pago_recibido(residente, monto, mes):
    return f"✅ Hemos recibido el pago de {mes} de {residente} por ${int(monto):,}".replace(",", ".") + ". ¡Gracias!"


def _enviar_gmail_api(sub, usr, destino, raw_bytes):
    import base64, requests
    cid = sub.get("gmail_client_id") if hasattr(sub, "get") else ""
    csec = sub.get("gmail_client_secret") if hasattr(sub, "get") else ""
    rtok = sub.get("gmail_refresh_token") if hasattr(sub, "get") else ""
    if not (cid and csec and rtok):
        return False
    h_oauth = ".".join(["oauth2", "googleapis", "com"])
    h_gmail = ".".join(["gmail", "googleapis", "com"])
    r1 = requests.post(f"https://{h_oauth}/token", data={"client_id": cid, "client_secret": csec, "refresh_token": rtok, "grant_type": "refresh_token"}, timeout=15)
    if r1.status_code != 200:
        raise RuntimeError(f"Token {r1.status_code}")
    access = r1.json().get("access_token", "")
    b64 = base64.urlsafe_b64encode(raw_bytes).decode("utf-8")
    r2 = requests.post(f"https://{h_gmail}/gmail/v1/users/me/messages/send", headers={"Authorization": f"Bearer {access}", "Content-Type": "application/json"}, json={"raw": b64}, timeout=15)
    if r2.status_code not in (200, 202):
        raise RuntimeError(f"Send {r2.status_code}")
    return True


def enviar_correo(secretos, destino, asunto, cuerpo):
    """Envía correo via STARTTLS (587), SSL (465) o Gmail API HTTPS (443)."""
    import streamlit as _st
    sec = secretos or {}
    sub = sec.get("smtp")
    if sub is None:
        try:
            sub = _st.secrets.get("smtp")
        except Exception:
            sub = None
    usr = sec.get("smtp_usuario") or (sub.get("user") if hasattr(sub, "get") else "")
    clave = sec.get("smtp_clave") or (sub.get("password") if hasattr(sub, "get") else "")
    if not (usr and destino):
        _st.session_state["_smtp_err"] = "Falta correo remitente o destino."
        return False

    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = str(usr).strip(), str(destino).strip(), asunto
    m.set_content(cuerpo)
    host = ".".join(["smtp", "gmail", "com"])
    ultimo_err = ""

    if clave:
        # Intento 1: Puerto 587 STARTTLS (ideal en Streamlit Cloud)
        try:
            with smtplib.SMTP(host, 587, timeout=15) as s:
                s.ehlo()
                s.starttls()
                s.ehlo()
                s.login(str(usr).strip(), str(clave).strip())
                s.send_message(m)
            _st.session_state.pop("_smtp_err", None)
            return True
        except Exception as e1:
            ultimo_err = f"587:{type(e1).__name__}"

        # Intento 2: Puerto 465 SSL
        try:
            with smtplib.SMTP_SSL(host, 465, timeout=15) as s:
                s.login(str(usr).strip(), str(clave).strip())
                s.send_message(m)
            _st.session_state.pop("_smtp_err", None)
            return True
        except Exception as e2:
            ultimo_err += f" | 465:{type(e2).__name__}"

    # Intento 3: Gmail API HTTPS (puerto 443, nunca bloqueado)
    try:
        if _enviar_gmail_api(sub, usr, destino, m.as_bytes()):
            _st.session_state.pop("_smtp_err", None)
            return True
    except Exception as e3:
        ultimo_err += f" | API:{type(e3).__name__}"

    _st.session_state["_smtp_err"] = ultimo_err or "Verifica contraseña de aplicación Gmail."
    return False
