# User Registration API

A production-ready FastAPI registration endpoint with secure password hashing, async database support, and comprehensive validation.

## Features

✅ **Secure Password Hashing**: Bcrypt with configurable rounds (12 by default)  
✅ **Email Validation**: RFC 5322 compliant email validation  
✅ **Password Requirements**: Minimum 12 characters with uppercase, lowercase, and digits  
✅ **Async Database**: SQLAlchemy async support for high concurrency  
✅ **Input Sanitization**: Email normalization and name field sanitization  
✅ **Proper HTTP Status Codes**: 201 (Created), 409 (Conflict), 422 (Validation Error)  
✅ **Error Handling**: Comprehensive error messages with error codes  
✅ **OpenAPI Documentation**: Auto-generated Swagger UI at `/docs`  

## Project Structure

```
├── main.py                 # FastAPI app and registration endpoint
├── schemas.py              # Pydantic models for validation
├── models.py               # SQLAlchemy ORM models
├── database.py             # Database configuration and async session management
├── security.py             # Password hashing utilities
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variables template
└── README.md               # This file
```

## Installation

### 1. Clone and Setup

```bash
cd /workspaces/cog-day-1
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
cp .env.example .env
```

For production with PostgreSQL, update `.env`:
```
DATABASE_URL=postgresql+asyncpg://user:password@localhost/dbname
```

## Running the Application

### Development Mode

```bash
python main.py
```

The API will be available at `http://localhost:8000`

### With Uvicorn Directly

```bash
uvicorn main:app --reload
```

### API Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API Endpoints

### POST /register

Register a new user.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!",
  "first_name": "John",
  "last_name": "Doe"
}
```

**Success Response (201 Created):**
```json
{
  "message": "User registered successfully",
  "user": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "user@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "is_active": true,
    "is_verified": false,
    "created_at": "2024-01-15T10:30:00"
  }
}
```

**Error Response - Email Already Exists (409 Conflict):**
```json
{
  "detail": "Email already registered",
  "error_code": "EMAIL_EXISTS"
}
```

**Error Response - Validation Error (422 Unprocessable Entity):**
```json
{
  "detail": [
    {
      "type": "string_too_short",
      "loc": ["body", "password"],
      "msg": "String should have at least 12 characters",
      "input": "short"
    }
  ]
}
```

### GET /health

Health check endpoint.

**Response:**
```json
{
  "status": "healthy"
}
```

### GET /

Root endpoint with API information.

## Validation Rules

### Email
- RFC 5322 compliant format
- Must be unique (not already registered)
- Normalized to lowercase for storage

### Password
- Minimum 12 characters
- Maximum 128 characters
- Must contain at least one uppercase letter
- Must contain at least one lowercase letter
- Must contain at least one digit
- Hashed with bcrypt (cost factor: 12)

### Names (Optional)
- Maximum 100 characters each
- Whitespace stripped

## Security Features

### Password Security
```python
from security import hash_password, verify_password

# Hashing
hashed = hash_password("SecurePass123!")

# Verification
is_valid = verify_password("SecurePass123!", hashed)
```

- Uses bcrypt with 12 rounds (configurable)
- Automatically salts passwords
- Resistant to timing attacks

### Input Sanitization
- Email normalized (lowercase, stripped)
- Name fields stripped of whitespace
- Type validation via Pydantic

### Database Security
- Parameterized queries (prevents SQL injection)
- Unique constraints on email
- Async transactions with rollback on error

## Database Models

### User Table
```sql
CREATE TABLE users (
    id VARCHAR(36) PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    created_at DATETIME DEFAULT NOW(),
    updated_at DATETIME DEFAULT NOW(),
    INDEX ix_users_email (email),
    INDEX ix_users_created_at (created_at)
);
```

## Testing with cURL

### Register a User
```bash
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "SecurePass123!",
    "first_name": "John",
    "last_name": "Doe"
  }'
```

### Register with Duplicate Email
```bash
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "SecurePass123!",
    "first_name": "Jane"
  }'
```
Returns: `409 Conflict`

### Weak Password Validation
```bash
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "new@example.com",
    "password": "weak"
  }'
```
Returns: `422 Unprocessable Entity`

### Health Check
```bash
curl http://localhost:8000/health
```

## Testing with Python

```python
import asyncio
import httpx

async def test_registration():
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/register",
            json={
                "email": "user@example.com",
                "password": "SecurePass123!",
                "first_name": "John",
                "last_name": "Doe",
            },
        )
        print(response.status_code)
        print(response.json())

asyncio.run(test_registration())
```

## Production Deployment

### Using PostgreSQL
Update `.env`:
```
DATABASE_URL=postgresql+asyncpg://user:password@host:5432/dbname
```

### Using Gunicorn with Uvicorn Workers
```bash
pip install gunicorn
gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Docker Deployment
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite+aiosqlite:///./test.db` | Database connection string |
| `ENVIRONMENT` | `development` | Environment (development/production) |
| `DEBUG` | `true` | Enable debug mode |

## Error Codes

| Code | Status | Description |
|------|--------|-------------|
| `EMAIL_EXISTS` | 409 | Email already registered |
| Pydantic validation | 422 | Invalid input validation |
| Internal error | 500 | Unexpected server error |

## Troubleshooting

### Database Lock (SQLite)
For development with SQLite, if you encounter lock errors:
```bash
rm test.db
python main.py
```

### ModuleNotFoundError
Ensure virtual environment is activated:
```bash
source venv/bin/activate
pip install -r requirements.txt
```

### Port Already in Use
```bash
uvicorn main:app --port 8001
```

## Performance Considerations

- **Bcrypt Cost Factor**: Set to 12 for security vs speed balance. Adjust in `security.py` if needed.
- **Async Database**: Supports high concurrency with async/await pattern
- **Connection Pooling**: Configured automatically by SQLAlchemy
- **Email Normalization**: Prevents case-sensitivity issues

## License

MIT

## Author

Senior Python Developer - Production-Ready Implementation