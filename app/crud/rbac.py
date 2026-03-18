from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.crud.base import CRUDBase
from app.models.rbac import Role, Permission, UserRole, RolePermission, User
from app.schemas.rbac import RoleCreate, RoleUpdate, PermissionCreate, PermissionUpdate
from app.core.security import get_password_hash


class CRUDRole(CRUDBase[Role, RoleCreate, RoleUpdate]):
    def get_by_code(self, db: Session, *, code: str) -> Optional[Role]:
        return db.query(Role).filter(Role.code == code).first()

    def get_with_permissions(self, db: Session, *, role_id: int) -> Optional[Role]:
        role = db.query(Role).filter(Role.id == role_id).first()
        if role:
            role.permissions = [
                {"id": rp.permission.id, "name": rp.permission.name, "code": rp.permission.code}
                for rp in role.role_permissions
            ]
        return role

    def get_roles_with_stats(self, db: Session, *, skip: int = 0, limit: int = 100) -> List[Role]:
        roles = db.query(Role).offset(skip).limit(limit).all()
        for role in roles:
            role.user_count = len(role.user_roles)
            role.permission_count = len(role.role_permissions)
        return roles

    def assign_permissions(self, db: Session, *, role_id: int, permission_ids: List[int]) -> Role:
        role = db.query(Role).filter(Role.id == role_id).first()
        if not role:
            return None
        
        # 删除现有权限关联
        db.query(RolePermission).filter(RolePermission.role_id == role_id).delete()
        
        # 添加新权限关联
        for perm_id in permission_ids:
            role_permission = RolePermission(role_id=role_id, permission_id=perm_id)
            db.add(role_permission)
        
        db.commit()
        db.refresh(role)
        return role

    def remove_permission(self, db: Session, *, role_id: int, permission_id: int) -> bool:
        db.query(RolePermission).filter(
            and_(RolePermission.role_id == role_id, RolePermission.permission_id == permission_id)
        ).delete()
        db.commit()
        return True


role = CRUDRole(Role)


class CRUDPermission(CRUDBase[Permission, PermissionCreate, PermissionUpdate]):
    def get_by_code(self, db: Session, *, code: str) -> Optional[Permission]:
        return db.query(Permission).filter(Permission.code == code).first()

    def get_with_roles(self, db: Session, *, permission_id: int) -> Optional[Permission]:
        permission = db.query(Permission).filter(Permission.id == permission_id).first()
        if permission:
            permission.role_count = len(permission.role_permissions)
        return permission

    def get_permissions_with_stats(self, db: Session, *, skip: int = 0, limit: int = 100) -> List[Permission]:
        permissions = db.query(Permission).offset(skip).limit(limit).all()
        for perm in permissions:
            perm.role_count = len(perm.role_permissions)
        return permissions

    def get_by_module(self, db: Session, *, module: str) -> List[Permission]:
        return db.query(Permission).filter(Permission.module == module).all()


permission = CRUDPermission(Permission)


class CRUDUserRole:
    def get_user_roles(self, db: Session, *, user_id: int) -> List[Role]:
        user_roles = db.query(UserRole).filter(UserRole.user_id == user_id).all()
        return [ur.role for ur in user_roles]

    def assign_roles(self, db: Session, *, user_id: int, role_ids: List[int]) -> bool:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return False
        
        # 删除现有角色关联
        db.query(UserRole).filter(UserRole.user_id == user_id).delete()
        
        # 添加新角色关联
        for role_id in role_ids:
            user_role = UserRole(user_id=user_id, role_id=role_id)
            db.add(user_role)
        
        db.commit()
        return True

    def remove_role(self, db: Session, *, user_id: int, role_id: int) -> bool:
        db.query(UserRole).filter(
            and_(UserRole.user_id == user_id, UserRole.role_id == role_id)
        ).delete()
        db.commit()
        return True

    def get_role_users(self, db: Session, *, role_id: int) -> List[User]:
        user_roles = db.query(UserRole).filter(UserRole.role_id == role_id).all()
        return [ur.user for ur in user_roles]


user_role = CRUDUserRole()


class CRUDUserRBAC:
    def get_user_permissions(self, db: Session, *, user_id: int) -> List[str]:
        """获取用户的所有权限代码"""
        if not user_id:
            return []
        
        # 超级用户拥有所有权限
        user = db.query(User).filter(User.id == user_id).first()
        if user and user.is_superuser:
            return ["*:*:*"]
        
        # 获取用户角色
        user_roles = db.query(UserRole).filter(UserRole.user_id == user_id).all()
        role_ids = [ur.role_id for ur in user_roles]
        
        if not role_ids:
            return []
        
        # 获取角色的所有权限
        role_permissions = db.query(RolePermission).filter(
            RolePermission.role_id.in_(role_ids)
        ).all()
        
        permission_ids = list(set([rp.permission_id for rp in role_permissions]))
        if not permission_ids:
            return []
        
        permissions = db.query(Permission).filter(Permission.id.in_(permission_ids)).all()
        return [p.code for p in permissions]

    def get_user_role_codes(self, db: Session, *, user_id: int) -> List[str]:
        """获取用户的所有角色代码"""
        if not user_id:
            return []
        
        user = db.query(User).filter(User.id == user_id).first()
        if user and user.is_superuser:
            return ["super_admin"]
        
        user_roles = db.query(UserRole).filter(UserRole.user_id == user_id).all()
        return [ur.role.code for ur in user_roles if ur.role]

    def check_permission(self, db: Session, *, user_id: int, required_permission: str) -> bool:
        """检查用户是否拥有指定权限"""
        if not user_id:
            return False
        
        # 超级用户拥有所有权限
        user = db.query(User).filter(User.id == user_id).first()
        if user and user.is_superuser:
            return True
        
        permissions = self.get_user_permissions(db, user_id=user_id)
        
        # 检查是否有超级权限
        if "*:*:*" in permissions:
            return True
        
        # 精确匹配
        if required_permission in permissions:
            return True
        
        # 模块级权限检查 (如 market:*:*)
        parts = required_permission.split(":")
        if len(parts) == 3:
            module_perm = f"{parts[0]}:*:*"
            if module_perm in permissions:
                return True
            
            action_perm = f"{parts[0]}:{parts[1]}:*"
            if action_perm in permissions:
                return True
        
        return False


user_rbac = CRUDUserRBAC()
