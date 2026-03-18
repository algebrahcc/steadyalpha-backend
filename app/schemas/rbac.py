from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime


# ============ User Schemas ============
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    phone: Optional[str] = None
    avatar: Optional[str] = None
    is_active: bool = True


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    phone: Optional[str] = None
    avatar: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


class UserInDBBase(UserBase):
    id: int
    is_superuser: bool
    created_at: int
    updated_at: Optional[int] = None
    last_login: Optional[int] = None

    class Config:
        from_attributes = True


class User(UserInDBBase):
    roles: List[str] = []
    permissions: List[str] = []


class UserInDB(UserInDBBase):
    hashed_password: str


# ============ Role Schemas ============
class RoleBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None
    is_default: bool = False


class RoleCreate(RoleBase):
    pass


class RoleUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None
    is_default: Optional[bool] = None


class RoleInDBBase(RoleBase):
    id: int
    is_system: bool
    created_at: int
    updated_at: Optional[int] = None

    class Config:
        from_attributes = True


class Role(RoleInDBBase):
    user_count: int = 0
    permission_count: int = 0
    permissions: List[int] = []


class RoleWithPermissions(Role):
    permissions: List[dict]


# ============ Permission Schemas ============
class PermissionBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    code: str = Field(..., min_length=1, max_length=100)
    module: Optional[str] = None
    action: Optional[str] = None
    description: Optional[str] = None


class PermissionCreate(PermissionBase):
    pass


class PermissionUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    module: Optional[str] = None
    action: Optional[str] = None
    description: Optional[str] = None


class PermissionInDBBase(PermissionBase):
    id: int
    is_system: bool
    created_at: int
    updated_at: Optional[int] = None

    class Config:
        from_attributes = True


class Permission(PermissionInDBBase):
    role_count: int = 0


# ============ User-Role Assignment Schemas ============
class UserRoleAssign(BaseModel):
    user_id: int
    role_ids: List[int]


class UserRoleRemove(BaseModel):
    user_id: int
    role_id: int


# ============ Role-Permission Assignment Schemas ============
class RolePermissionAssign(BaseModel):
    role_id: int
    permission_ids: List[int]


class RolePermissionRemove(BaseModel):
    role_id: int
    permission_id: int


# ============ Response Schemas ============
class PageResponse(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int


class UserListResponse(BaseModel):
    data: List[User]
    page: PageResponse


class RoleListResponse(BaseModel):
    data: List[Role]
    page: PageResponse


class PermissionListResponse(BaseModel):
    data: List[Permission]
    page: PageResponse


# ============ Token Schemas ============
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    username: Optional[str] = None


class UserLoginData(BaseModel):
    userId: str
    userName: str
    roles: List[str]
    permissions: List[str]
    accessToken: str


class UserLoginResponse(BaseModel):
    code: int
    message: str
    data: UserLoginData
