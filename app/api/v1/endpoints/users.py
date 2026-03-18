from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.endpoints.login import error, success
from app.db.session import get_db
from app.core.deps import get_current_active_user, require_permission
from app.core.response import ResponseModel
from app.models.rbac import User
from app.schemas.rbac import (
    UserCreate, UserUpdate, UserListResponse,
    PageResponse, UserInDB
)
from app.crud.user import user as user_crud
from app.crud.rbac import user_rbac

router = APIRouter()


@router.get("/", response_model=ResponseModel)
def get_users(
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("user:read:list"))
):
    """获取用户列表"""
    skip = (page - 1) * page_size
    users = user_crud.get_users_with_roles(db, skip=skip, limit=page_size)

    # 获取总数
    total = user_crud.count(db)
    total_pages = (total + page_size - 1) // page_size if total > 0 else 0

    # 将 SQLAlchemy 模型转换为 Pydantic schema
    from app.schemas.rbac import User as UserSchema
    users_data = []
    for user in users:
        user_dict = {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "phone": user.phone,
            "avatar": user.avatar,
            "is_active": user.is_active,
            "is_superuser": user.is_superuser,
            "created_at": user.created_at,
            "updated_at": user.updated_at,
            "last_login": user.last_login,
            "roles": user.roles if hasattr(user, 'roles') else [],
            "permissions": user.permissions if hasattr(user, 'permissions') else []
        }
        users_data.append(UserSchema(**user_dict))

    return success(
        data=users_data,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )


@router.get("/{user_id}")
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("user:read:detail"))
):
    """获取用户详情"""
    user = user_crud.get_with_roles_and_permissions(db, user_id=user_id)
    if not user:
        return error(message="User not found", code=status.HTTP_404_NOT_FOUND)
    
    # 将 SQLAlchemy 模型转换为 Pydantic schema
    from app.schemas.rbac import User as UserSchema
    user_dict = {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
        "avatar": user.avatar,
        "is_active": user.is_active,
        "is_superuser": user.is_superuser,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
        "last_login": user.last_login,
        "roles": user.roles if hasattr(user, 'roles') else [],
        "permissions": user.permissions if hasattr(user, 'permissions') else []
    }
    user_schema = UserSchema(**user_dict)
    return success(data=user_schema)


@router.post("/", response_model=UserInDB)
def create_user(
    user_in: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("user:create"))
):
    """创建用户"""
    # 检查用户名是否已存在
    existing_user = user_crud.get_by_username(db, username=user_in.username)
    if existing_user:
        return error(message="Username already exists", code=status.HTTP_400_BAD_REQUEST)
    
    # 检查邮箱是否已存在
    if user_in.email:
        existing_email = user_crud.get_by_email(db, email=user_in.email)
        if existing_email:
            return error(message="Email already exists", code=status.HTTP_400_BAD_REQUEST)
    
    user = user_crud.create(db, obj_in=user_in)
    return success(data=user, message="User created successfully")


@router.put("/{user_id}", response_model=UserInDB)
def update_user(
    user_id: int,
    user_in: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("user:update"))
):
    """更新用户"""
    user = user_crud.get(db, id=user_id)
    if not user:
        return error(message="User not found", code=status.HTTP_404_NOT_FOUND)
    
    # 检查邮箱是否已被其他用户使用
    if user_in.email and user_in.email != user.email:
        existing_email = user_crud.get_by_email(db, email=user_in.email)
        if existing_email:
            return error(message="Email already exists", code=status.HTTP_400_BAD_REQUEST)
    
    user = user_crud.update(db, db_obj=user, obj_in=user_in)
    return success(data=user, message="User updated successfully")


@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("user:delete"))
):
    """删除用户"""
    # 不能删除自己
    if current_user.id == user_id:
        return error(message="Cannot delete yourself", code=status.HTTP_400_BAD_REQUEST)
    
    user = user_crud.get(db, id=user_id)
    if not user:
        return error(message="User not found", code=status.HTTP_404_NOT_FOUND)
    
    user_crud.remove(db, id=user_id)
    return success(message="User deleted successfully")


@router.get("/{user_id}/roles")
def get_user_roles(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("user:read:roles"))
):
    """获取用户角色"""
    user = user_crud.get(db, id=user_id)
    if not user:
        return error(message="User not found", code=status.HTTP_404_NOT_FOUND)
    
    roles = user_rbac.get_user_role_codes(db, user_id=user_id)
    return success(data={"roles": roles})


@router.get("/{user_id}/permissions")
def get_user_permissions(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("user:read:permissions"))
):
    """获取用户权限"""
    user = user_crud.get(db, id=user_id)
    if not user:
        return error(message="User not found", code=status.HTTP_404_NOT_FOUND)
    
    permissions = user_rbac.get_user_permissions(db, user_id=user_id)
    return success(data={"permissions": permissions})
