from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.endpoints.login import error, success
from app.db.session import get_db
from app.core.deps import get_current_active_user, require_permission
from app.core.response import ResponseModel
from app.models.rbac import User
from app.schemas.rbac import (
    PermissionCreate, PermissionUpdate, PermissionListResponse,
    PageResponse
)
from app.crud.rbac import permission

router = APIRouter()


@router.get("/", response_model=ResponseModel)
def get_permissions(
    page: int = 1,
    page_size: int = 20,
    module: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("permission:read:list"))
):
    """获取权限列表"""
    skip = (page - 1) * page_size

    if module:
        # 按模块筛选
        permissions = permission.get_by_module(db, module=module)
    else:
        permissions = permission.get_permissions_with_stats(db, skip=skip, limit=page_size)

    if not module:
        total = permission.count(db)
    else:
        total = len(permissions)
        permissions = permissions[skip:skip + page_size]

    total_pages = (total + page_size - 1) // page_size if total > 0 else 0

    # 将 SQLAlchemy 模型转换为 Pydantic schema
    from app.schemas.rbac import Permission as PermissionSchema
    permissions_data = []
    for perm in permissions:
        perm_dict = {
            "id": perm.id,
            "name": perm.name,
            "code": perm.code,
            "module": perm.module,
            "action": perm.action,
            "description": perm.description,
            "is_system": perm.is_system,
            "role_count": perm.role_count if hasattr(perm, 'role_count') else 0,
            "created_at": perm.created_at,
            "updated_at": perm.updated_at
        }
        permissions_data.append(PermissionSchema(**perm_dict))

    return success(
        data=permissions_data,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )


@router.get("/{permission_id}")
def get_permission(
    permission_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("permission:read:detail"))
):
    """获取权限详情"""
    permission_obj = permission.get_with_roles(db, permission_id=permission_id)
    if not permission_obj:
        return error(message="Permission not found", code=status.HTTP_404_NOT_FOUND)
    return success(data=permission_obj)


@router.post("/")
def create_permission(
    permission_in: PermissionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("permission:create"))
):
    """创建权限"""
    # 检查权限代码是否已存在
    existing_permission = permission.get_by_code(db, code=permission_in.code)
    if existing_permission:
        return error(message="Permission code already exists", code=status.HTTP_400_BAD_REQUEST)
    
    permission_obj = permission.create(db, obj_in=permission_in)
    return success(data=permission_obj, message="Permission created successfully")


@router.put("/{permission_id}")
def update_permission(
    permission_id: int,
    permission_in: PermissionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("permission:update"))
):
    """更新权限"""
    permission_obj = permission.get(db, id=permission_id)
    if not permission_obj:
        return error(message="Permission not found", code=status.HTTP_404_NOT_FOUND)
    
    # 系统权限不能修改代码
    if permission_obj.is_system and permission_in.code and permission_in.code != permission_obj.code:
        return error(message="Cannot change code of system permission", code=status.HTTP_400_BAD_REQUEST)
    
    # 检查代码是否已被其他权限使用
    if permission_in.code and permission_in.code != permission_obj.code:
        existing_permission = permission.get_by_code(db, code=permission_in.code)
        if existing_permission:
            return error(message="Permission code already exists", code=status.HTTP_400_BAD_REQUEST)
    
    permission_obj = permission.update(db, db_obj=permission_obj, obj_in=permission_in)
    return success(data=permission_obj, message="Permission updated successfully")


@router.delete("/{permission_id}")
def delete_permission(
    permission_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("permission:delete"))
):
    """删除权限"""
    permission_obj = permission.get(db, id=permission_id)
    if not permission_obj:
        return error(message="Permission not found", code=status.HTTP_404_NOT_FOUND)
    
    # 系统权限不能删除
    if permission_obj.is_system:
        return error(message="Cannot delete system permission", code=status.HTTP_400_BAD_REQUEST)
    
    permission.remove(db, id=permission_id)
    return success(message="Permission deleted successfully")


@router.get("/modules/list")
def get_modules(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("permission:read:modules"))
):
    """获取所有权限模块"""
    from sqlalchemy import distinct
    modules = db.query(distinct(permission.model.Permission.module)).filter(
        permission.model.Permission.module.isnot(None)
    ).all()
    
    module_list = [m[0] for m in modules if m[0]]
    return success(data={"modules": module_list})
