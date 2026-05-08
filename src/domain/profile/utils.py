
import re
import os
import uuid
from fastapi import UploadFile
from src.models.user import Profile, User,OAuthAccount
from src.models.wallet import Wallet
from src.schemas.wallet import WalletInfo
from src.schemas.profile import ProfileResponse, ProfileUpdateRequest


async def to_profile_response(
    user: User,
    profile: Profile,
    wallet: Wallet | None,
    oauth_account: OAuthAccount | None
) -> ProfileResponse:

    return ProfileResponse(
        id=str(profile.id),
        user_id=str(profile.user_id),
        email=user.email,
        username=user.username,
        national_id=user.national_id,
        phone_number=profile.phone_number,
        first_name=profile.first_name,
        last_name=profile.last_name,
        full_name=f"{profile.first_name} {profile.last_name}",
        profile_picture=profile.profile_picture,
        role=user.role,
        is_active=user.is_active,
        is_verified=user.is_verified,
        provider=oauth_account.provider if oauth_account else "Regular Account",

        # ✅ Wallet mapping
        wallet=WalletInfo(
            id=str(wallet.id),
            balance=wallet.balance,
            currency=wallet.currency,
            updated_at=wallet.updated_at,
        ) if wallet else None,

        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


def is_valid_profile_update(data: ProfileUpdateRequest) -> bool:
    def is_non_empty_text(value: str) -> bool:
        return bool(value and value.strip())

    if data.first_name is not None:
        val = data.first_name.strip()
        if not is_non_empty_text(val) or len(val) > 255:
            return False
        data.first_name = val

    if data.last_name is not None:
        val = data.last_name.strip()
        if not is_non_empty_text(val) or len(val) > 255:
            return False
        data.last_name = val

    if data.phone_number is not None:
        val = data.phone_number.strip()
        if not re.fullmatch(r"^[0-9]{11,15}$", val):
            return False
        data.phone_number = val

    if data.username is not None:
        val = data.username.strip()
        if not val or len(val) > 50:
            return False
        data.username = val

    if data.national_id is not None:
        val = data.national_id.strip()
        if not re.fullmatch(r"^[0-9]{14}$", val):
            return False
        data.national_id = val

    return True


UPLOAD_DIR = "uploads/profile_pictures"

async def save_profile_picture(file: UploadFile) -> str:
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    file_ext = file.filename.split(".")[-1]
    filename = f"{uuid.uuid4()}.{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, filename)

    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    # return URL/path (adjust if using CDN)
    return f"/{file_path}"