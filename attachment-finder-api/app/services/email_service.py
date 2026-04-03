import os
import json
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

import aiosmtplib

from app.config import SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD

logger = logging.getLogger(__name__)

APPLICATION_EMAIL_TEMPLATE = """Dear Hiring Manager,

I am writing to apply for an industrial attachment position at {company_name}.

I am {student_name}, a student pursuing {course} at {institution}. I am seeking a practical attachment opportunity to apply my academic knowledge in a professional environment.

My key skills include: {skills}

{bio}

Please find attached my CV, academic transcripts, and relevant certificates for your consideration.

I look forward to hearing from you.

Best regards,
{student_name}
{phone}
{email}"""


async def send_application_email(
    student_profile: dict,
    student_email: str,
    company: dict,
    documents: list[dict],
):
    if not SMTP_USERNAME or not SMTP_PASSWORD:
        logger.warning("SMTP not configured, skipping email send")
        return

    skills_list = student_profile.get("skills", "[]")
    try:
        skills = ", ".join(json.loads(skills_list)) if skills_list else "N/A"
    except (json.JSONDecodeError, TypeError):
        skills = skills_list if skills_list else "N/A"

    body = APPLICATION_EMAIL_TEMPLATE.format(
        company_name=company["name"],
        student_name=student_profile["full_name"],
        course=student_profile["course"],
        institution=student_profile["institution"],
        skills=skills,
        bio=student_profile.get("bio", ""),
        phone=student_profile.get("phone", ""),
        email=student_email,
    )

    msg = MIMEMultipart()
    msg["From"] = student_email
    msg["To"] = company["email"]
    msg["Subject"] = f"Application for Industrial Attachment - {student_profile['full_name']} ({student_profile['course']})"
    msg["Reply-To"] = student_email

    msg.attach(MIMEText(body, "plain"))

    for doc in documents:
        filepath = doc.get("filepath", "")
        if filepath and os.path.exists(filepath):
            with open(filepath, "rb") as f:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(f.read())
                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f'attachment; filename="{doc["filename"]}"',
                )
                msg.attach(part)

    await aiosmtplib.send(
        msg,
        hostname=SMTP_HOST,
        port=SMTP_PORT,
        username=SMTP_USERNAME,
        password=SMTP_PASSWORD,
        start_tls=True,
    )
    logger.info(f"Application email sent to {company['email']} for student {student_profile['full_name']}")
