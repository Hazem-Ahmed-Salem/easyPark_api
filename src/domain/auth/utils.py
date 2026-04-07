import re
import hashlib



def _hash_token(raw_token: str) -> str:
    """SHA-256 hash of the raw refresh token for DB storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

def _is_phone_number(phone_number: str) -> bool:
    """Check if the phone number is a valid Egyptian phone number."""
    return bool(re.match(r"^01[0125][0-9]{8}$", phone_number))


def _is_valid_email(email: str) -> bool:
    """Check if the email is a valid email address."""
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.fullmatch(pattern, email))


def _is_strong_password(password: str) -> bool:
    password_regex = re.compile(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$")
    return bool(password_regex.match(password))

def validate_password_strength(password: str) -> None:
    if not _is_strong_password(password):
        raise ValueError(
            "Password must be at least 8 characters long and include uppercase, lowercase, number, and special character."
        )
        

