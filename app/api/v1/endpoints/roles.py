from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.endpoints.login import error, success
from app.db.session import get_db
from app.core.deps import get_current_active_user, require_permission
from app.core.response import ResponseModel
from app.models.rbac import User
from app.schemas.rbac import (
    RoleCreate, RoleUpdate, RoleListResponse,
    PageResponse, RoleWithPermissions, UserRoleAssign
)
from app.crud.rbac import role, user_role

router = APIRouter()


@router.get("/", response_model=ResponseModel)
def get_roles(
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("role:read:list"))
):
    """获取角色列表"""
    skip = (page - 1) * page_size
    roles = role.get_roles_with_stats(db, skip=skip, limit=page_size)

    total = role.count(db)
    total_pages = (total + page_size - 1) // page_size if total > 0 else 0

    # 将 SQLAlchemy 模型转换为 Pydantic schema
    from app.schemas.rbac import Role as RoleSchema
    roles_data = []
    for r in roles:
        role_dict = {
            "id": r.id,
            "name": r.name,
            "code": r.code,
            "description": r.description,
            "is_default": r.is_default,
            "is_system": r.is_system,
            "user_count": r.user_count if hasattr(r, 'user_count') else 0,
            "permission_count": r.permission_count if hasattr(r, 'permission_count') else 0,
            "permissions": [],  # 只返回权限 ID 列表
            "created_at": r.created_at,
            "updated_at": r.updated_at
        }
        # 获取角色的权限 ID 列表
        if hasattr(r, 'role_permissions'):
            role_dict["permissions"] = [rp.permission_id for rp in r.role_permissions]
        roles_data.append(RoleSchema(**role_dict))

    return success(
        data=roles_data,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )


@router.get("/{role_id}")
def get_role(
    role_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("role:read:detail"))
):
    """获取角色详情"""
    role_obj = role.get_with_permissions(db, role_id=role_id)
    if not role_obj:
        return error(message="Role not found", code=status.HTTP_404_NOT_FOUND)
    
    # 将 SQLAlchemy 模型转换为 Pydantic schema
    from app.schemas.rbac import Role as RoleSchema
    role_dict = {
        "id": role_obj.id,
        "name": role_obj.name,
        "code": role_obj.code,
        "description": role_obj.description,
        "is_default": role_obj.is_default,
        "is_system": role_obj.is_system,
        "user_count": role_obj.user_count if hasattr(role_obj, 'user_count') else 0,
        "permission_count": role_obj.permission_count if hasattr(role_obj, 'permission_count') else 0,
        "permissions": [],
        "created_at": role_obj.created_at,
        "updated_at": role_obj.updated_at
    }
    
    # 获取角色的权限 ID 列表
    if hasattr(role_obj, 'role_permissions'):
        role_dict["permissions"] = [rp.permission_id for rp in role_obj.role_permissions]
    
    role_schema = RoleSchema(**role_dict)
    return success(data=role_schema)


@router.post("/", response_model=RoleWithPermissions)
def create_role(
    role_in: RoleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("role:create"))
):
    """创建角色"""
    # 检查角色代码是否已存在
    existing_role = role.get_by_code(db, code=role_in.code)
    if existing_role:
        return error(message="Role code already exists", code=status.HTTP_400_BAD_REQUEST)
    
    role_obj = role.create(db, obj_in=role_in)
    return success(data=role_obj, message="Role created successfully")


@router.put("/{role_id}", response_model=RoleWithPermissions)
def update_role(
    role_id: int,
    role_in: RoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("role:update"))
):
    """更新角色"""
    role_obj = role.get(db, id=role_id)
    if not role_obj:
        return error(message="Role not found", code=status.HTTP_404_NOT_FOUND)
    
    # 系统角色不能修改代码
    if role_obj.is_system and role_in.code and role_in.code != role_obj.code:
        return error(message="Cannot change code of system role", code=status.HTTP_400_BAD_REQUEST)
    
    # 检查代码是否已被其他角色使用
    if role_in.code and role_in.code != role_obj.code:
        existing_role = role.get_by_code(db, code=role_in.code)
        if existing_role:
            return error(message="Role code already exists", code=status.HTTP_400_BAD_REQUEST)
    
    role_obj = role.update(db, db_obj=role_obj, obj_in=role_in)
    return success(data=role_obj, message="Role updated successfully")


@router.delete("/{role_id}")
def delete_role(
    role_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("role:delete"))
):
    """删除角色"""
    role_obj = role.get(db, id=role_id)
    if not role_obj:
        return error(message="Role not found", code=status.HTTP_404_NOT_FOUND)
    
    # 系统角色不能删除
    if role_obj.is_system:
        return error(message="Cannot delete system role", code=status.HTTP_400_BAD_REQUEST)
    
    role.remove(db, id=role_id)
    return success(message="Role deleted successfully")


@router.get("/{role_id}/permissions")
def get_role_permissions(
    role_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("role:read:permissions"))
):
    """获取角色权限"""
    role_obj = role.get_with_permissions(db, role_id=role_id)
    if not role_obj:
        return error(message="Role not found", code=status.HTTP_404_NOT_FOUND)
    
    return success(data={"permissions": role_obj.permissions})


@router.post("/{role_id}/permissions")
def assign_permissions(
    role_id: int,
    assign_data: UserRoleAssign,  # 复用UserRoleAssign结构
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("role:assign:permissions"))
):
    """为角色分配权限"""
    role_obj = role.get(db, id=role_id)
    if not role_obj:
        return error(message="Role not found", code=status.HTTP_404_NOT_FOUND)
    
    # 系统角色不能修改权限
    if role_obj.is_system:
        return error(message="Cannot modify permissions of system role", code=status.HTTP_400_BAD_REQUEST)
    
    from app.schemas.rbac import RolePermissionAssign
    perm_data = RolePermissionAssign(role_id=role_id, permission_ids=assign_data.role_ids)
    role_obj = role.assign_permissions(db, role_id=role_id, permission_ids=perm_data.permission_ids)
    return success(message="Permissions assigned successfully")


@router.get("/{role_id}/users")
def get_role_users(
    role_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("role:read:users"))
):
    """获取拥有该角色的用户"""
    role_obj = role.get(db, id=role_id)
    if not role_obj:
        return error(message="Role not found", code=status.HTTP_404_NOT_FOUND)
    
    users = user_role.get_role_users(db, role_id=role_id)
    return success(data={"users": users})
