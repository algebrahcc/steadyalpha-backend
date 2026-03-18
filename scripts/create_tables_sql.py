#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
使用SQL直接创建RBAC表
"""
import sys
import os

# 将 backend 目录加入 python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from app.db.session import engine

def create_rbac_tables():
    """使用SQL直接创建RBAC相关表"""
    print("正在使用SQL创建RBAC表...")
    
    create_scripts = [
        # Role表
        """
        CREATE TABLE IF NOT EXISTS role (
            id SERIAL PRIMARY KEY,
            name VARCHAR(50) NOT NULL UNIQUE,
            code VARCHAR(50) NOT NULL UNIQUE,
            description TEXT,
            is_default BOOLEAN DEFAULT FALSE,
            is_system BOOLEAN DEFAULT FALSE,
            created_at INTEGER,
            updated_at INTEGER
        );
        """,
        # Permission表
        """
        CREATE TABLE IF NOT EXISTS permission (
            id SERIAL PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            code VARCHAR(100) NOT NULL UNIQUE,
            module VARCHAR(50),
            action VARCHAR(50),
            description TEXT,
            is_system BOOLEAN DEFAULT FALSE,
            created_at INTEGER,
            updated_at INTEGER
        );
        """,
        # UserRole表 (用户-角色关联)
        """
        CREATE TABLE IF NOT EXISTS user_role (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES user(id) ON DELETE CASCADE,
            role_id INTEGER NOT NULL REFERENCES role(id) ON DELETE CASCADE,
            created_at INTEGER,
            UNIQUE(user_id, role_id)
        );
        """,
        # RolePermission表 (角色-权限关联)
        """
        CREATE TABLE IF NOT EXISTS role_permission (
            id SERIAL PRIMARY KEY,
            role_id INTEGER NOT NULL REFERENCES role(id) ON DELETE CASCADE,
            permission_id INTEGER NOT NULL REFERENCES permission(id) ON DELETE CASCADE,
            created_at INTEGER,
            UNIQUE(role_id, permission_id)
        );
        """
    ]
    
    try:
        with engine.connect() as conn:
            # 检查表是否存在，不存在则创建
            for sql in create_scripts:
                conn.execute(text(sql))
                conn.commit()
                print("表创建成功")
        
        print("\n所有RBAC表已创建完成！")
        return True
        
    except Exception as e:
        print(f"创建表失败: {e}")
        return False

def add_columns_to_user():
    """为user表添加新列"""
    print("正在为user表添加新列...")
    
    columns_sql = [
        # 检查并添加新列
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                          WHERE table_name='user' AND column_name='full_name') THEN
                ALTER TABLE user ADD COLUMN full_name VARCHAR(100);
            END IF;
        END$$;
        """,
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                          WHERE table_name='user' AND column_name='phone') THEN
                ALTER TABLE user ADD COLUMN phone VARCHAR(20);
            END IF;
        END$$;
        """,
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                          WHERE table_name='user' AND column_name='avatar') THEN
                ALTER TABLE user ADD COLUMN avatar VARCHAR(255);
            END IF;
        END$$;
        """,
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                          WHERE table_name='user' AND column_name='created_at') THEN
                ALTER TABLE user ADD COLUMN created_at INTEGER;
            END IF;
        END$$;
        """,
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                          WHERE table_name='user' AND column_name='updated_at') THEN
                ALTER TABLE user ADD COLUMN updated_at INTEGER;
            END IF;
        END$$;
        """,
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                          WHERE table_name='user' AND column_name='last_login') THEN
                ALTER TABLE user ADD COLUMN last_login INTEGER;
            END IF;
        END$$;
        """,
        # 设置created_at默认值
        """
        UPDATE user SET created_at = EXTRACT(EPOCH FROM NOW())::integer 
        WHERE created_at IS NULL;
        """
    ]
    
    try:
        with engine.connect() as conn:
            for sql in columns_sql:
                try:
                    conn.execute(text(sql))
                    conn.commit()
                    print("user表列添加/更新成功")
                except Exception as e:
                    print(f"  警告: {e}")
        
        return True
        
    except Exception as e:
        print(f"添加列失败: {e}")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("数据库迁移工具 (SQL版)")
    print("=" * 60)
    print("使用SQL语句直接创建/更新表结构")
    print()
    
    try:
        # 1. 为user表添加新列
        print("1. 更新user表...")
        if add_columns_to_user():
            print("  user表更新完成")
        else:
            print("  user表更新失败")
            return False
        
        # 2. 创建RBAC表
        print("\n2. 创建RBAC表...")
        if create_rbac_tables():
            print("  RBAC表创建完成")
        else:
            print("  RBAC表创建失败")
            return False
        
        print("\n" + "=" * 60)
        print("数据库迁移完成!")
        print("=" * 60)
        print("\n可以重启后端服务了")
        return True
        
    except Exception as e:
        print("\n" + "=" * 60)
        print("迁移失败!")
        print("=" * 60)
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)