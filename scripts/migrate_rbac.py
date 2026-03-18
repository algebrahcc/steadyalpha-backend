"""
数据库迁移脚本 - 添加RBAC支持
此脚本会更新现有数据库，不会删除现有数据
"""
import sys
import os
import io

# 设置标准输出编码为UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 将 backend 目录加入 python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from app.db.session import engine
from app.models.rbac import Role, Permission, UserRole, RolePermission
from app.core.security import get_password_hash


def migrate_user_table():
    """迁移User表，添加新字段"""
    print("=" * 50)
    print("步骤 1: 迁移User表结构")
    print("=" * 50)
    
    with engine.connect() as conn:
        # 检查并添加新字段
        columns_to_add = [
            ("full_name", "VARCHAR(100)"),
            ("phone", "VARCHAR(20)"),
            ("avatar", "VARCHAR(255)"),
            ("created_at", "INTEGER"),
            ("updated_at", "INTEGER"),
            ("last_login", "INTEGER"),
        ]
        
        for column_name, column_type in columns_to_add:
            try:
                # 检查列是否存在
                result = conn.execute(text(
                    f"SELECT column_name FROM information_schema.columns "
                    f"WHERE table_name='user' AND column_name='{column_name}'"
                ))
                exists = result.fetchone()
                
                if not exists:
                    conn.execute(text(
                        f"ALTER TABLE user ADD COLUMN {column_name} {column_type}"
                    ))
                    conn.commit()
                    print(f"✓ 添加列: {column_name}")
                else:
                    print(f"  列已存在: {column_name}")
            except Exception as e:
                print(f"✗ 添加列失败 {column_name}: {e}")
        
        # 如果没有created_at数据，设置默认值
        try:
            result = conn.execute(text(
                "SELECT COUNT(*) FROM user WHERE created_at IS NULL"
            ))
            null_count = result.scalar()
            
            if null_count > 0:
                import time
                timestamp = int(time.time())
                conn.execute(text(
                    f"UPDATE user SET created_at = {timestamp} WHERE created_at IS NULL"
                ))
                conn.commit()
                print(f"✓ 设置 {null_count} 条记录的 created_at 值")
        except Exception as e:
            print(f"✗ 设置默认值失败: {e}")


def create_rbac_tables():
    """创建RBAC相关表"""
    print("\n" + "=" * 50)
    print("步骤 2: 创建RBAC表")
    print("=" * 50)
    
    from app.db.base_class import Base
    
    # 只创建新的RBAC表
    tables_to_create = [Role.__table__, Permission.__table__, UserRole.__table__, RolePermission.__table__]
    
    for table in tables_to_create:
        try:
            # 检查表是否存在
            with engine.connect() as conn:
                result = conn.execute(text(
                    f"SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name='{table.name}')"
                ))
                exists = result.scalar()
                
                if not exists:
                    table.create(engine, checkfirst=True)
                    print(f"✓ 创建表: {table.name}")
                else:
                    print(f"  表已存在: {table.name}")
        except Exception as e:
            print(f"✗ 创建表失败 {table.name}: {e}")


def init_default_data():
    """初始化默认角色和权限数据"""
    print("\n" + "=" * 50)
    print("步骤 3: 初始化默认数据")
    print("=" * 50)
    
    from app.db.session import SessionLocal
    from app.models.rbac import User
    
    db = SessionLocal()
    
    try:
        # 检查是否已有数据
        existing_roles = db.query(Role).count()
        if existing_roles > 0:
            print(f"  角色数据已存在 ({existing_roles} 条)，跳过初始化")
            return
        
        # 创建权限
        print("创建默认权限...")
        permissions_data = [
            # 用户管理权限
            {"name": "查看用户列表", "code": "user:read:list", "module": "user", "action": "read", "is_system": True},
            {"name": "查看用户详情", "code": "user:read:detail", "module": "user", "action": "read", "is_system": True},
            {"name": "创建用户", "code": "user:create", "module": "user", "action": "create", "is_system": True},
            {"name": "更新用户", "code": "user:update", "module": "user", "action": "update", "is_system": True},
            {"name": "删除用户", "code": "user:delete", "module": "user", "action": "delete", "is_system": True},
            {"name": "分配用户角色", "code": "user:assign:roles", "module": "user", "action": "update", "is_system": True},
            {"name": "移除用户角色", "code": "user:remove:roles", "module": "user", "action": "update", "is_system": True},
            {"name": "查看用户角色", "code": "user:read:roles", "module": "user", "action": "read", "is_system": True},
            {"name": "查看用户权限", "code": "user:read:permissions", "module": "user", "action": "read", "is_system": True},
            
            # 角色管理权限
            {"name": "查看角色列表", "code": "role:read:list", "module": "role", "action": "read", "is_system": True},
            {"name": "查看角色详情", "code": "role:read:detail", "module": "role", "action": "read", "is_system": True},
            {"name": "创建角色", "code": "role:create", "module": "role", "action": "create", "is_system": True},
            {"name": "更新角色", "code": "role:update", "module": "role", "action": "update", "is_system": True},
            {"name": "删除角色", "code": "role:delete", "module": "role", "action": "delete", "is_system": True},
            {"name": "分配角色权限", "code": "role:assign:permissions", "module": "role", "action": "update", "is_system": True},
            {"name": "查看角色权限", "code": "role:read:permissions", "module": "role", "action": "read", "is_system": True},
            {"name": "查看角色用户", "code": "role:read:users", "module": "role", "action": "read", "is_system": True},
            
            # 权限管理权限
            {"name": "查看权限列表", "code": "permission:read:list", "module": "permission", "action": "read", "is_system": True},
            {"name": "查看权限详情", "code": "permission:read:detail", "module": "permission", "action": "read", "is_system": True},
            {"name": "创建权限", "code": "permission:create", "module": "permission", "action": "create", "is_system": True},
            {"name": "更新权限", "code": "permission:update", "module": "permission", "action": "update", "is_system": True},
            {"name": "删除权限", "code": "permission:delete", "module": "permission", "action": "delete", "is_system": True},
            {"name": "查看权限模块", "code": "permission:read:modules", "module": "permission", "action": "read", "is_system": True},
            
            # 市场数据权限
            {"name": "查看市场数据", "code": "market:read", "module": "market", "action": "read", "is_system": True},
            {"name": "管理市场数据", "code": "market:manage", "module": "market", "action": "manage", "is_system": True},
            
            # 策略管理权限
            {"name": "查看策略", "code": "strategy:read", "module": "strategy", "action": "read", "is_system": True},
            {"name": "创建策略", "code": "strategy:create", "module": "strategy", "action": "create", "is_system": True},
            {"name": "更新策略", "code": "strategy:update", "module": "strategy", "action": "update", "is_system": True},
            {"name": "删除策略", "code": "strategy:delete", "module": "strategy", "action": "delete", "is_system": True},
            
            # 调度器权限
            {"name": "查看调度器", "code": "scheduler:read", "module": "scheduler", "action": "read", "is_system": True},
            {"name": "管理调度器", "code": "scheduler:manage", "module": "scheduler", "action": "manage", "is_system": True},
        ]
        
        created_permissions = {}
        for perm_data in permissions_data:
            perm = Permission(**perm_data)
            db.add(perm)
            db.flush()
            created_permissions[perm.code] = perm
        
        print(f"✓ 创建 {len(created_permissions)} 个权限")
        
        # 创建角色
        print("创建默认角色...")
        roles_data = [
            {
                "name": "超级管理员",
                "code": "super_admin",
                "description": "拥有系统所有权限",
                "is_default": False,
                "is_system": True
            },
            {
                "name": "管理员",
                "code": "admin",
                "description": "拥有除超级管理员外的所有权限",
                "is_default": False,
                "is_system": True
            },
            {
                "name": "普通用户",
                "code": "user",
                "description": "基本用户权限，只能查看数据",
                "is_default": True,
                "is_system": True
            },
            {
                "name": "策略分析师",
                "code": "analyst",
                "description": "策略分析相关权限",
                "is_default": False,
                "is_system": True
            },
        ]
        
        created_roles = {}
        for role_data in roles_data:
            role = Role(**role_data)
            db.add(role)
            db.flush()
            created_roles[role.code] = role
        
        print(f"✓ 创建 {len(created_roles)} 个角色")
        
        # 分配权限
        print("分配角色权限...")
        
        # 管理员权限
        admin_permissions = [
            "user:read:list", "user:read:detail", "user:create", "user:update",
            "role:read:list", "role:read:detail", "role:create", "role:update",
            "permission:read:list", "permission:read:detail",
            "market:read", "market:manage",
            "scheduler:read", "scheduler:manage",
        ]
        
        for perm_code in admin_permissions:
            if perm_code in created_permissions and "admin" in created_roles:
                rp = RolePermission(
                    role_id=created_roles["admin"].id,
                    permission_id=created_permissions[perm_code].id
                )
                db.add(rp)
        
        # 普通用户权限
        user_permissions = ["market:read"]
        for perm_code in user_permissions:
            if perm_code in created_permissions and "user" in created_roles:
                rp = RolePermission(
                    role_id=created_roles["user"].id,
                    permission_id=created_permissions[perm_code].id
                )
                db.add(rp)
        
        # 分析师权限
        analyst_permissions = ["strategy:read", "strategy:create", "strategy:update", "market:read"]
        for perm_code in analyst_permissions:
            if perm_code in created_permissions and "analyst" in created_roles:
                rp = RolePermission(
                    role_id=created_roles["analyst"].id,
                    permission_id=created_permissions[perm_code].id
                )
                db.add(rp)
        
        print(f"✓ 分配角色权限")
        
        # 为现有用户分配默认角色
        print("为现有用户分配默认角色...")
        users = db.query(User).filter(User.is_superuser == False).all()
        default_role = created_roles.get("user")
        
        if default_role:
            assigned_count = 0
            for user in users:
                # 检查用户是否已有角色
                existing_ur = db.query(UserRole).filter(UserRole.user_id == user.id).first()
                if not existing_ur:
                    ur = UserRole(user_id=user.id, role_id=default_role.id)
                    db.add(ur)
                    assigned_count += 1
            
            print(f"✓ 为 {assigned_count} 个现有用户分配默认角色")
        
        # 为超级管理员用户添加角色
        superusers = db.query(User).filter(User.is_superuser == True).all()
        super_admin_role = created_roles.get("super_admin")
        
        if super_admin_role:
            for user in superusers:
                existing_ur = db.query(UserRole).filter(UserRole.user_id == user.id).first()
                if not existing_ur:
                    ur = UserRole(user_id=user.id, role_id=super_admin_role.id)
                    db.add(ur)
            
            print(f"✓ 为超级管理员用户分配角色")
        
        db.commit()
        print("✓ 默认数据初始化完成")
        
    except Exception as e:
        print(f"✗ 初始化默认数据失败: {e}")
        db.rollback()
        raise
    finally:
        db.close()


def main():
    """主函数"""
    print("=" * 50)
    print("RBAC数据库迁移工具")
    print("=" * 50)
    print("警告: 此脚本将更新现有数据库，不会删除现有数据")
    print()
    
    try:
        # 步骤1: 迁移User表
        migrate_user_table()
        
        # 步骤2: 创建RBAC表
        create_rbac_tables()
        
        # 步骤3: 初始化默认数据
        init_default_data()
        
        print("\n" + "=" * 50)
        print("✓ 数据库迁移完成！")
        print("=" * 50)
        print("\n可以重启后端服务了")
        
    except Exception as e:
        print("\n" + "=" * 50)
        print("x 迁移失败")
        print("=" * 50)
        print(f"错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
