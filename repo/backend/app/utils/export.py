"""
Excel导出工具模块
"""
import io
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill

def export_contracts_to_excel(contracts: list) -> bytes:
    """导出合同列表到Excel"""
    wb = Workbook()
    ws = wb.active
    ws.title = '合同列表'
    
    # 设置表头样式
    header_font = Font(bold=True, size=12)
    header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
    header_font_white = Font(bold=True, size=12, color='FFFFFF')
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # 表头
    headers = ['序号', '合同编号', '合同名称', '合同分类', '合作方', '签约金额', '签约日期', '到期日期', '状态', '创建时间']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font_white
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = thin_border
    
    # 数据行
    status_map = {
        'active': '生效中',
        'expired': '已到期',
        'terminated': '已终止',
        'archived': '已归档',
        'pending': '待审核'
    }
    
    for row, contract in enumerate(contracts, 2):
        ws.cell(row=row, column=1, value=row-1).border = thin_border
        ws.cell(row=row, column=2, value=contract.get('contract_no', '')).border = thin_border
        ws.cell(row=row, column=3, value=contract.get('name', '')).border = thin_border
        ws.cell(row=row, column=4, value=contract.get('category_name', '')).border = thin_border
        ws.cell(row=row, column=5, value=contract.get('partner_name', '')).border = thin_border
        ws.cell(row=row, column=6, value=contract.get('amount', 0)).border = thin_border
        ws.cell(row=row, column=7, value=contract.get('sign_date', '')).border = thin_border
        ws.cell(row=row, column=8, value=contract.get('expire_date', '')).border = thin_border
        ws.cell(row=row, column=9, value=status_map.get(contract.get('status', ''), '')).border = thin_border
        ws.cell(row=row, column=10, value=contract.get('created_at', '')).border = thin_border
    
    # 调整列宽
    column_widths = [8, 15, 30, 12, 20, 12, 12, 12, 10, 20]
    for col, width in enumerate(column_widths, 1):
        ws.column_dimensions[chr(64 + col)].width = width
    
    # 保存到字节流
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output.getvalue()

def export_statistics_to_excel(data: dict, title: str) -> bytes:
    """导出统计数据到Excel"""
    wb = Workbook()
    ws = wb.active
    ws.title = title
    
    # 设置样式
    header_font = Font(bold=True, size=12)
    header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
    header_font_white = Font(bold=True, size=12, color='FFFFFF')
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # 根据数据类型生成不同的表格
    if 'by_category' in data:
        headers = ['合同分类', '合同数量', '总金额']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font_white
            cell.fill = header_fill
            cell.border = thin_border
        
        for row, item in enumerate(data['by_category'], 2):
            ws.cell(row=row, column=1, value=item.get('name', '')).border = thin_border
            ws.cell(row=row, column=2, value=item.get('count', 0)).border = thin_border
            ws.cell(row=row, column=3, value=item.get('total_amount', 0)).border = thin_border
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output.getvalue()
