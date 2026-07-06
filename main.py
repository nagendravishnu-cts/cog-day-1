"""FastAPI application with registration endpoint."""

from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated

from database import get_db, init_db, close_db
from models import User
from schemas import UserRegisterRequest, UserRegisterResponse, ErrorResponse
from security import hash_password

# Initialize FastAPI app
app = FastAPI(
    title="User Registration API",
    description="Production-ready user registration endpoint",
    version="1.0.0",
)


@app.on_event("startup")
async def startup():
    """Initialize database on startup."""
    await init_db()


@app.on_event("shutdown")
async def shutdown():
    """Close database connections on shutdown."""
    await close_db()


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.post(
    "/register",
    response_model=UserRegisterResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        409: {
            "model": ErrorResponse,
            "description": "Email already registered",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Email already registered",
                        "error_code": "EMAIL_EXISTS",
                    }
                }
            },
        },
        422: {
            "description": "Validation error (invalid email, weak password, etc)",
        },
    },
)
async def register_user(
    request: UserRegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserRegisterResponse:
    """
    Register a new user with email and password.

    **Requirements:**
    - Email must be valid (RFC 5322 compliant)
    - Password must be at least 12 characters with uppercase, lowercase, and digits
    - Email must be unique (not already registered)

    **Returns:**
    - 201 Created: User successfully registered
    - 409 Conflict: Email already exists
    - 422 Unprocessable Entity: Validation error

    **Example:**
    ```json
    {
        "email": "user@example.com",
        "password": "SecurePass123!",
        "first_name": "John",
        "last_name": "Doe"
    }
    ```
    """
    
    # Input sanitization: normalize email to lowercase
    email_normalized = request.email.lower().strip()

    # Check if email already exists
    stmt = select(User).where(User.email == email_normalized)
    result = await db.execute(stmt)
    existing_user = result.scalars().first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
            headers={"X-Error-Code": "EMAIL_EXISTS"},
        )

    # Hash password securely using bcrypt
    password_hash = hash_password(request.password)

    # Create new user
    new_user = User(
        email=email_normalized,
        password_hash=password_hash,
        first_name=request.first_name,
        last_name=request.last_name,
        is_active=True,
        is_verified=False,
    )

    # Add user to session and commit
    db.add(new_user)
    try:
        await db.commit()
        await db.refresh(new_user)
    except Exception as e:
        await db.rollback()
        # Handle unique constraint violation that might occur due to race condition
        if "unique" in str(e).lower() or "duplicate" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered",
                headers={"X-Error-Code": "EMAIL_EXISTS"},
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during registration",
        )

    return UserRegisterResponse(
        message="User registered successfully",
        user=new_user,
    )


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Welcome to User Registration API",
        "endpoints": {
            "register": "POST /register",
            "health": "GET /health",
            "docs": "GET /docs",
        },
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
