"""
统计查询路由模块
"""
from fastapi import APIRouter, Depends
from typing import Optional
from datetime import datetime, timedelta
from fastapi.responses import StreamingResponse
from ..database import get_db_connection, dict_list_from_rows
from ..utils.auth import get_current_user, require_permission

router = APIRouter(prefix='/api/statistics', tags=['统计查询'])

@router.get('/overview')
async def get_statistics_overview(user: dict = Depends(require_permission('statistics:view'))):
    """获取统计概览"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 合同总数
    cursor.execute('SELECT COUNT(*) FROM contract_ledger')
    total_contracts = cursor.fetchone()[0]
    
    # 生效合同数
    cursor.execute("SELECT COUNT(*) FROM contract_ledger WHERE status = 'active'")
    active_contracts = cursor.fetchone()[0]
    
    # 已到期合同数
    cursor.execute("SELECT COUNT(*) FROM contract_ledger WHERE status = 'expired'")
    expired_contracts = cursor.fetchone()[0]
    
    # 即将到期合同数（30天内）
    today = datetime.now().date()
    setting = cursor.execute("SELECT setting_value FROM system_settings WHERE setting_key='warning_days'").fetchone()
    warning_date = today + timedelta(days=int(setting[0]) if setting else 30)
    cursor.execute('''
        SELECT COUNT(*) FROM contract_ledger
        WHERE status = 'active' AND expire_date <= ? AND expire_date >= ?
    ''', (warning_date.isoformat(), today.isoformat()))
    warning_contracts = cursor.fetchone()[0]
    
    # 合同总金额
    cursor.execute('SELECT COALESCE(SUM(amount), 0) FROM contract_ledger')
    total_amount = cursor.fetchone()[0]
    
    # 本月新增合同数
    month_start = today.replace(day=1)
    cursor.execute('''
        SELECT COUNT(*) FROM contract_ledger WHERE created_at >= ?
    ''', (month_start.isoformat(),))
    month_new_contracts = cursor.fetchone()[0]
    
    # 借阅统计
    cursor.execute("SELECT COUNT(*) FROM borrow_requests WHERE status = 'pending'")
    pending_borrows = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM borrow_records WHERE status = 'borrowed'")
    borrowing_count = cursor.fetchone()[0]
    
    conn.close()
    
    return {
        'code': 200,
        'data': {
            'total_contracts': total_contracts,
            'active_contracts': active_contracts,
            'expired_contracts': expired_contracts,
            'warning_contracts': warning_contracts,
            'total_amount': total_amount,
            'month_new_contracts': month_new_contracts,
            'pending_borrows': pending_borrows,
            'borrowing_count': borrowing_count
        }
    }

@router.get('/by-category')
async def get_statistics_by_category(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user: dict = Depends(require_permission('statistics:view'))
):
    """按分类统计"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    where_clauses = []
    params = []
    
    if start_date:
        where_clauses.append('c.sign_date >= ?')
        params.append(start_date)
    if end_date:
        where_clauses.append('c.sign_date <= ?')
        params.append(end_date)
    
    where_sql = ' AND '.join(where_clauses) if where_clauses else '1=1'
    
    cursor.execute(f'''
        SELECT cc.name, cc.id,
               COUNT(c.id) as count,
               COALESCE(SUM(c.amount), 0) as total_amount
        FROM contract_categories cc
        LEFT JOIN contract_ledger c ON cc.id = c.category_id AND {where_sql}
        GROUP BY cc.id, cc.name
        ORDER BY count DESC
    ''', params)
    
    result = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {'code': 200, 'data': result}

@router.get('/by-partner')
async def get_statistics_by_partner(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 10,
    user: dict = Depends(require_permission('statistics:view'))
):
    """按合作方统计"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    where_clauses = []
    params = []
    
    if start_date:
        where_clauses.append('c.sign_date >= ?')
        params.append(start_date)
    if end_date:
        where_clauses.append('c.sign_date <= ?')
        params.append(end_date)
    
    where_sql = ' AND '.join(where_clauses) if where_clauses else '1=1'
    
    cursor.execute(f'''
        SELECT p.name, p.id,
               COUNT(c.id) as count,
               COALESCE(SUM(c.amount), 0) as total_amount
        FROM partners p
        LEFT JOIN contract_ledger c ON p.id = c.partner_id AND {where_sql}
        GROUP BY p.id, p.name
        ORDER BY total_amount DESC
        LIMIT ?
    ''', params + [limit])
    
    result = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {'code': 200, 'data': result}

@router.get('/by-status')
async def get_statistics_by_status(user: dict = Depends(require_permission('statistics:view'))):
    """按状态统计"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT status, COUNT(*) as count, COALESCE(SUM(amount), 0) as total_amount
        FROM contract_ledger
        GROUP BY status
    ''')
    
    result = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {'code': 200, 'data': result}

@router.get('/by-month')
async def get_statistics_by_month(
    year: int = None,
    user: dict = Depends(require_permission('statistics:view'))
):
    """按月份统计"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if not year:
        year = datetime.now().year
    
    cursor.execute('''
        SELECT strftime('%Y-%m', sign_date) as month,
               COUNT(*) as count,
               COALESCE(SUM(amount), 0) as total_amount
        FROM contract_ledger
        WHERE strftime('%Y', sign_date) = ?
        GROUP BY strftime('%Y-%m', sign_date)
        ORDER BY month
    ''', (str(year),))
    
    result = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {'code': 200, 'data': result}

@router.get('/expiry-ranking')
async def get_expiry_ranking(
    limit: int = 10,
    user: dict = Depends(require_permission('statistics:view'))
):
    """到期占比排行"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 按分类统计到期占比
    cursor.execute('''
        SELECT cc.name,
               COUNT(c.id) as total,
               SUM(CASE WHEN c.status = 'expired' THEN 1 ELSE 0 END) as expired_count,
               ROUND(SUM(CASE WHEN c.status = 'expired' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(c.id), 0), 2) as expired_rate
        FROM contract_categories cc
        LEFT JOIN contract_ledger c ON cc.id = c.category_id
        GROUP BY cc.id, cc.name
        HAVING total > 0
        ORDER BY expired_rate DESC
        LIMIT ?
    ''', (limit,))
    
    result = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {'code': 200, 'data': result}

@router.get('/logs')
async def get_contract_logs(
    page: int = 1,
    page_size: int = 20,
    contract_id: Optional[int] = None,
    operation_type: Optional[str] = None,
    user: dict = Depends(require_permission('statistics:view'))
):
    """获取合同流水台账"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    where_clauses = []
    params = []
    
    if contract_id:
        where_clauses.append('cl.contract_id = ?')
        params.append(contract_id)
    if operation_type:
        where_clauses.append('cl.operation_type = ?')
        params.append(operation_type)
    
    where_sql = ' AND '.join(where_clauses) if where_clauses else '1=1'
    
    # 获取总数
    cursor.execute(f'SELECT COUNT(*) FROM contract_logs cl WHERE {where_sql}', params)
    total = cursor.fetchone()[0]
    
    # 获取分页数据
    offset = (page - 1) * page_size
    cursor.execute(f'''
        SELECT cl.*, c.name as contract_name, c.contract_no, u.real_name as operator_name
        FROM contract_logs cl
        LEFT JOIN contract_ledger c ON cl.contract_id = c.id
        LEFT JOIN users u ON cl.operator_id = u.id
        WHERE {where_sql}
        ORDER BY cl.created_at DESC
        LIMIT ? OFFSET ?
    ''', params + [page_size, offset])
    
    logs = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {
        'code': 200,
        'data': logs,
        'total': total,
        'page': page,
        'page_size': page_size
    }

@router.get('/export')
async def export_statistics(
    report_type: str = 'by_category',
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user: dict = Depends(require_permission('statistics:view'))
):
    """导出统计报表"""
    from ..utils.export import export_statistics_to_excel
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if report_type == 'by_category':
        where_clauses = []
        params = []
        
        if start_date:
            where_clauses.append('c.sign_date >= ?')
            params.append(start_date)
        if end_date:
            where_clauses.append('c.sign_date <= ?')
            params.append(end_date)
        
        where_sql = ' AND '.join(where_clauses) if where_clauses else '1=1'
        
        cursor.execute(f'''
            SELECT cc.name, COUNT(c.id) as count, COALESCE(SUM(c.amount), 0) as total_amount
            FROM contract_categories cc
            LEFT JOIN contract_ledger c ON cc.id = c.category_id AND {where_sql}
            GROUP BY cc.id, cc.name
            ORDER BY count DESC
        ''', params)
        
        data = {'by_category': dict_list_from_rows(cursor.fetchall())}
        title = '按分类统计'
    else:
        data = {}
        title = '统计报表'
    
    conn.close()
    
    excel_data = export_statistics_to_excel(data, title)
    
    return StreamingResponse(
        iter([excel_data]),
        media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition': f'attachment; filename=statistics_{datetime.now().strftime("%Y%m%d%H%M%S")}.xlsx'}
    )
