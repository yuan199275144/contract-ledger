"""
数据库初始化脚本
创建所有必要的表结构和初始数据
"""
import hashlib
from .database import BACKUP_DIR, DATA_DIR, DESKTOP_TOKEN, UPLOAD_DIR, get_db_connection

def hash_password(password: str) -> str:
    """密码哈希"""
    return hashlib.sha256(password.encode()).hexdigest()

def init_database():
    """初始化数据库表结构"""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS attachments (
        storage_key TEXT PRIMARY KEY,
        filename TEXT NOT NULL
    )''')
    
    # 创建角色表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS roles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name VARCHAR(50) NOT NULL UNIQUE,
        code VARCHAR(50) NOT NULL UNIQUE,
        description TEXT,
        permissions TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 创建用户表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username VARCHAR(50) NOT NULL UNIQUE,
        password VARCHAR(255) NOT NULL,
        real_name VARCHAR(50) NOT NULL,
        email VARCHAR(100),
        phone VARCHAR(20),
        role_id INTEGER NOT NULL,
        status INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (role_id) REFERENCES roles(id)
    )
    ''')
    
    # 创建合同分类表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS contract_categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name VARCHAR(100) NOT NULL,
        code VARCHAR(50) UNIQUE,
        description TEXT,
        sort_order INTEGER DEFAULT 0,
        status INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 创建合作方表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS partners (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name VARCHAR(200) NOT NULL,
        contact_person VARCHAR(50),
        contact_phone VARCHAR(20),
        contact_email VARCHAR(100),
        industry VARCHAR(100),
        address TEXT,
        status INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 创建合同表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS contracts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        contract_no VARCHAR(50) UNIQUE NOT NULL,
        name VARCHAR(200) NOT NULL,
        category_id INTEGER NOT NULL,
        partner_id INTEGER,
        partner_name VARCHAR(200),
        amount DECIMAL(15,2) DEFAULT 0,
        sign_date DATE,
        expire_date DATE,
        status VARCHAR(20) DEFAULT 'active',
        attachment_path VARCHAR(500),
        description TEXT,
        created_by INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (category_id) REFERENCES contract_categories(id),
        FOREIGN KEY (partner_id) REFERENCES partners(id),
        FOREIGN KEY (created_by) REFERENCES users(id)
    )
    ''')
    
    # 过期与否按查阅当日判断，同时保留用户显式归档、终止等状态。
    cursor.execute('''CREATE VIEW IF NOT EXISTS contract_ledger AS
        SELECT id, contract_no, name, category_id, partner_id, partner_name, amount, sign_date, expire_date,
               CASE WHEN status = 'active' AND date(expire_date) < date('now', 'localtime')
                    THEN 'expired' ELSE status END AS status,
               attachment_path, description, created_by, created_at, updated_at FROM contracts''')

    # 创建借阅申请表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS borrow_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        contract_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        purpose TEXT NOT NULL,
        return_date DATE NOT NULL,
        status VARCHAR(20) DEFAULT 'pending',
        reject_reason TEXT,
        approved_by INTEGER,
        approved_at TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (contract_id) REFERENCES contracts(id),
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (approved_by) REFERENCES users(id)
    )
    ''')
    
    # 创建借阅记录表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS borrow_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        request_id INTEGER NOT NULL,
        contract_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        borrow_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        return_date TIMESTAMP,
        actual_return_date TIMESTAMP,
        status VARCHAR(20) DEFAULT 'borrowed',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (request_id) REFERENCES borrow_requests(id),
        FOREIGN KEY (contract_id) REFERENCES contracts(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    ''')
    
    # 创建合同流水台账表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS contract_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        contract_id INTEGER NOT NULL,
        operation_type VARCHAR(50) NOT NULL,
        operation_desc TEXT,
        old_value TEXT,
        new_value TEXT,
        operator_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (contract_id) REFERENCES contracts(id),
        FOREIGN KEY (operator_id) REFERENCES users(id)
    )
    ''')
    
    # 创建系统设置表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS system_settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        setting_key VARCHAR(100) NOT NULL UNIQUE,
        setting_value TEXT,
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 创建操作日志表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS operation_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        username VARCHAR(50),
        module VARCHAR(50),
        action VARCHAR(100),
        description TEXT,
        ip_address VARCHAR(50),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    ''')
    
    # 创建合同续签记录表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS contract_renewals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        original_contract_id INTEGER NOT NULL,
        new_contract_id INTEGER,
        renewal_date DATE NOT NULL,
        old_expire_date DATE,
        new_expire_date DATE,
        remarks TEXT,
        operator_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (original_contract_id) REFERENCES contracts(id),
        FOREIGN KEY (new_contract_id) REFERENCES contracts(id),
        FOREIGN KEY (operator_id) REFERENCES users(id)
    )
    ''')
    
    # 创建合同终止记录表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS contract_terminations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        contract_id INTEGER NOT NULL,
        termination_date DATE NOT NULL,
        reason TEXT,
        operator_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (contract_id) REFERENCES contracts(id),
        FOREIGN KEY (operator_id) REFERENCES users(id)
    )
    ''')
    
    conn.commit()
    conn.close()
    print("数据库表结构创建完成！")

def init_default_data():
    """初始化默认数据"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 检查是否已有数据
    cursor.execute('BEGIN IMMEDIATE')
    cursor.execute("SELECT COUNT(*) FROM roles")
    if cursor.fetchone()[0] > 0:
        if DESKTOP_TOKEN:
            cursor.execute("""INSERT OR IGNORE INTO users (username, password, real_name, role_id)
                              SELECT 'desktop', '!', '本机用户', id FROM roles WHERE code='super_admin'""")
            conn.commit()
        print("默认数据已存在，跳过初始化")
        conn.close()
        return
    
    # 插入角色数据
    roles_data = [
        ('超级管理员', 'super_admin', '系统最高权限管理员', 'all'),
        ('档案管理员', 'admin', '负责合同档案管理和审批', 'contract:read,contract:write,contract:delete,borrow:approve,partner:manage,category:manage,statistics:view,settings:manage'),
        ('普通员工', 'employee', '普通员工，可申请借阅', 'contract:read,borrow:apply,borrow:view')
    ]
    cursor.executemany(
        "INSERT INTO roles (name, code, description, permissions) VALUES (?, ?, ?, ?)",
        roles_data
    )
    
    # 插入默认管理员用户
    default_password = hash_password('admin123')
    users_data = [
        ('admin', default_password, '系统管理员', 'admin@example.com', '13800138000', 1),
        ('archiver', hash_password('archiver123'), '档案管理员', 'archiver@example.com', '13800138001', 2),
        ('employee', hash_password('emp123'), '普通员工', 'emp@example.com', '13800138002', 3)
    ]
    if DESKTOP_TOKEN:
        cursor.execute("""INSERT INTO users (username, password, real_name, role_id)
                          SELECT 'desktop', '!', '本机用户', id FROM roles WHERE code='super_admin'""")
    else:
        cursor.executemany(
            "INSERT INTO users (username, password, real_name, email, phone, role_id) VALUES (?, ?, ?, ?, ?, ?)",
            users_data
        )
    
    # 插入合同分类数据
    categories_data = [
        ('采购合同', 'CG', '采购相关合同', 1, 1),
        ('销售合同', 'XS', '销售相关合同', 2, 1),
        ('劳务合同', 'LW', '劳务用工合同', 3, 1),
        ('服务协议', 'FW', '服务类协议合同', 4, 1),
        ('租赁合同', 'ZL', '租赁相关合同', 5, 1),
        ('保密协议', 'BM', '保密相关协议', 6, 1)
    ]
    cursor.executemany(
        "INSERT INTO contract_categories (name, code, description, sort_order, status) VALUES (?, ?, ?, ?, ?)",
        categories_data
    )
    
    # 插入合作方示例数据
    partners_data = [
        ('北京科技有限公司', '张三', '13900139000', 'zhangsan@bjtech.com', '信息技术', '北京市朝阳区科技路100号', 1),
        ('上海贸易集团', '李四', '13900139001', 'lisi@shtrade.com', '贸易', '上海市浦东新区商业街50号', 1),
        ('广州制造有限公司', '王五', '13900139002', 'wangwu@gzmfg.com', '制造业', '广州市天河区工业园A区', 1)
    ]
    if not DESKTOP_TOKEN:
        cursor.executemany(
            "INSERT INTO partners (name, contact_person, contact_phone, contact_email, industry, address, status) VALUES (?, ?, ?, ?, ?, ?, ?)",
            partners_data
        )
    
    # 插入系统设置
    settings_data = [
        ('company_name', '企业合同档案管理系统', '公司名称'),
        ('warning_days', '30', '合同到期预警天数'),
        ('max_borrow_days', '30', '最大借阅天数'),
        ('backup_path', str(BACKUP_DIR), '数据备份路径'),
        ('upload_path', str(UPLOAD_DIR), '文件上传路径')
    ]
    cursor.executemany(
        "INSERT INTO system_settings (setting_key, setting_value, description) VALUES (?, ?, ?)",
        settings_data
    )
    
    conn.commit()
    conn.close()
    print("默认数据初始化完成！")

if __name__ == '__main__':
    init_database()
    init_default_data()
