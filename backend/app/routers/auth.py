from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.database import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, SignupRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/signup",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
def signup(payload: SignupRequest, db: Session = Depends(get_db)):
    """
    Create a new user account.

    - Checks that the email is not already registered.
    - Hashes the password with bcrypt before storing.
    - Returns a JWT access token on success.

    **Request Body:**
    ```json
    {
      "email": "user@example.com",
      "password": "yourpassword123",
      "user_type": "admin user"
    }
    ```
    """
    
    # Check if email already exists
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists.",
        )

    # Create and persist the new user
    new_user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        user_type=payload.user_type,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # Issue a JWT token
    token = create_access_token(subject=new_user.email)
    return TokenResponse(access_token=token)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login with email and password",
)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """
    Authenticate an existing user.

    - Looks up the user by email.
    - Verifies the password against the stored bcrypt hash.
    - Returns a JWT access token on success.

    **Request Body:**
    ```json
    {
      "email": "user@example.com",
      "password": "yourpassword123"
    }
    ```
    """
    
    user = db.query(User).filter(User.email == payload.email).first()

    # Use a generic error message to avoid leaking whether the email exists
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(subject=user.email)
    return TokenResponse(access_token=token)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user info",
)
def get_me(request: Request):
    """
    Get the currently authenticated user's information.
    
    Requires a valid JWT token in the Authorization header.
    
    **Returns:**
    - User ID, email, and user type
    """
    if not hasattr(request.state, 'user'):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = request.state.user
    return UserResponse(
        id=user.id,
        email=user.email,
        user_type=user.user_type
    )
