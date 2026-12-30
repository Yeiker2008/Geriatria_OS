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


def enviar_correo(secretos, destino, asunto, cuerpo, html=None):
    """Envía correo via STARTTLS (587), SSL (465) o Gmail API HTTPS (443)."""
    import streamlit as _st
    sec = secretos or {}
    sub = sec.get("smtp")
    if sub is None:
        try:
            sub = _st.secrets.get("smtp")
        except Exception:
            sub = None
    usr = _st.session_state.get("hg_smtp_user") or sec.get("smtp_usuario") or (sub.get("user") if hasattr(sub, "get") else "")
    clave = _st.session_state.get("hg_smtp_pass") or sec.get("smtp_clave") or (sub.get("password") if hasattr(sub, "get") else "")
    if not (usr and destino):
        _st.session_state["_smtp_err"] = "Falta correo remitente o destino."
        return False

    m = EmailMessage()
    _nom_h = str(_st.session_state.get("hg_correo_nombre") or "").strip()
    _rep_h = str(_st.session_state.get("hg_correo_reply") or "").strip()
    m["From"] = f"{_nom_h} <{str(usr).strip()}>" if _nom_h else str(usr).strip()
    m["To"], m["Subject"] = str(destino).strip(), asunto
    if _rep_h:
        m["Reply-To"] = _rep_h
    m.set_content(cuerpo)
    if html:
        m.add_alternative(html, subtype='html')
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

def html_codigo_otp(nombre, codigo, accion="verificar tu correo"):
    cajas = "".join(f"<span style='display:inline-block;width:38px;height:46px;line-height:46px;margin:0 4px;background:#F0FDF4;border:2px solid #10B981;border-radius:10px;font-size:22px;font-weight:800;color:#065F46;font-family:monospace'>{d}</span>" for d in str(codigo))
    return f"""<div style='max-width:520px;margin:auto;font-family:Arial,sans-serif;border:1px solid #E2E8F0;border-radius:16px;overflow:hidden;background:#FFFFFF'>
    <div style='background:linear-gradient(135deg,#0F172A,#0D9488);padding:22px;text-align:center;color:#FFFFFF'>
      <div style='font-size:20px;font-weight:800;letter-spacing:.5px'>🛡️ VitalMarket · Geriatría OS</div>
      <div style='font-size:12px;opacity:.85;margin-top:4px'>Protección de Cuenta y Compra Segura</div></div>
    <div style='padding:24px;color:#1E293B;line-height:1.6'>
      <p style='margin-top:0'>Hola <b>{nombre or 'Usuario'}</b>,</p>
      <p>Gracias por confiar en <b>VitalMarket by Geriatría OS</b>. Usa el siguiente código de seguridad para <b>{accion}</b>:</p>
      <div style='text-align:center;margin:22px 0'>{cajas}</div>
      <p style='font-size:13px;color:#475569;background:#F8FAFC;padding:12px;border-radius:10px;border-left:4px solid #0D9488'>
      🔒 <b>Aviso de seguridad:</b> Este código es personal y expira pronto. Nuestro equipo <b>nunca</b> te lo pedirá por WhatsApp ni llamada. Si no solicitaste este código, <b>haz caso omiso de este mensaje</b>; tu cuenta permanece protegida.</p>
      <hr style='border:none;border-top:1px solid #E2E8F0;margin:18px 0'>
      <p style='font-size:12px;color:#64748B;margin-bottom:0'>¿Necesitas ayuda? Escríbenos a <a href='mailto:geriatriaos0@gmail.com' style='color:#0D9488'>geriatriaos0@gmail.com</a> · Soporte Oficial VitalMarket.</p>
    </div></div>"""

def html_otp_vinculo_familiar(nombre_fam, hogar, codigo):
    cajas = "".join(f"<span style='display:inline-block;width:38px;height:46px;line-height:46px;margin:0 4px;background:#EFF6FF;border:2px solid #2563EB;border-radius:10px;font-size:22px;font-weight:800;color:#1E3A8A;font-family:monospace'>{d}</span>" for d in str(codigo))
    return f"""<div style='max-width:520px;margin:auto;font-family:Arial,sans-serif;border:1px solid #DBEAFE;border-radius:18px;overflow:hidden;background:#FFFFFF'>
    <div style='background:linear-gradient(135deg,#1E3A8A,#0D9488);padding:24px;text-align:center;color:#FFFFFF'>
      <div style='font-size:21px;font-weight:800'>🏡 Vínculo Familiar · Geriatría OS</div>
      <div style='font-size:12px;opacity:.9;margin-top:4px'>Conexión segura entre {hogar or 'tu hogar geriátrico'} y tu familia</div></div>
    <div style='padding:24px;color:#1E293B;line-height:1.6'>
      <p style='margin-top:0'>Hola <b>{nombre_fam or 'Familiar'}</b>,</p>
      <p>Usa este código de 6 dígitos para restablecer tu contraseña en <b>Vínculo Familiar</b> ({hogar or 'Geriatría OS'}):</p>
      <div style='text-align:center;margin:22px 0'>{cajas}</div>
      <p style='font-size:13px;color:#334155;background:#F0F9FF;padding:12px;border-radius:10px;border-left:4px solid #2563EB'>
      💙 Si no solicitaste este cambio, ignora este correo o contacta a <b>{hogar or 'tu hogar geriátrico'}</b>.</p>
    </div></div>"""
