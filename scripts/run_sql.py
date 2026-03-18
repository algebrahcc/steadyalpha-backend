#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
执行SQL文件来创建RBAC表
"""
import sys
import os

# 将 backend 目录加入 python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.session import engine
from sqlalchemy import text

def run_sql_file(filepath):
    """执行SQL文件"""
    print(f"执行SQL文件: {filepath}")
    
    if not os.path.exists(filepath):
        print(f"错误: 文件不存在 {filepath}")
        return False
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # 按分号分割SQL语句
        sql_statements = sql_content.split(';')
        
        with engine.connect() as conn:
            for i, sql in enumerate(sql_statements):
                sql = sql.strip()
                if not sql:
                    continue
                
                print(f"执行SQL语句 {i+1}...")
                try:
                    conn.execute(text(sql))
                    conn.commit()
                    print(f"  SQL语句 {i+1} 执行成功")
                except Exception as e:
                    print(f"  SQL语句 {i+1} 执行失败: {e}")
                    conn.rollback()
        
        print("\nSQL文件执行完成")
        return True
        
    except Exception as e:
        print(f"执行SQL文件失败: {e}")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("执行SQL脚本创建数据库表")
    print("=" * 60)
    
    sql_file = "scripts/manual_sql.sql"
    
    if run_sql_file(sql_file):
        print("\n" + "=" * 60)
        print("数据库表创建成功!")
        print("=" * 60)
        print("\n可以重启后端服务了")
        return True
    else:
        print("\n" + "=" * 60)
        print("数据库表创建失败!")
        print("=" * 60)
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)