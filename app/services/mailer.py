

from __future__ import annotations

import io
import logging
import os
import smtplib
from datetime import datetime
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from jinja2 import Template
from pydantic.networks import EmailStr

from app.core.config import settings


def send_email(receivers: list[EmailStr], subject: str, body: str):
    with smtplib.SMTP(settings.MAIL_SERVER, settings.MAIL_PORT) as server:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.MAIL_SENDER
        msg["To"] = ", ".join(receivers)
        msg.attach(MIMEText(body, "html"))
        server.starttls()
        server.login(settings.MAIL_USER, settings.MAIL_PASSWORD)
        server.send_message(msg)


def send_email_with_file(
    receivers: list[EmailStr],
    subject: str,
    body: str,
    attachment: io.BytesIO,
    attachment_name: str,
):
    with smtplib.SMTP(settings.MAIL_SERVER, settings.MAIL_PORT) as server:
        msg = MIMEMultipart()
        msg["Subject"] = subject
        msg["From"] = settings.MAIL_SENDER
        msg["To"] = ", ".join(receivers)
        msg.attach(MIMEText(body, "html"))
        part = MIMEBase("application", "octet-stream")
        part.set_payload(attachment.read())
        encoders.encode_base64(part)
        part.add_header(
            "Content-Disposition",
            f"attachment; filename={attachment_name}",
        )
        msg.attach(part)
        server.starttls()
        server.login(settings.MAIL_USER, settings.MAIL_PASSWORD)
        server.send_message(msg)


def send_register_email(receiver: EmailStr, firstname: str, code: str):
    try:
        with open(os.path.join(settings.EMAIL_TEMPLATES_DIR, "register.html")) as f:
            template = Template(f.read())
            body = template.render(
                project_name=settings.APP_NAME,
                firstname=firstname,
                code=code,
            )
            send_email([receiver], "Verify your email", body)
    except IOError as e:
        logging.critical("Could not find register.html in email-templates %s", e)


def send_recover_account_email(receiver: EmailStr, firstname: str, code: str):
    try:
        with open(os.path.join(settings.EMAIL_TEMPLATES_DIR, "recover.html")) as f:
            template = Template(f.read())
            body = template.render(
                project_name=settings.APP_NAME,
                firstname=firstname,
                code=code,
            )
            send_email([receiver], "Recover your account", body)
    except IOError:
        logging.critical("Could not find recover.html in email-templates")
