"""命令行与 Docker 使用和应用启动相同的数据库初始化过程。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.schema import init_database, init_default_data

if __name__ == '__main__':
    init_database()
    init_default_data()
