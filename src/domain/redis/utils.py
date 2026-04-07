

def user_key(user_id: str) -> str:
    return f"user:{user_id}"

def user_from_email_key(email):
    return f"user:email:{email}"

def inference_key(image_hash: str) -> str:
    return f"inference:{image_hash}"

def rate_limit_key(ip: str) -> str:
    return f"rate_limit:{ip}"

def password_otp_key(user_id):
    return f"password_reset:otp:{user_id}"

def password_reset_token(user_id):
   return f"password_reset:token:{user_id}"

def email_otp_key(user_id:str):
    return f"email_verify:otp:{user_id}"

def email_cooldown_key(user_id):
    return f"email_verify:cooldown:{user_id}"

def version_key(user_id: str) -> str:
    return f"user:token_version:{user_id}"