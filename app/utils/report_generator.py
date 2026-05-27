from datetime import datetime
from decimal import Decimal

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from app.services.sales_analytics_service import SalesAnalytics


MONEY_FORMAT = '#,##0.00" ₽"'
PERCENT_FORMAT = '0.00%'

HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill("solid", fgColor="305496")
HEADER_ALIGN = Alignment(horizontal="center", vertical="center")
THIN_BORDER = Border(
    left=Side(style="thin", color="CCCCCC"),
    right=Side(style="thin", color="CCCCCC"),
    top=Side(style="thin", color="CCCCCC"),
    bottom=Side(style="thin", color="CCCCCC"),
)


def _style_header(ws, row_index: int, columns_count: int):
    for col in range(1, columns_count + 1):
        cell = ws.cell(row=row_index, column=col)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = HEADER_ALIGN
        cell.border = THIN_BORDER


def _autosize(ws, widths: list[int]):
    for idx, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = width


def _write_summary(ws, data: SalesAnalytics) -> None:
    ws.title = "Сводка"

    title_cell = ws.cell(row=1, column=1, value=data.title)
    title_cell.font = Font(bold=True, size=14)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=2)

    rows = [
        ("Период", f"{data.date_from.isoformat()} — {data.date_to.isoformat()}"),
        ("Дата генерации", datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")),
        ("Всего заказов", data.total_orders),
        ("Оплаченных заказов", data.paid_orders),
        ("Отменённых заказов", data.cancelled_orders),
        ("Общая выручка", float(data.total_revenue)),
        ("Средний чек", float(data.avg_check)),
        ("Продано товаров (шт.)", data.items_sold),
        ("Самая прибыльная категория", data.top_category),
        ("Самый продаваемый товар", data.top_product),
    ]

    header_row = 3
    ws.cell(row=header_row, column=1, value="Показатель")
    ws.cell(row=header_row, column=2, value="Значение")
    _style_header(ws, header_row, 2)

    money_rows = {"Общая выручка", "Средний чек"}
    for i, (label, value) in enumerate(rows, start=header_row + 1):
        c1 = ws.cell(row=i, column=1, value=label)
        c2 = ws.cell(row=i, column=2, value=value)
        c1.font = Font(bold=True)
        c1.border = THIN_BORDER
        c2.border = THIN_BORDER
        if label in money_rows:
            c2.number_format = MONEY_FORMAT

    _autosize(ws, [34, 30])
    ws.freeze_panes = "A4"


def _write_daily(wb, data: SalesAnalytics) -> None:
    ws = wb.create_sheet("Продажи по дням")
    headers = ["Дата", "Заказов", "Товаров продано", "Выручка", "Средний чек"]
    ws.append(headers)
    _style_header(ws, 1, len(headers))

    for row in data.daily:
        ws.append([
            row.day,
            row.orders_count,
            row.items_count,
            float(row.revenue),
            float(row.avg_check),
        ])

    last_row = ws.max_row
    if last_row > 1:
        for r in range(2, last_row + 1):
            ws.cell(row=r, column=1).number_format = "YYYY-MM-DD"
            ws.cell(row=r, column=4).number_format = MONEY_FORMAT
            ws.cell(row=r, column=5).number_format = MONEY_FORMAT

    _autosize(ws, [14, 12, 18, 18, 18])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(ws.max_row, 1)}"


def _write_categories(wb, data: SalesAnalytics) -> None:
    ws = wb.create_sheet("Категории")
    headers = ["Категория", "Заказов", "Товаров продано", "Выручка", "Доля от выручки"]
    ws.append(headers)
    _style_header(ws, 1, len(headers))

    total = data.total_revenue or Decimal("1")
    for cat in data.categories:
        share = float(cat.revenue / total) if data.total_revenue else 0.0
        ws.append([
            cat.name,
            len(cat.orders),
            cat.items_count,
            float(cat.revenue),
            share,
        ])

    last_row = ws.max_row
    if last_row > 1:
        for r in range(2, last_row + 1):
            ws.cell(row=r, column=4).number_format = MONEY_FORMAT
            ws.cell(row=r, column=5).number_format = PERCENT_FORMAT

    _autosize(ws, [28, 12, 18, 18, 18])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(ws.max_row, 1)}"


def _write_top_products(wb, data: SalesAnalytics) -> None:
    ws = wb.create_sheet("Топ товаров")
    headers = ["Место", "Товар", "Категория", "Количество продаж", "Выручка"]
    ws.append(headers)
    _style_header(ws, 1, len(headers))

    for idx, p in enumerate(data.products[:50], start=1):
        ws.append([idx, p.name, p.category, p.quantity, float(p.revenue)])

    last_row = ws.max_row
    if last_row > 1:
        for r in range(2, last_row + 1):
            ws.cell(row=r, column=5).number_format = MONEY_FORMAT

    _autosize(ws, [8, 32, 24, 18, 18])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(ws.max_row, 1)}"


def _write_order_details(wb, data: SalesAnalytics) -> None:
    ws = wb.create_sheet("Детализация заказов")
    headers = [
        "ID заказа", "Дата заказа", "Клиент", "Статус",
        "Товар", "Категория", "Кол-во", "Цена за единицу", "Сумма позиции",
    ]
    ws.append(headers)
    _style_header(ws, 1, len(headers))

    for row in data.order_details:
        ws.append([
            row.order_id,
            row.order_date,
            row.customer,
            row.status,
            row.product,
            row.category,
            row.quantity,
            float(row.unit_price),
            float(row.total),
        ])

    last_row = ws.max_row
    if last_row > 1:
        for r in range(2, last_row + 1):
            ws.cell(row=r, column=2).number_format = "YYYY-MM-DD"
            ws.cell(row=r, column=8).number_format = MONEY_FORMAT
            ws.cell(row=r, column=9).number_format = MONEY_FORMAT

    _autosize(ws, [12, 14, 22, 14, 28, 22, 10, 16, 16])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(ws.max_row, 1)}"


def generate_sales_xlsx(analytics: SalesAnalytics, output_path: str) -> str:
    wb = Workbook()
    summary_ws = wb.active
    _write_summary(summary_ws, analytics)
    _write_daily(wb, analytics)
    _write_categories(wb, analytics)
    _write_top_products(wb, analytics)
    _write_order_details(wb, analytics)
    wb.save(output_path)
    return output_path
