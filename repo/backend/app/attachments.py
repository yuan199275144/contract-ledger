"""附件存储名与用户可见文件名分开保存。"""
from pathlib import PureWindowsPath

from .database import UPLOAD_DIR


def attachment_file(key):
    # 旧版手工保存的引用可能带有旧安装目录，恢复时只认上传目录中的文件。
    basename = PureWindowsPath(key).name
    candidate = (UPLOAD_DIR / basename).resolve()
    if not basename or candidate.parent != UPLOAD_DIR.resolve() or not candidate.is_file():
        raise FileNotFoundError(f'附件文件缺失: {basename}')
    return candidate
