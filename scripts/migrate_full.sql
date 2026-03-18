-- ============================================================
-- SteadyAlpha 全量数据库建表脚本
-- 包含所有业务表和RBAC表
-- ============================================================

-- User表（用户）
CREATE TABLE IF NOT EXISTS "user" (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    is_superuser BOOLEAN DEFAULT FALSE,
    full_name VARCHAR(100),
    phone VARCHAR(20),
    avatar VARCHAR(255),
    created_at INTEGER,
    updated_at INTEGER,
    last_login INTEGER
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_user_username ON "user"(username);
CREATE INDEX IF NOT EXISTS idx_user_email ON "user"(email);

-- 初始化管理员用户 (admin/123456)
-- 密码哈希: $2b$12$Si1uic0boQyEc5HdMWuUEeu1m9kiTAkSXotPSI2CACwOCv9pvEKMe
INSERT INTO "user" (username, email, hashed_password, is_active, is_superuser, full_name, created_at)
SELECT 'admin', 'admin@steadyalpha.com', '$2b$12$Si1uic0boQyEc5HdMWuUEeu1m9kiTAkSXotPSI2CACwOCv9pvEKMe', TRUE, TRUE, '系统管理员', EXTRACT(EPOCH FROM NOW())::integer
WHERE NOT EXISTS (SELECT 1 FROM "user" WHERE username = 'admin');



-- 2. Role表（角色）
CREATE TABLE IF NOT EXISTS "role" (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    code VARCHAR(50) NOT NULL UNIQUE,
    description TEXT,
    is_default BOOLEAN DEFAULT FALSE,
    is_system BOOLEAN DEFAULT FALSE,
    created_at INTEGER,
    updated_at INTEGER
);

-- ============================================================
-- 初始化角色数据
-- ============================================================
INSERT INTO "role" (name, code, description, is_default, is_system, created_at)
SELECT '超级管理员', 'super_admin', '拥有系统所有权限', FALSE, TRUE, EXTRACT(EPOCH FROM NOW())::integer
WHERE NOT EXISTS (SELECT 1 FROM "role" WHERE code = 'super_admin');

INSERT INTO "role" (name, code, description, is_default, is_system, created_at)
SELECT '管理员', 'admin', '拥有除超级管理员外的所有权限', FALSE, TRUE, EXTRACT(EPOCH FROM NOW())::integer
WHERE NOT EXISTS (SELECT 1 FROM "role" WHERE code = 'admin');

INSERT INTO "role" (name, code, description, is_default, is_system, created_at)
SELECT '普通用户', 'user', '基本用户权限，只能查看数据', TRUE, TRUE, EXTRACT(EPOCH FROM NOW())::integer
WHERE NOT EXISTS (SELECT 1 FROM "role" WHERE code = 'user');

INSERT INTO "role" (name, code, description, is_default, is_system, created_at)
SELECT '策略分析师', 'analyst', '策略分析相关权限', FALSE, TRUE, EXTRACT(EPOCH FROM NOW())::integer
WHERE NOT EXISTS (SELECT 1 FROM "role" WHERE code = 'analyst');

-- 3. Permission表（权限）
CREATE TABLE IF NOT EXISTS "permission" (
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

-- ============================================================
-- 初始化权限数据
-- ============================================================
-- 用户管理权限
INSERT INTO "permission" (name, code, module, action, is_system, created_at) VALUES
('查看用户列表', 'user:read:list', 'user', 'read', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('查看用户详情', 'user:read:detail', 'user', 'read', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('创建用户', 'user:create', 'user', 'create', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('更新用户', 'user:update', 'user', 'update', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('删除用户', 'user:delete', 'user', 'delete', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('分配用户角色', 'user:assign:roles', 'user', 'update', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('移除用户角色', 'user:remove:roles', 'user', 'update', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('查看用户角色', 'user:read:roles', 'user', 'read', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('查看用户权限', 'user:read:permissions', 'user', 'read', TRUE, EXTRACT(EPOCH FROM NOW())::integer)
ON CONFLICT (code) DO NOTHING;

-- 角色管理权限
INSERT INTO "permission" (name, code, module, action, is_system, created_at) VALUES
('查看角色列表', 'role:read:list', 'role', 'read', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('查看角色详情', 'role:read:detail', 'role', 'read', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('创建角色', 'role:create', 'role', 'create', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('更新角色', 'role:update', 'role', 'update', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('删除角色', 'role:delete', 'role', 'delete', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('分配角色权限', 'role:assign:permissions', 'role', 'update', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('查看角色权限', 'role:read:permissions', 'role', 'read', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('查看角色用户', 'role:read:users', 'role', 'read', TRUE, EXTRACT(EPOCH FROM NOW())::integer)
ON CONFLICT (code) DO NOTHING;

-- 权限管理权限
INSERT INTO "permission" (name, code, module, action, is_system, created_at) VALUES
('查看权限列表', 'permission:read:list', 'permission', 'read', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('查看权限详情', 'permission:read:detail', 'permission', 'read', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('创建权限', 'permission:create', 'permission', 'create', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('更新权限', 'permission:update', 'permission', 'update', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('删除权限', 'permission:delete', 'permission', 'delete', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('查看权限模块', 'permission:read:modules', 'permission', 'read', TRUE, EXTRACT(EPOCH FROM NOW())::integer)
ON CONFLICT (code) DO NOTHING;

-- 市场数据权限
INSERT INTO "permission" (name, code, module, action, is_system, created_at) VALUES
('查看市场数据', 'market:read', 'market', 'read', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('管理市场数据', 'market:manage', 'market', 'manage', TRUE, EXTRACT(EPOCH FROM NOW())::integer)
ON CONFLICT (code) DO NOTHING;

-- 策略管理权限
INSERT INTO "permission" (name, code, module, action, is_system, created_at) VALUES
('查看策略', 'strategy:read', 'strategy', 'read', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('创建策略', 'strategy:create', 'strategy', 'create', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('更新策略', 'strategy:update', 'strategy', 'update', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('删除策略', 'strategy:delete', 'strategy', 'delete', TRUE, EXTRACT(EPOCH FROM NOW())::integer)
ON CONFLICT (code) DO NOTHING;

-- 调度器权限
INSERT INTO "permission" (name, code, module, action, is_system, created_at) VALUES
('查看调度器', 'scheduler:read', 'scheduler', 'read', TRUE, EXTRACT(EPOCH FROM NOW())::integer),
('管理调度器', 'scheduler:manage', 'scheduler', 'manage', TRUE, EXTRACT(EPOCH FROM NOW())::integer)
ON CONFLICT (code) DO NOTHING;

-- 4. UserRole表（用户-角色关联）
CREATE TABLE IF NOT EXISTS "user_role" (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES "user"(id) ON DELETE CASCADE,
    role_id INTEGER NOT NULL REFERENCES "role"(id) ON DELETE CASCADE,
    created_at INTEGER,
    UNIQUE(user_id, role_id)
);

-- 5. RolePermission表（角色-权限关联）
CREATE TABLE IF NOT EXISTS "role_permission" (
    id SERIAL PRIMARY KEY,
    role_id INTEGER NOT NULL REFERENCES "role"(id) ON DELETE CASCADE,
    permission_id INTEGER NOT NULL REFERENCES "permission"(id) ON DELETE CASCADE,
    created_at INTEGER,
    UNIQUE(role_id, permission_id)
);

-- ============================================================
-- 初始化角色权限关联
-- ============================================================
-- 管理员角色权限
INSERT INTO "role_permission" (role_id, permission_id, created_at)
SELECT r.id, p.id, EXTRACT(EPOCH FROM NOW())::integer
FROM "role" r, "permission" p
WHERE r.code = 'admin' AND p.code IN (
    'user:read:list', 'user:read:detail', 'user:create', 'user:update',
    'role:read:list', 'role:read:detail', 'role:create', 'role:update',
    'permission:read:list', 'permission:read:detail',
    'market:read', 'market:manage',
    'scheduler:read', 'scheduler:manage'
)
ON CONFLICT DO NOTHING;

-- 普通用户角色权限
INSERT INTO "role_permission" (role_id, permission_id, created_at)
SELECT r.id, p.id, EXTRACT(EPOCH FROM NOW())::integer
FROM "role" r, "permission" p
WHERE r.code = 'user' AND p.code = 'market:read'
ON CONFLICT DO NOTHING;

-- 策略分析师角色权限
INSERT INTO "role_permission" (role_id, permission_id, created_at)
SELECT r.id, p.id, EXTRACT(EPOCH FROM NOW())::integer
FROM "role" r, "permission" p
WHERE r.code = 'analyst' AND p.code IN (
    'strategy:read', 'strategy:create', 'strategy:update',
    'market:read'
)
ON CONFLICT DO NOTHING;

-- ============================================================
-- 初始化用户角色关联（给admin用户分配超级管理员角色）
-- ============================================================
INSERT INTO "user_role" (user_id, role_id, created_at)
SELECT u.id, r.id, EXTRACT(EPOCH FROM NOW())::integer
FROM "user" u, "role" r
WHERE u.username = 'admin' AND r.code = 'super_admin'
ON CONFLICT DO NOTHING;


-- 6. BondBasic表（可转债基础信息）
CREATE TABLE IF NOT EXISTS "bond_basic" (
    code VARCHAR PRIMARY KEY,
    name VARCHAR,
    stock_code VARCHAR,
    stock_name VARCHAR,
    
    -- 发行信息
    issue_date DATE,
    maturity_date DATE,
    issue_amount DOUBLE PRECISION,
    rating VARCHAR,
    
    -- 核心条款
    convert_price DOUBLE PRECISION,
    force_redeem_price DOUBLE PRECISION,
    put_back_price DOUBLE PRECISION,
    
    -- 扩展字段
    year_left DOUBLE PRECISION,
    market_cd VARCHAR
);

-- 7. BondDaily表（可转债日线行情）
CREATE TABLE IF NOT EXISTS "bond_daily" (
    id SERIAL PRIMARY KEY,
    date DATE NOT NULL,
    code VARCHAR NOT NULL REFERENCES "bond_basic"(code),
    
    -- 基础行情
    open DOUBLE PRECISION,
    high DOUBLE PRECISION,
    low DOUBLE PRECISION,
    close DOUBLE PRECISION,
    increase_rt DOUBLE PRECISION,
    volume DOUBLE PRECISION,
    amount DOUBLE PRECISION,
    turnover_rt DOUBLE PRECISION,
    
    -- 正股相关
    sprice DOUBLE PRECISION,
    sincrease_rt DOUBLE PRECISION,
    pb DOUBLE PRECISION,
    
    -- 核心衍生指标
    convert_value DOUBLE PRECISION,
    premium_rate DOUBLE PRECISION,
    double_low DOUBLE PRECISION,
    ytm DOUBLE PRECISION,
    curr_iss_amt DOUBLE PRECISION,
    
    -- 状态标记
    redeem_icon VARCHAR
);

-- 联合索引：同一天同一只转债只能有一条记录
CREATE UNIQUE INDEX IF NOT EXISTS idx_date_code ON "bond_daily"(date, code);


-- 8. SchedulerConfig表（定时任务配置）
CREATE TABLE IF NOT EXISTS "scheduler_config" (
    id SERIAL PRIMARY KEY,
    
    -- 任务基本信息
    name VARCHAR(100) NOT NULL,
    description VARCHAR(500),
    
    -- 任务类型
    job_type VARCHAR(20) NOT NULL DEFAULT 'fetch_jsl_bond',
    
    -- 任务参数（JSON格式）
    job_params VARCHAR(1000),
    
    -- 触发器配置
    trigger_type VARCHAR(20) NOT NULL DEFAULT 'cron',
    cron_expression VARCHAR(50),
    
    -- 执行时间
    exec_hour INTEGER,
    exec_minute INTEGER,
    
    -- 目标日期类型
    target_date VARCHAR(20) NOT NULL DEFAULT 'trading_day',
    
    -- 状态
    enabled BOOLEAN DEFAULT TRUE,
    
    -- 最后执行时间
    last_executed_at VARCHAR(50),
    last_status VARCHAR(20)
);


-- ============================================================
-- 索引创建
-- ============================================================

-- user表索引
CREATE INDEX IF NOT EXISTS idx_user_username ON "user"(username);
CREATE INDEX IF NOT EXISTS idx_user_email ON "user"(email);

-- role表索引
CREATE INDEX IF NOT EXISTS idx_role_code ON "role"(code);

-- permission表索引
CREATE INDEX IF NOT EXISTS idx_permission_code ON "permission"(code);
CREATE INDEX IF NOT EXISTS idx_permission_module ON "permission"(module);

-- bond_basic表索引
CREATE INDEX IF NOT EXISTS idx_bond_basic_name ON "bond_basic"(name);
CREATE INDEX IF NOT EXISTS idx_bond_basic_stock_code ON "bond_basic"(stock_code);

-- bond_daily表索引
CREATE INDEX IF NOT EXISTS idx_bond_daily_date ON "bond_daily"(date);
CREATE INDEX IF NOT EXISTS idx_bond_daily_code ON "bond_daily"(code);

-- scheduler_config表索引
CREATE INDEX IF NOT EXISTS idx_scheduler_config_enabled ON "scheduler_config"(enabled);
CREATE INDEX IF NOT EXISTS idx_scheduler_config_job_type ON "scheduler_config"(job_type);
