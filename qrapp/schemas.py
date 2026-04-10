from pydantic import BaseModel, Field
from datetime import datetime

class UserCreate(BaseModel):
    full_name: str = Field(..., min_length=2)
    session_id: str = Field(..., min_length=6)

class UserOut(BaseModel):
    id: int
    full_name: str
    session_id: str

    class Config:
        from_attributes = True

class QrResponse(BaseModel):
    qr_base64: str
    expires_at: str

class VerifyRequest(BaseModel):
    code: str

class VerifyResponse(BaseModel):
    success: bool
    message: str