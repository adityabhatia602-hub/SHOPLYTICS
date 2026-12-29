"""Pydantic schemas for users, businesses and authentication."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class BusinessPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    business_id: UUID
    business_name: str
    business_type: str | None = None
    location: str | None = None
    created_at: datetime


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    name: str
    email: EmailStr
    created_at: datetime
    business: BusinessPublic | None = None


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    business_name: str = Field(min_length=2, max_length=160)
    business_type: str | None = Field(default=None, max_length=100)
    location: str | None = Field(default=None, max_length=255)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: UserPublic


class MessageResponse(BaseModel):
    message: str
