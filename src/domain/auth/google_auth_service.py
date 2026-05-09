from sqlalchemy import select
from google.oauth2 import id_token
from google.auth.transport import requests
from fastapi import HTTPException
from src.core.config import settings
from src.models.user import OAuthAccount
from src.schemas.google import GoogleUser
    
def verify_google_token(token: str) -> GoogleUser :

    try:
        idinfo = id_token.verify_oauth2_token(
            token,
            requests.Request(),
            settings.GOOGLE_CLIENT_ID,
        )

    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid Google token")

    print(f"============================================================\n{idinfo.get('picture')}")
    return GoogleUser(
        google_id=idinfo["sub"],
        email=idinfo["email"],
        name=idinfo.get("name"),
        picture=idinfo.get("picture"),
        given_name=idinfo.get("given_name"),
        family_name=idinfo.get("family_name"),
        email_verified=idinfo.get("email_verified"),    
    )
    
# def register_oauth_account(db, user_id: str, provider: str, provider_account_id: str):
#     oauth_account = await db.execute(
#             select(OAuthAccount).where(OAuthAccount.provider_account_id == provider_account_id))
#     oauth_account = oauth_account.scalar_one_or_none()
#     if not oauth_account:
#         oauth_account = OAuthAccount(
#             user_id=user_id,
#             provider=provider,
#             provider_account_id=provider_account_id,
#         )
#     db.add(oauth_account)
#     await db.commit()