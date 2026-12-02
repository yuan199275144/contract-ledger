"""
Excel导出工具模块
"""
import io
import math
import re
import unicodedata
from datetime import datetime
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill

SELECTED_HEADERS = ('合同名称', '原件文件名', '签约金额（元）', '到期日期', '备注')
SELECTED_WIDTHS = (34, 52, 22, 16, 48)
INVALID_XML_TEXT = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]')


def selected_excel_row(contract, originals):
    filenames = '\n'.join(item['filename'] for group in originals.values() for item in group)
    name, remarks = contract['name'], contract['description']
    for label, text in ((SELECTED_HEADERS[0], name), (SELECTED_HEADERS[1], filenames), (SELECTED_HEADERS[4], remarks)):
        if text and (INVALID_XML_TEXT.search(text) or len(text.encode('utf-16-le')) > 2 * 32767):
            raise ValueError(f'合同 ID {contract["id"]} 的「{label}」含 Excel 无法保存的字符或超过单元格 32767 字符上限')
    amount = contract['amount']
    if amount == '':
        amount = None
    if amount is not None and (not isinstance(amount, (float, int)) or not math.isfinite(amount)):
        raise ValueError(f'合同 ID {contract["id"]} 的签约金额无效，请核对后导出')
    due = contract['expire_date']
    if due:
        try:
            due = datetime.fromisoformat(due).date()
        except (TypeError, ValueError) as exc:
            raise ValueError(f'合同 ID {contract["id"]} 的到期日期无效，请核对后导出') from exc
    return name, filenames or None, amount, due or None, remarks


def wrapped_line_count(text, column_width):
    """Excel column widths use digit widths, so Chinese full-width text needs more room."""
    lines = 0
    for paragraph in text.split('\n'):
        width = sum(2 if unicodedata.east_asian_width(char) in ('W', 'F') else 1
                    for char in paragraph.expandtabs(4) if not unicodedata.combining(char))
        lines += max(1, math.ceil(width / (column_width - 2)))
    return lines


def export_selected_to_excel(rows):
    wb = Workbook(write_only=True)
    ws = wb.create_sheet('选中合同')
    ws.freeze_panes = 'A2'
    for column, width in zip('ABCDE', SELECTED_WIDTHS):
        ws.column_dimensions[column].width = width
    ws.row_dimensions[1].height = 24
    header_font = Font(bold=True, color='FFFFFF')
    header_fill = PatternFill('solid', fgColor='4472C4')
    heading = []
    for label in SELECTED_HEADERS:
        cell = WriteOnlyCell(ws, label)
        cell.font, cell.fill = header_font, header_fill
        heading.append(cell)
    ws.append(heading)

    wrapping = Alignment(vertical='top', wrap_text=True)
    top = Alignment(vertical='top')
    for row_number, values in enumerate(rows, 2):
        cells = []
        lines = 1
        for value, width in zip(values, SELECTED_WIDTHS):
            cell = WriteOnlyCell(ws, value)
            cell.alignment = top
            if isinstance(value, str):
                # Excel must display the source text, including strings beginning with '=' or '#'.
                cell.data_type = 's'
                cell.alignment = wrapping
                lines = max(lines, wrapped_line_count(value, width))
            cells.append(cell)
        cells[2].number_format = '#,##0.00'
        cells[3].number_format = 'yyyy-mm-dd'
        if lines > 1:
            ws.row_dimensions[row_number].height = min(409, 18 * lines)
        ws.append(cells)

    with io.BytesIO() as output:
        wb.save(output)
        return output.getvalue()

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
