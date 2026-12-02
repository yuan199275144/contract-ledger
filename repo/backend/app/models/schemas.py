"""
Pydantic 数据模型定义
"""
from pydantic import BaseModel, Field
from typing import Annotated, Optional, List, Any
from datetime import date, datetime
from enum import Enum

# 枚举类型
class ContractStatus(str, Enum):
    active = 'active'  # 生效中
    expired = 'expired'  # 已到期
    terminated = 'terminated'  # 已终止
    archived = 'archived'  # 已归档
    pending = 'pending'  # 待审核

# 基础响应模型
class BaseResponse(BaseModel):
    code: int = 200
    message: str = 'success'
    data: Optional[Any] = None

class PaginatedResponse(BaseModel):
    code: int = 200
    message: str = 'success'
    data: List[Any] = []
    total: int = 0
    page: int = 1
    page_size: int = 10

# 用户相关模型
class UserLogin(BaseModel):
    username: str
    password: str

class UserCreate(BaseModel):
    username: str
    password: str
    real_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    role_id: int

class UserUpdate(BaseModel):
    real_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    role_id: Optional[int] = None
    status: Optional[int] = None

class UserResponse(BaseModel):
    id: int
    username: str
    real_name: str
    email: Optional[str]
    phone: Optional[str]
    role_id: int
    role_name: Optional[str] = None
    status: int
    created_at: str

class PasswordChange(BaseModel):
    old_password: str
    new_password: str

# 角色相关模型
class RoleCreate(BaseModel):
    name: str
    code: str
    description: Optional[str] = None
    permissions: Optional[str] = None

class RoleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    permissions: Optional[str] = None

# 合同分类模型
class CategoryCreate(BaseModel):
    name: str
    code: Optional[str] = None
    description: Optional[str] = None
    sort_order: Optional[int] = 0

class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None
    sort_order: Optional[int] = None
    status: Optional[int] = None

# 合作方模型
class PartnerCreate(BaseModel):
    name: str
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    industry: Optional[str] = None
    address: Optional[str] = None

class PartnerUpdate(BaseModel):
    name: Optional[str] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    industry: Optional[str] = None
    address: Optional[str] = None
    status: Optional[int] = None

# 合同模型
class ContractExportSelection(BaseModel):
    ids: List[Annotated[int, Field(strict=True, gt=0, le=2**63 - 1)]] = Field(min_length=1)


class OriginalAdditions(BaseModel):
    model_config = {'extra': 'forbid'}
    electronic: List[str] = Field(default_factory=list)
    scan: List[str] = Field(default_factory=list)

class ContractAttachments(BaseModel):
    attachment_path: Optional[str] = None
    electronic_attachment_path: Optional[str] = None
    scan_attachment_path: Optional[str] = None
    original_additions: OriginalAdditions = Field(default_factory=OriginalAdditions)
    original_removals: List[str] = Field(default_factory=list)

class ContractCreate(ContractAttachments):
    contract_no: str
    name: str
    category_id: int
    partner_id: Optional[int] = None
    partner_name: Optional[str] = None
    amount: Optional[float] = 0
    sign_date: Optional[str] = None
    expire_date: Optional[str] = None
    description: Optional[str] = None

class ContractUpdate(ContractAttachments):
    name: Optional[str] = None
    category_id: Optional[int] = None
    partner_id: Optional[int] = None
    partner_name: Optional[str] = None
    amount: Optional[float] = None
    sign_date: Optional[str] = None
    expire_date: Optional[str] = None
    status: Optional[str] = None
    description: Optional[str] = None

# 合同续签模型
class ContractRenewal(BaseModel):
    contract_id: int
    new_expire_date: str
    remarks: Optional[str] = None

# 合同终止模型
class ContractTermination(BaseModel):
    contract_id: int
    termination_date: str
    reason: Optional[str] = None

# 系统设置模型
class SystemSettingUpdate(BaseModel):
    setting_key: str
    setting_value: str

# 统计查询模型
class StatisticsQuery(BaseModel):
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    category_id: Optional[int] = None
    partner_id: Optional[int] = None

# 操作日志模型
class OperationLogCreate(BaseModel):
    module: str
    action: str
    description: str
    ip_address: Optional[str] = None
