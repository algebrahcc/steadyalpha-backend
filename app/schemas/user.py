from pydantic import BaseModel
from typing import Optional

class UserBase(BaseModel):
    username: str
    email: Optional[str] = None
    is_active: Optional[bool] = True
    is_superuser: bool = False

class UserCreate(UserBase):
    password: str

class UserUpdate(UserBase):
    password: Optional[str] = None

class UserInDBBase(UserBase):
    id: Optional[int] = None

    class Config:
        from_attributes = True

class User(UserInDBBase):
    pass

class UserInDB(UserInDBBase):
    hashed_password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class UserLoginData(BaseModel):
    username: str
    roles: list[str]
    accessToken: str
    refreshToken: str
    expires: str
    avatar: Optional[str] = ""
    nickname: Optional[str] = ""
    permissions: Optional[list[str]] = []

class UserLoginResponse(BaseModel):
    success: bool
    data: UserLoginData
