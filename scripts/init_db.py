import sys
import os
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

# 将 backend 目录加入 python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import settings

def create_database():
    """
    连接到默认 postgres 数据库并创建 steadyalpha 数据库
    """
    try:
        # 1. 连接到默认数据库 'postgres'
        print(f"Connecting to PostgreSQL server at {settings.POSTGRES_SERVER}...")
        # 解析 host:port
        host_port = settings.POSTGRES_SERVER.split(":")
        host = host_port[0]
        port = host_port[1] if len(host_port) > 1 else "5432"
        
        conn = psycopg2.connect(
            user=settings.POSTGRES_USER,
            password=settings.POSTGRES_PASSWORD,
            host=host,
            port=port,
            database="postgres" # 连接默认库
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        # 2. 检查数据库是否存在
        db_name = settings.POSTGRES_DB
        cursor.execute(f"SELECT 1 FROM pg_catalog.pg_database WHERE datname = '{db_name}'")
        exists = cursor.fetchone()
        
        if not exists:
            print(f"Database '{db_name}' does not exist. Creating...")
            cursor.execute(f"CREATE DATABASE {db_name}")
            print(f"Database '{db_name}' created successfully!")
        else:
            print(f"Database '{db_name}' already exists.")
            
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"Error creating database: {e}")
        sys.exit(1)

def init_tables(reset=False):
    """
    初始化表结构
    """
    from app.db.session import engine
    from app.db.base import Base  # 从 base.py 导入，包含所有模型的 Base

    if reset:
        print("Dropping all tables...")
        Base.metadata.drop_all(bind=engine)
        print("Tables dropped successfully!")

    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully!")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="Reset database tables")
    args = parser.parse_args()

    create_database()
    init_tables(reset=args.reset)

    # 初始化 RBAC 数据（权限、角色、角色权限、管理员用户）
    print("\n" + "=" * 50)
    print("开始初始化RBAC数据")
    print("=" * 50)
    from scripts.init_rbac import main as init_rbac_main
    init_rbac_main()
