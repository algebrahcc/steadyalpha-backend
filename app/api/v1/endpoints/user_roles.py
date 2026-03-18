from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.endpoints.login import error, success
from app.db.session import get_db
from app.core.deps import get_current_active_user, require_permission
from app.models.rbac import User
from app.schemas.rbac import UserRoleAssign, UserRoleRemove
from app.crud.rbac import user_role
from app.crud.user import user as user_crud

router = APIRouter()


@router.post("/assign")
def assign_roles_to_user(
    assign_data: UserRoleAssign,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("user:assign:roles"))
):
    """为用户分配角色"""
    # 检查用户是否存在
    user = user_crud.get(db, id=assign_data.user_id)
    if not user:
        return error(message="User not found", code=status.HTTP_404_NOT_FOUND)
    
    # 检查是否在为自己分配角色
    if current_user.id == assign_data.user_id and not current_user.is_superuser:
        return error(message="Cannot assign roles to yourself", code=status.HTTP_400_BAD_REQUEST)
    
    # 分配角色
    result = user_role.assign_roles(db, user_id=assign_data.user_id, role_ids=assign_data.role_ids)
    if not result:
        return error(message="Failed to assign roles", code=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    # 获取更新后的角色列表
    roles = user_role.get_user_roles(db, user_id=assign_data.user_id)
    role_codes = [r.code for r in roles]
    
    return success(
        data={"roles": role_codes},
        message="Roles assigned successfully"
    )


@router.delete("/remove")
def remove_role_from_user(
    remove_data: UserRoleRemove,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("user:remove:roles"))
):
    """从用户移除角色"""
    # 检查用户是否存在
    user = user_crud.get(db, id=remove_data.user_id)
    if not user:
        return error(message="User not found", code=status.HTTP_404_NOT_FOUND)
    
    # 检查是否在移除自己的角色
    if current_user.id == remove_data.user_id and not current_user.is_superuser:
        return error(message="Cannot remove roles from yourself", code=status.HTTP_400_BAD_REQUEST)
    
    # 移除角色
    result = user_role.remove_role(db, user_id=remove_data.user_id, role_id=remove_data.role_id)
    if not result:
        return error(message="Failed to remove role", code=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    # 获取更新后的角色列表
    roles = user_role.get_user_roles(db, user_id=remove_data.user_id)
    role_codes = [r.code for r in roles]
    
    return success(
        data={"roles": role_codes},
        message="Role removed successfully"
    )


@router.get("/{user_id}/available-roles")
def get_available_roles_for_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("user:read:roles"))
):
    """获取用户当前角色和所有可用角色"""
    # 检查用户是否存在
    user = user_crud.get(db, id=user_id)
    if not user:
        return error(message="User not found", code=status.HTTP_404_NOT_FOUND)
    
    # 获取用户当前角色
    from app.crud.rbac import role as role_crud
    current_roles = user_role.get_user_roles(db, user_id=user_id)
    current_role_ids = [r.id for r in current_roles]
    
    # 获取所有角色
    all_roles = role_crud.get_multi(db, skip=0, limit=1000)
    
    return success(data={
        "current_roles": [
            {"id": r.id, "name": r.name, "code": r.code} for r in current_roles
        ],
        "available_roles": [
            {"id": r.id, "name": r.name, "code": r.code} for r in all_roles
        ]
    })
