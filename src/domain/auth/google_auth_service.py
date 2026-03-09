from google.oauth2 import id_token
from google.auth.transport import requests
from fastapi import HTTPException
from src.core.config import settings
from src.schemas.auth import GoogleUser
    
def verify_google_token(token: str) -> GoogleUser :

    try:
        idinfo = id_token.verify_oauth2_token(
            token,
            requests.Request(),
            settings.GOOGLE_CLIENT_ID,
        )

    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid Google token")

    return GoogleUser(
        google_id=idinfo["sub"],
        email=idinfo["email"],
        name=idinfo.get("name"),
        picture=idinfo.get("picture"),
        given_name=idinfo.get("given_name"),
        family_name=idinfo.get("family_name"),
        email_verified=idinfo.get("email_verified"),    
    )
    
