import os
import json
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime

import aiosmtplib

from app.config import SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD

logger = logging.getLogger(__name__)


# ─── HTML Layout ──────────────────────────────────────────────────────────────

def _base_layout(title: str, body_html: str) -> str:
    year = datetime.now().year
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
</head>
<body style="margin:0;padding:0;background:#f4f7f6;font-family:Arial,Helvetica,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f7f6;padding:30px 0;">
    <tr><td align="center">
      <table width="600" cellpadding="0" cellspacing="0"
        style="background:#ffffff;border-radius:8px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,0.08);max-width:600px;">
        <tr>
          <td style="background:#166534;padding:24px 32px;">
            <h1 style="margin:0;color:#ffffff;font-size:20px;font-weight:700;">
              &#127807; Attachment Finder Kenya
            </h1>
            <p style="margin:4px 0 0;color:#bbf7d0;font-size:13px;">
              Connecting Students with Opportunities
            </p>
          </td>
        </tr>
        <tr>
          <td style="padding:32px;">
            {body_html}
          </td>
        </tr>
        <tr>
          <td style="background:#f9fafb;border-top:1px solid #e5e7eb;padding:16px 32px;text-align:center;">
            <p style="margin:0;color:#9ca3af;font-size:12px;">
              &copy; {year} Attachment Finder Kenya &nbsp;|&nbsp;
              Nairobi, Kenya
            </p>
          </td>
        </tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""


# ─── Application Email Body ────────────────────────────────────────────────────

def _application_body(
    company_name: str,
    student_name: str,
    course: str,
    institution: str,
    skills: str,
    bio: str,
    phone: str,
    email: str,
) -> str:
    bio_section = (
        f'<p style="margin:0 0 16px;color:#374151;line-height:1.6;">{bio}</p>'
        if bio else ""
    )
    skills_html = "".join(
        f'<span style="display:inline-block;background:#dcfce7;color:#166534;border-radius:4px;'
        f'padding:2px 8px;font-size:12px;margin:2px 2px 2px 0;">{s.strip()}</span>'
        for s in skills.split(",") if s.strip()
    ) or '<span style="color:#9ca3af;font-size:13px;">Not specified</span>'

    return f"""
    <h2 style="margin:0 0 4px;color:#111827;font-size:18px;">
      Industrial Attachment Application
    </h2>
    <p style="margin:0 0 24px;color:#6b7280;font-size:13px;">
      Submitted via Attachment Finder Kenya
    </p>

    <p style="margin:0 0 16px;color:#374151;">Dear Hiring Manager,</p>
    <p style="margin:0 0 20px;color:#374151;line-height:1.6;">
      I am writing to express my interest in an <strong>Industrial Attachment</strong> position
      at <strong>{company_name}</strong>. I am eager to apply my academic knowledge in a
      professional, real-world environment.
    </p>

    <table width="100%" cellpadding="0" cellspacing="0"
      style="background:#f9fafb;border-radius:6px;padding:16px 20px;margin:0 0 20px;border:1px solid #e5e7eb;">
      <tr>
        <td style="padding:5px 0;color:#6b7280;font-size:13px;width:160px;vertical-align:top;">
          Full Name
        </td>
        <td style="padding:5px 0;color:#111827;font-weight:600;font-size:14px;">
          {student_name}
        </td>
      </tr>
      <tr>
        <td style="padding:5px 0;color:#6b7280;font-size:13px;vertical-align:top;">
          Course / Programme
        </td>
        <td style="padding:5px 0;color:#111827;font-size:14px;">{course}</td>
      </tr>
      <tr>
        <td style="padding:5px 0;color:#6b7280;font-size:13px;vertical-align:top;">
          Institution
        </td>
        <td style="padding:5px 0;color:#111827;font-size:14px;">{institution}</td>
      </tr>
      <tr>
        <td style="padding:5px 0;color:#6b7280;font-size:13px;vertical-align:top;">Phone</td>
        <td style="padding:5px 0;color:#111827;font-size:14px;">{phone}</td>
      </tr>
      <tr>
        <td style="padding:5px 0;color:#6b7280;font-size:13px;vertical-align:top;">Email</td>
        <td style="padding:5px 0;font-size:14px;">
          <a href="mailto:{email}" style="color:#166534;">{email}</a>
        </td>
      </tr>
    </table>

    <p style="margin:0 0 8px;color:#374151;font-weight:600;font-size:14px;">
      Skills &amp; Competencies
    </p>
    <div style="margin:0 0 20px;">{skills_html}</div>

    {bio_section}

    <p style="margin:0 0 16px;color:#374151;line-height:1.6;">
      Please find my <strong>CV, academic transcripts, and relevant certificates</strong>
      attached to this email. I look forward to a positive response and the opportunity
      to contribute to your organisation.
    </p>

    <p style="margin:0 0 4px;color:#374151;">Warm regards,</p>
    <p style="margin:0 0 24px;color:#111827;font-weight:600;">
      {student_name}<br/>
      <span style="font-weight:normal;color:#6b7280;font-size:13px;">
        <a href="mailto:{email}" style="color:#166534;">{email}</a>
        &nbsp;|&nbsp; {phone}
      </span>
    </p>

    <div style="background:#f0fdf4;border:1px solid #bbf7d0;border-radius:6px;
      padding:12px 16px;font-size:12px;color:#166534;">
      &#9889; Sent via <strong>Attachment Finder Kenya</strong> &mdash;
      Reply directly to <strong>{student_name}</strong> at
      <a href="mailto:{email}" style="color:#166534;">{email}</a>
    </div>"""


# ─── Notification Email Body ───────────────────────────────────────────────────

def _notification_body(
    greeting: str,
    headline: str,
    message: str,
    cta_text: str = "",
    cta_url: str = "",
    highlight_color: str = "#166534",
    highlight_bg: str = "#dcfce7",
) -> str:
    cta_html = (
        f'<div style="text-align:center;margin:24px 0;">'
        f'<a href="{cta_url}" style="display:inline-block;background:{highlight_color};'
        f'color:#ffffff;text-decoration:none;padding:12px 28px;border-radius:6px;'
        f'font-weight:600;font-size:14px;">{cta_text}</a></div>'
    ) if cta_text and cta_url else ""

    return f"""
    <p style="margin:0 0 16px;color:#374151;font-size:15px;">{greeting}</p>
    <div style="background:{highlight_bg};border-left:4px solid {highlight_color};
      border-radius:4px;padding:14px 16px;margin:0 0 20px;">
      <p style="margin:0;color:#111827;font-weight:700;font-size:16px;">{headline}</p>
    </div>
    <p style="margin:0 0 20px;color:#374151;line-height:1.7;">{message}</p>
    {cta_html}"""


# ─── SMTP Send Helper ─────────────────────────────────────────────────────────

async def _send_email(
    to: str,
    subject: str,
    html_body: str,
    reply_to: str = "",
    attachments: list[dict] | None = None,
):
    if not SMTP_USERNAME or not SMTP_PASSWORD:
        logger.warning("SMTP not configured — skipping email send")
        return

    msg = MIMEMultipart("mixed")
    msg["From"] = f"Attachment Finder Kenya <{SMTP_USERNAME}>"
    msg["To"] = to
    msg["Subject"] = subject
    if reply_to:
        msg["Reply-To"] = reply_to

    html_part = MIMEText(html_body, "html", "utf-8")
    msg.attach(html_part)

    if attachments:
        for doc in attachments:
            filepath = doc.get("filepath", "")
            if filepath and os.path.exists(filepath):
                try:
                    with open(filepath, "rb") as f:
                        part = MIMEBase("application", "octet-stream")
                        part.set_payload(f.read())
                        encoders.encode_base64(part)
                        part.add_header(
                            "Content-Disposition",
                            f'attachment; filename="{doc["filename"]}"',
                        )
                        msg.attach(part)
                except Exception as exc:
                    logger.warning(f"Failed to attach {doc.get('filename', '?')}: {exc}")

    await aiosmtplib.send(
        msg,
        hostname=SMTP_HOST,
        port=SMTP_PORT,
        username=SMTP_USERNAME,
        password=SMTP_PASSWORD,
        start_tls=True,
    )
    logger.info(f"Email sent to {to} — Subject: {subject}")


# ─── Public Functions ─────────────────────────────────────────────────────────

async def send_application_email(
    student_profile: dict,
    student_email: str,
    company: dict,
    documents: list[dict],
):
    skills_raw = student_profile.get("skills", "[]")
    try:
        skills = ", ".join(json.loads(skills_raw)) if skills_raw else ""
    except (json.JSONDecodeError, TypeError):
        skills = skills_raw or ""

    body_html = _application_body(
        company_name=company["name"],
        student_name=student_profile["full_name"],
        course=student_profile["course"],
        institution=student_profile["institution"],
        skills=skills,
        bio=student_profile.get("bio", ""),
        phone=student_profile.get("phone", ""),
        email=student_email,
    )
    html = _base_layout(f"Application – {student_profile['full_name']}", body_html)
    subject = (
        f"Industrial Attachment Application – "
        f"{student_profile['full_name']} ({student_profile['course']})"
    )
    await _send_email(
        to=company["email"],
        subject=subject,
        html_body=html,
        reply_to=student_email,
        attachments=documents,
    )


_STATUS_CONFIG: dict[str, dict] = {
    "viewed": {
        "subject_tmpl": "Your application to {company} was viewed",
        "headline": "Your application was viewed! &#128064;",
        "message_tmpl": (
            "Good news, <strong>{name}</strong>! <strong>{company}</strong> has viewed "
            "your application. Keep an eye out — a response may be on the way."
        ),
        "cta": "View My Applications",
        "color": "#b45309",
        "bg": "#fef3c7",
    },
    "responded": {
        "subject_tmpl": "{company} has responded to your application",
        "headline": "A company responded to you! &#128236;",
        "message_tmpl": (
            "<strong>{company}</strong> has responded to your application, "
            "<strong>{name}</strong>. Log in to your dashboard to check the update."
        ),
        "cta": "Check My Applications",
        "color": "#7c3aed",
        "bg": "#ede9fe",
    },
    "shortlisted": {
        "subject_tmpl": "Shortlisted by {company}!",
        "headline": "Congratulations — you've been shortlisted! &#127881;",
        "message_tmpl": (
            "Great news, <strong>{name}</strong>! <strong>{company}</strong> has shortlisted "
            "you for an industrial attachment. You are one step closer to securing your placement."
        ),
        "cta": "View Application",
        "color": "#166534",
        "bg": "#dcfce7",
    },
    "accepted": {
        "subject_tmpl": "Accepted by {company} — Action Required",
        "headline": "You've been accepted! Pay to unlock full details &#128274;",
        "message_tmpl": (
            "Wonderful news, <strong>{name}</strong>! <strong>{company}</strong> has formally "
            "accepted you for an industrial attachment.<br/><br/>"
            "To access the contact details, reporting location, and instructions, please "
            "complete your <strong>success fee payment via M-Pesa</strong> in your dashboard."
        ),
        "cta": "Pay &amp; Unlock Details",
        "color": "#166534",
        "bg": "#dcfce7",
    },
    "paid": {
        "subject_tmpl": "Payment Confirmed — Details Unlocked for {company}",
        "headline": "Payment received — full details are unlocked! &#9989;",
        "message_tmpl": (
            "Your M-Pesa payment has been confirmed, <strong>{name}</strong>. "
            "Full contact and reporting details for <strong>{company}</strong> are now "
            "available in your dashboard. Best of luck on your attachment!"
        ),
        "cta": "View Full Details",
        "color": "#166534",
        "bg": "#dcfce7",
    },
}


async def send_status_notification(
    student_email: str,
    student_name: str,
    company_name: str,
    new_status: str,
    app_url: str = "https://attachmentfinder.co.ke/applications",
):
    cfg = _STATUS_CONFIG.get(new_status)
    if not cfg:
        return

    subject = cfg["subject_tmpl"].format(company=company_name, name=student_name)
    message = cfg["message_tmpl"].format(company=company_name, name=student_name)

    body_html = _notification_body(
        greeting=f"Dear {student_name},",
        headline=cfg["headline"],
        message=message,
        cta_text=cfg["cta"],
        cta_url=app_url,
        highlight_color=cfg["color"],
        highlight_bg=cfg["bg"],
    )
    html = _base_layout(subject, body_html)
    await _send_email(to=student_email, subject=subject, html_body=html)


async def send_payment_confirmation(
    student_email: str,
    student_name: str,
    company_name: str,
    amount: float,
    receipt: str,
):
    subject = "M-Pesa Payment Confirmed — Attachment Finder Kenya"
    body_html = _notification_body(
        greeting=f"Dear {student_name},",
        headline="Your M-Pesa payment has been confirmed &#9989;",
        message=(
            f"Your success fee payment of <strong>KES {int(amount):,}</strong> for your "
            f"attachment at <strong>{company_name}</strong> has been received.<br/><br/>"
            f"<strong>M-Pesa Receipt:</strong> {receipt or 'N/A'}<br/><br/>"
            f"Full company contact details, reporting location, and instructions are now "
            f"available in your dashboard. We wish you the very best in your attachment!"
        ),
        cta_text="View My Dashboard",
        cta_url="https://attachmentfinder.co.ke/applications",
        highlight_color="#166534",
        highlight_bg="#dcfce7",
    )
    html = _base_layout(subject, body_html)
    await _send_email(to=student_email, subject=subject, html_body=html)
