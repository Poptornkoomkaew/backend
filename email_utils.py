from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
import os

conf = ConnectionConfig(
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_FROM=os.getenv("MAIL_FROM"),
    MAIL_PORT=int(os.getenv("MAIL_PORT")),
    MAIL_SERVER=os.getenv("MAIL_SERVER"),
    MAIL_STARTTLS=True,
    MAIL_SSL_TLS=False,
    USE_CREDENTIALS=True,
)

async def send_verification_email(email: str, token: str):
    link = f"http://localhost:8000/verify-email?token={token}"
    message = MessageSchema(
        subject="Authorize email",
        recipients=[email],
        body=f"Press to authorize: {link}",
        subtype=MessageType.plain,
    )
    fm = FastMail(conf)
    await fm.send_message(message)