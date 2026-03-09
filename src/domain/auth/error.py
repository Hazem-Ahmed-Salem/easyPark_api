from fastapi import HTTPException, status
import logging

logger = logging.getLogger(__name__)

def handle_integrity_error(e):
    constraint = e.orig.__cause__.constraint_name
    if constraint == "ix_users_email":
        return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Email already registered",
    )

    elif constraint == "ix_users_username":
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered",
        )

    elif constraint == "profiles_phone_number_key":
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Phone number already registered",
        )

    else:
        logger.error(e)
        return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Registration failed {constraint}",
        )