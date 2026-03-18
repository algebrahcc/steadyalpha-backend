-- 手动执行SQL来创建RBAC表
-- 1. 为user表添加新列（如果不存在）

DO $$
BEGIN
    -- 检查并添加新列
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                  WHERE table_name='user' AND column_name='full_name') THEN
        ALTER TABLE user ADD COLUMN full_name VARCHAR(100);
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                  WHERE table_name='user' AND column_name='phone') THEN
        ALTER TABLE user ADD COLUMN phone VARCHAR(20);
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                  WHERE table_name='user' AND column_name='avatar') THEN
        ALTER TABLE user ADD COLUMN avatar VARCHAR(255);
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                  WHERE table_name='user' AND column_name='created_at') THEN
        ALTER TABLE user ADD COLUMN created_at INTEGER;
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                  WHERE table_name='user' AND column_name='updated_at') THEN
        ALTER TABLE user ADD COLUMN updated_at INTEGER;
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                  WHERE table_name='user' AND column_name='last_login') THEN
        ALTER TABLE user ADD COLUMN last_login INTEGER;
    END IF;
END$$;

-- 设置created_at默认值
UPDATE user SET created_at = EXTRACT(EPOCH FROM NOW())::integer 
WHERE created_at IS NULL;

-- 2. 创建Role表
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

-- 3. 创建Permission表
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

-- 4. 创建UserRole表 (用户-角色关联)
CREATE TABLE IF NOT EXISTS user_role (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    role_id INTEGER NOT NULL REFERENCES role(id) ON DELETE CASCADE,
    created_at INTEGER,
    UNIQUE(user_id, role_id)
);

-- 5. 创建RolePermission表 (角色-权限关联)
CREATE TABLE IF NOT EXISTS role_permission (
    id SERIAL PRIMARY KEY,
    role_id INTEGER NOT NULL REFERENCES role(id) ON DELETE CASCADE,
    permission_id INTEGER NOT NULL REFERENCES permission(id) ON DELETE CASCADE,
    created_at INTEGER,
    UNIQUE(role_id, permission_id)
);