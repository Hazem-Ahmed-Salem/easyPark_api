


from src.models.user import Profile, User,OAuthAccount
from src.schemas.profile import ProfileResponse


async def to_profile_response(user: User, profile: Profile,OauthAccount: OAuthAccount|None) -> ProfileResponse:
    """Convert Profile model to ProfileResponse schema."""
    return ProfileResponse(
        id=str(profile.id),
        user_id=str(profile.user_id),
        email=user.email,
        first_name=profile.first_name,
        last_name=profile.last_name,
        full_name=f"{profile.first_name} {profile.last_name}",
        profile_picture=profile.profile_picture,
        role=user.role,
        is_active=user.is_active,
        is_verified=user.is_verified,
        provider=OauthAccount.provider if OauthAccount else "Regular Account",
        created_at=profile.created_at,
        updated_at=profile.updated_at
    )