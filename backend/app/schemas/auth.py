from pydantic import BaseModel, EmailStr, Field


class SignupRequest(BaseModel):
    """Request body for POST /auth/signup"""

    email: EmailStr
    password: str = Field(min_length=8, description="Minimum 8 characters")
    full_name: str | None = Field(default=None, description="Optional display name")


class LoginRequest(BaseModel):
    """Request body for POST /auth/login"""

    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Returned after successful signup or login"""

    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """Public user info (never expose hashed_password)"""

    id: int
    email: str
    full_name: str | None

    model_config = {"from_attributes": True}
