#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
检查数据库表是否存在
"""
import sys
import os

# 将 backend 目录加入 python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.session import engine
from sqlalchemy import text

def main():
    print("检查数据库表...")
    
    tables_to_check = ['role', 'permission', 'user_role', 'role_permission', 'user']
    
    try:
        with engine.connect() as conn:
            for table in tables_to_check:
                result = conn.execute(text(
                    f"SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name='{table}')"
                ))
                exists = result.scalar()
                print(f"表 {table}: {'存在' if exists else '不存在'}")
                
                # 如果表存在，显示列信息
                if exists:
                    result = conn.execute(text(
                        f"SELECT column_name, data_type FROM information_schema.columns "
                        f"WHERE table_name='{table}' ORDER BY ordinal_position"
                    ))
                    columns = result.fetchall()
                    for col in columns:
                        print(f"  列: {col[0]} ({col[1]})")
        
        print("\n检查完成")
        return True
        
    except Exception as e:
        print(f"检查失败: {e}")
        return False

if __name__ == "__main__":
    main()