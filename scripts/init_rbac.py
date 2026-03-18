"""
初始化RBAC（基于角色的访问控制）数据
创建默认角色和权限
"""
import sys
import io
# 设置标准输出编码为 UTF-8，解决 Windows 控制台编码问题
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from app.db.session import SessionLocal
from app.models.rbac import Role, Permission, RolePermission
from app.core.security import get_password_hash
from app.models.rbac import User

# 定义符号常量，避免 Unicode 编码问题
CHECK_MARK = "[OK]"
CROSS_MARK = "[FAIL]"


def init_permissions(db):
    """初始化系统权限"""
    print("正在初始化权限...")
    
    # 定义系统权限列表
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
    
    created_count = 0
    for perm_data in permissions_data:
        existing = db.query(Permission).filter(Permission.code == perm_data["code"]).first()
        if not existing:
            perm = Permission(**perm_data)
            db.add(perm)
            created_count += 1
    
    db.commit()
    print(f"[OK] 权限初始化完成，共创建 {created_count} 个权限")


def init_roles(db):
    """初始化系统角色"""
    print("正在初始化角色...")
    
    # 定义系统角色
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
    
    created_count = 0
    for role_data in roles_data:
        existing = db.query(Role).filter(Role.code == role_data["code"]).first()
        if not existing:
            role = Role(**role_data)
            db.add(role)
            created_count += 1
    
    db.commit()
    print(f"[OK] 角色初始化完成，共创建 {created_count} 个角色")


def assign_role_permissions(db):
    """为角色分配权限"""
    print("正在分配角色权限...")
    
    # 获取所有角色
    super_admin = db.query(Role).filter(Role.code == "super_admin").first()
    admin = db.query(Role).filter(Role.code == "admin").first()
    user = db.query(Role).filter(Role.code == "user").first()
    analyst = db.query(Role).filter(Role.code == "analyst").first()
    
    if not all([super_admin, admin, user, analyst]):
        print("[FAIL] 角色未完全初始化，跳过权限分配")
        return
    
    # 清除现有权限关联
    db.query(RolePermission).delete()
    db.commit()
    
    # 超级管理员拥有所有权限（已在代码中处理，不需要分配具体权限）
    
    # 管理员权限：用户管理、角色管理、权限管理、市场数据、调度器
    admin_permissions = [
        "user:read:list", "user:read:detail", "user:create", "user:update",
        "role:read:list", "role:read:detail", "role:create", "role:update",
        "permission:read:list", "permission:read:detail",
        "market:read", "market:manage",
        "scheduler:read", "scheduler:manage",
    ]
    
    # 普通用户权限：只能查看
    user_permissions = [
        "market:read",
    ]
    
    # 策略分析师权限：策略相关和市场查看
    analyst_permissions = [
        "strategy:read", "strategy:create", "strategy:update",
        "market:read",
    ]
    
    # 为管理员分配权限
    for perm_code in admin_permissions:
        perm = db.query(Permission).filter(Permission.code == perm_code).first()
        if perm and admin:
            rp = RolePermission(role_id=admin.id, permission_id=perm.id)
            db.add(rp)
    
    # 为普通用户分配权限
    for perm_code in user_permissions:
        perm = db.query(Permission).filter(Permission.code == perm_code).first()
        if perm and user:
            rp = RolePermission(role_id=user.id, permission_id=perm.id)
            db.add(rp)
    
    # 为分析师分配权限
    for perm_code in analyst_permissions:
        perm = db.query(Permission).filter(Permission.code == perm_code).first()
        if perm and analyst:
            rp = RolePermission(role_id=analyst.id, permission_id=perm.id)
            db.add(rp)
    
    db.commit()
    print("[OK] 角色权限分配完成")


def create_admin_user(db):
    """创建管理员用户"""
    print("正在创建管理员用户...")
    
    username = "admin"
    password = "123456"
    
    existing = db.query(User).filter(User.username == username).first()
    if existing:
        print(f"[OK] 管理员用户 {username} 已存在")
        return
    
    admin_user = User(
        username=username,
        email="admin@steadyalpha.com",
        hashed_password=get_password_hash(password),
        is_superuser=True,
        is_active=True,
        full_name="系统管理员"
    )
    
    db.add(admin_user)
    db.commit()
    
    print(f"[OK] 管理员用户创建成功")
    print(f"  用户名: {username}")
    print(f"  密码: {password}")
    print(f"  请及时修改默认密码！")


def main():
    """主函数"""
    print("=" * 50)
    print("开始初始化RBAC数据")
    print("=" * 50)
    
    db = SessionLocal()
    
    try:
        init_permissions(db)
        init_roles(db)
        assign_role_permissions(db)
        create_admin_user(db)
        
        print("=" * 50)
        print("RBAC初始化完成！")
        print("=" * 50)
        
    except Exception as e:
        print(f"[FAIL] 初始化失败: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    main()
