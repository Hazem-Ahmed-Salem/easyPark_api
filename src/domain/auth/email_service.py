from fastapi_mail import FastMail, MessageSchema
from src.core.email import conf
import datetime
from src.core.config import settings

async def send_email(subject: str, email_to: str, body: str):

    message = MessageSchema(
        subject=subject,
        recipients=[email_to],
        body=body,
        subtype="html"
    )

    fm = FastMail(conf)
    print(f"Sending email to {email_to} with subject '{subject}'")  # For debugging, remove in production
    print(f"Email body: {body}")  # For debugging, remove in production
    print(f"Email configuration: {conf}")  # For debugging, remove in production
    await fm.send_message(message)


async def send_otp_email(email: str, otp: str):

    body = f"""
    <h2>Password Reset</h2>
    <p>Your OTP code is:</p>
    <h1>{otp}</h1>
    <p>This code will expire in 15 minutes.</p>
    """

    await send_email(
        subject="EasyPark Password Reset",
        email_to=email,
        body=body
    )    
     
async def send_password_reset_email(email: str, update_at: datetime.datetime):

    body = f"""
    <h2>Your Password has been Reset</h2>
    <p>The date and time of the reset is:</p>
    <h3>{update_at.strftime("%Y-%m-%d %H:%M:%S UTC")}</h3>
    <p>This is to notify you that your password has been reset.</p>
    <p>if you did not request this change,please contact support immediately.</p>
    """

    await send_email(
        subject="EasyPark Password Reset",
        email_to=email,
        body=body
    )
    
async def send_email_verification_email(email: str, otp: str):

    body = f"""
    <h2>Email Verification</h2>
    <p>Your OTP code is:</p>
    <h1>{otp}</h1>
    <p>This code will expire in {int(settings.EMAIL_OTP_EXPIRY_SECONDS/60)} minutes.</p>
    """

    await send_email(
        subject="EasyPark Email Verification",
        email_to=email,
        body=body
    )
    
async def send_email_verification_success_email(email: str):

    body = """
    <h2>Email Verified Successfully</h2>
    <p>Your email has been successfully verified.</p>
    <p>Thank you for verifying your email address.</p>
    """

    await send_email(
        subject="EasyPark Email Verified",
        email_to=email,
        body=body
    )
    
async def send_password_change_email(email: str, update_at: datetime.datetime):

    body = f"""
    <h2>Your Password has been Changed</h2>
    <p>The date and time of the change is:</p>
    <h3>{update_at.strftime("%Y-%m-%d %H:%M:%S UTC")}</h3>
    <p>This is to notify you that your password has been changed.</p>
    <p>if you did not request this change,please contact support immediately.</p>
    """

    await send_email(
        subject="EasyPark Password Change",
        email_to=email,
        body=body
    )