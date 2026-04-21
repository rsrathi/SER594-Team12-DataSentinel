from pydantic import BaseModel, EmailStr, Field


class SignupRequest(BaseModel):
    """Request body for POST /auth/signup"""

    email: EmailStr
    password: str = Field(min_length=8, max_length=72, description="Minimum 8, maximum 72 characters")
    user_type: str = Field(default="normal", description="User type: 'admin' or 'normal'")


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
    user_type: str

    model_config = {"from_attributes": True}
