# ---------------------------------------------
# 입고 관리 화면
# ---------------------------------------------
# 임포트
# 날짜 표시 변환
# 입고 목록 조회
# 입고 목록 표시
# 입고 화면 생성
# ---------------------------------------------

# ---------------------------------------------
# 임포트
# ---------------------------------------------
import sqlite3
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QDateEdit,
    QTableWidget,
    QHeaderView,
)
from 공통유틸.constants import DB_PURCHASE
from 공통유틸.탭.탭_메인 import 탭생성_매인탭
from 공통유틸.버튼_공통 import BTN_HEIGHT
from 공통유틸.filter.filter_date_month import filter_month
from 공통유틸.formats.formats_text import create_text_item
from 공통유틸.formats.formats_number import create_number_item
from 지출관리.발주관리.purchase_db import (
    init_purchase_card_db,
    is_receipt_has_delivery,
)
from 지출관리.발주관리.계산.계산_미수금 import 계산_발주관리_미수금, 화면표시_발주관리_미수금
from 지출관리.발주관리.버튼.버튼_모두 import 버튼생성_발주관리_모두
from 지출관리.발주관리.버튼.버튼_덕봉식당 import 버튼생성_발주관리_덕봉식당
from 지출관리.발주관리.버튼.버튼_덕봉관 import 버튼생성_발주관리_덕봉관
from 지출관리.발주관리.버튼.버튼_등록 import 버튼생성_발주관리_등록
from 지출관리.발주관리.버튼.버튼_수정 import 버튼생성_발주관리_수정
from 지출관리.발주관리.purchase_delete import create_purchase_delete_button
from 지출관리.발주관리.버튼.btn_delivery_done import create_purchase_receive_done_button
from 지출관리.발주관리.버튼.btn_delivery_cancel import create_purchase_receive_cancel_button
from 지출관리.발주관리.버튼.btn_return import create_purchase_return_button
from 지출관리.발주관리.버튼.btn_return_cancel import create_purchase_return_cancel_button
from 지출관리.발주관리.버튼.btn_view_partner import create_purchase_view_partner_button
from 지출관리.발주관리.버튼.btn_view_platform import create_purchase_view_platform_button
from 지출관리.발주관리.필터.필터_거래처 import 필터생성_발주관리_거래처
from 지출관리.발주관리.필터.필터_플랫폼 import 필터생성_발주관리_플랫폼
from 지출관리.발주관리.필터.필터_물품명 import 필터생성_발주관리_물품명
from 지출관리.발주관리.필터.필터_대분류 import FilterPurchaseMaincategoryWidget
from 지출관리.발주관리.필터.필터_중분류 import FilterPurchaseSubcategoryWidget

# ---------------------------------------------
# 날짜 표시 변환
# ---------------------------------------------
def format_order_date_text(date_text):
    raw = str(date_text).strip() if date_text is not None else ""
    if not raw:
        return ""
    qdate = QDate.fromString(raw, "yyyy-MM-dd")
    if not qdate.isValid():
        return raw
    weekday = ["월", "화", "수", "목", "금", "토", "일"][qdate.dayOfWeek() - 1]
    return f"{qdate.toString('yy-MM-dd')}({weekday})"

# ---------------------------------------------
# 입고 목록 조회
# ---------------------------------------------
def fetch_receive_rows(
    month_text,
    buyer_name,
    platform_text,
    partner_text,
    item_text,
    maincategory_text,
    subcategory_text,
    view_mode="partner",
):
    conn = sqlite3.connect(DB_PURCHASE)
    cur = conn.cursor()
    normalized_platform_sql = "COALESCE(NULLIF(TRIM(플랫폼), ''), '오프라인')"

    where = ["일자 LIKE ?"]
    params = [f"{month_text}%"]

    if buyer_name:
        where.append("구입처 = ?")
        params.append(buyer_name)
    if platform_text:
        where.append(f"{normalized_platform_sql} LIKE ?")
        params.append(f"%{platform_text}%")
    if partner_text:
        where.append("거래처 LIKE ?")
        params.append(f"%{partner_text}%")
    if item_text:
        where.append("물품 LIKE ?")
        params.append(f"%{item_text}%")
    if maincategory_text:
        where.append(
            "EXISTS (SELECT 1 FROM item_itemlist il WHERE il.itemname = 발주관리.물품 AND il.maincategory = ?)"
        )
        params.append(maincategory_text)
    if subcategory_text:
        where.append(
            "EXISTS (SELECT 1 FROM item_itemlist il WHERE il.itemname = 발주관리.물품 AND il.subcategory = ?)"
        )
        params.append(subcategory_text)

    where_sql = " AND ".join(where)

    if view_mode == "platform":
        select_sql = f"""
            일자,
            발주번호,
            구입처,
            {normalized_platform_sql} AS platform,
            SUM(COALESCE(금액, 0)) AS total_amount,
            SUM(COALESCE(결제금액, 0)) AS pay_amount,
            MAX(COALESCE(비고, '')) AS note,
            MAX(COALESCE(배송날짜, '')) AS delivery_date
        """
        group_by_sql = f"일자, 발주번호, 구입처, {normalized_platform_sql}"
        tail_order_sql = normalized_platform_sql
    else:
        select_sql = f"""
            일자,
            발주번호,
            구입처,
            {normalized_platform_sql} AS platform,
            거래처,
            SUM(COALESCE(금액, 0)) AS total_amount,
            SUM(COALESCE(결제금액, 0)) AS pay_amount,
            MAX(COALESCE(비고, '')) AS note,
            MAX(COALESCE(배송날짜, '')) AS delivery_date
        """
        group_by_sql = f"일자, 발주번호, 구입처, {normalized_platform_sql}, 거래처"
        tail_order_sql = "거래처"

    cur.execute(
        f"""
        SELECT
            {select_sql}
        FROM 발주관리
        WHERE {where_sql}
        GROUP BY {group_by_sql}
        ORDER BY
            CASE WHEN TRIM(COALESCE(MAX(COALESCE(배송날짜, '')), '')) = '' THEN 0 ELSE 1 END ASC,
            일자 DESC,
            발주번호 DESC,
            {tail_order_sql}
        """,
        params,
    )

    raw_rows = cur.fetchall()

    rows = []
    for row_data in raw_rows:
        if view_mode == "platform":
            date_text, receipt_no, buyer, platform, total_amount, pay_amount, note, delivery_date = row_data
            partner_name_set = set()
            if str(platform or "").strip() == "오프라인":
                cur.execute(
                    """
                    SELECT DISTINCT COALESCE(거래처, '')
                    FROM 발주관리
                    WHERE 구입처 = ? AND 발주번호 = ?
                    """,
                    (buyer, receipt_no),
                )
                partner_rows = cur.fetchall()
                for partner_row in partner_rows:
                    partner_text = str((partner_row[0] if partner_row else "") or "").strip()
                    if partner_text:
                        partner_name_set.add(partner_text)
            _, _, arrear_amount = 계산_발주관리_미수금(
                일자텍스트=date_text,
                구입처명=buyer,
                플랫폼명=platform,
                거래처목록=partner_name_set,
                현재발주번호=receipt_no,
                현재합계=float(total_amount or 0),
                결제금액=float(pay_amount or 0),
                수정모드=True,
            )
            rows.append((date_text, receipt_no, buyer, platform, total_amount, pay_amount, arrear_amount, note, delivery_date))
        else:
            date_text, receipt_no, buyer, platform, partner, total_amount, pay_amount, note, delivery_date = row_data
            arrear_amount = 화면표시_발주관리_미수금(
                일자텍스트=date_text,
                구입처명=buyer,
                플랫폼명=platform,
                거래처명=partner,
                발주번호=receipt_no,
                금액=float(total_amount or 0),
                결제금액=float(pay_amount or 0),
            )
            rows.append((date_text, receipt_no, buyer, platform, partner, total_amount, pay_amount, arrear_amount, note, delivery_date))

    conn.close()

    return rows

# ---------------------------------------------
# 입고 목록 표시
# ---------------------------------------------
def load_receive_table(
    table,
    month_text,
    buyer_name,
    platform_text,
    partner_text,
    item_text,
    maincategory_text,
    subcategory_text,
    view_mode="partner",
):
    rows = fetch_receive_rows(
        month_text,
        buyer_name,
        platform_text,
        partner_text,
        item_text,
        maincategory_text,
        subcategory_text,
        view_mode=view_mode,
    )

    sorting_enabled = table.isSortingEnabled()
    table.setSortingEnabled(False)
    table.setRowCount(len(rows))
    if view_mode == "platform":
        table.setColumnCount(9)
        table.setHorizontalHeaderLabels(["주문일", "배송일", "발주번호", "구입처", "플랫폼", "금액", "결제금액", "미수금", "비고"])
    else:
        table.setColumnCount(10)
        table.setHorizontalHeaderLabels(["주문일", "배송일", "발주번호", "구입처", "플랫폼", "거래처", "금액", "결제금액", "미수금", "비고"])

    for row_idx, row_data in enumerate(rows):
        if view_mode == "platform":
            date_text, order_no, buyer, platform, total, pay_amount, arrear_amount, note, delivery_date = row_data
            partner = ""
            table.setItem(row_idx, 0, create_text_item(format_order_date_text(date_text), editable=False))
            table.setItem(row_idx, 1, create_text_item(format_order_date_text(delivery_date), editable=False) if delivery_date else create_text_item("", editable=False))
            table.setItem(row_idx, 2, create_text_item(order_no or "", editable=False))
            table.setItem(row_idx, 3, create_text_item(buyer or "", editable=False))
            table.setItem(row_idx, 4, create_text_item(platform or "", editable=False))
            table.setItem(row_idx, 5, create_number_item(total or 0))
            table.setItem(row_idx, 6, create_number_item(pay_amount or 0))
            table.setItem(row_idx, 7, create_number_item(arrear_amount or 0))
            table.setItem(row_idx, 8, create_text_item(note or "", editable=False))
        else:
            date_text, order_no, buyer, platform, partner, total, pay_amount, arrear_amount, note, delivery_date = row_data
            table.setItem(row_idx, 0, create_text_item(format_order_date_text(date_text), editable=False))
            table.setItem(row_idx, 1, create_text_item(format_order_date_text(delivery_date), editable=False) if delivery_date else create_text_item("", editable=False))
            table.setItem(row_idx, 2, create_text_item(order_no or "", editable=False))
            table.setItem(row_idx, 3, create_text_item(buyer or "", editable=False))
            table.setItem(row_idx, 4, create_text_item(platform or "", editable=False))
            table.setItem(row_idx, 5, create_text_item(partner or "", editable=False))
            table.setItem(row_idx, 6, create_number_item(total or 0))
            table.setItem(row_idx, 7, create_number_item(pay_amount or 0))
            table.setItem(row_idx, 8, create_number_item(arrear_amount or 0))
            table.setItem(row_idx, 9, create_text_item(note or "", editable=False))

        first_item = table.item(row_idx, 0)
        if first_item is not None:
            first_item.setData(
                Qt.ItemDataRole.UserRole,
                {
                    "order_date": date_text or "",
                    "order_no": order_no or "",
                    "buyer": buyer or "",
                    "platform": platform or "",
                    "partner": partner or "",
                    "delivery_date": delivery_date or "",
                    "note": note or "",
                },
            )

        note_text = str(note or "").strip()
        is_return_row = bool(delivery_date) and (note_text == "반품")

        if is_return_row:
            for col_idx in range(table.columnCount()):
                cell = table.item(row_idx, col_idx)
                if cell is not None:
                    cell.setBackground(QColor("#fee2e2"))
        elif delivery_date:
            for col_idx in range(table.columnCount()):
                cell = table.item(row_idx, col_idx)
                if cell is not None:
                    cell.setBackground(QColor("#dbeafe"))
    table.setSortingEnabled(sorting_enabled)

# ---------------------------------------------
# 입고 화면 생성
# ---------------------------------------------
def create_purchase_view():
    init_purchase_card_db()

    main_table = QWidget()
    main_table.setWindowTitle("발주 관리")

    main_layout = QVBoxLayout(main_table)
    main_layout.setContentsMargins(10, 10, 10, 10)
    main_layout.setSpacing(6)

    tab_bar = 탭생성_매인탭(parent=main_table)
    main_layout.addWidget(tab_bar)

    # ---------------------------------------------
    # 발주 버튼 영역
    # ---------------------------------------------
    btn_row = QWidget(main_table)
    btn_layout = QHBoxLayout(btn_row)
    btn_layout.setContentsMargins(0, 0, 0, 0)
    btn_layout.setSpacing(6)

    btn_layout.addStretch(1)
    main_layout.addWidget(btn_row)

    # ---------------------------------------------
    # 상단 필터 영역
    # ---------------------------------------------
    top_filter_row = QWidget(main_table)
    top_filter_layout = QHBoxLayout(top_filter_row)
    top_filter_layout.setContentsMargins(0, 0, 0, 0)
    top_filter_layout.setSpacing(6)

    month_label = QLabel("기준월")
    month_filter = filter_month(top_filter_row)
    top_filter_layout.addWidget(month_label)
    top_filter_layout.addWidget(month_filter)

    buyer_filter_name = {"value": None}
    view_mode_state = {"value": "partner"}

    # ---------------------------------------------
    # 구입처 필터 변경
    # ---------------------------------------------
    def set_buyer_filter(name):
        buyer_filter_name["value"] = name
        refresh_table()

    def set_view_mode(mode):
        view_mode_state["value"] = mode
        apply_view_mode_ui()
        refresh_table()

    btn_buyer_all = 버튼생성_발주관리_모두(parent=top_filter_row, on_select=set_buyer_filter)
    btn_buyer_rest = 버튼생성_발주관리_덕봉식당(parent=top_filter_row, on_select=set_buyer_filter)
    btn_buyer_hall = 버튼생성_발주관리_덕봉관(parent=top_filter_row, on_select=set_buyer_filter)
    top_filter_layout.addWidget(btn_buyer_all)
    top_filter_layout.addWidget(btn_buyer_rest)
    top_filter_layout.addWidget(btn_buyer_hall)

    platform_filter = 필터생성_발주관리_플랫폼(parent=top_filter_row)
    partner_filter = 필터생성_발주관리_거래처(parent=top_filter_row)
    item_filter = 필터생성_발주관리_물품명(parent=top_filter_row)
    maincategory_filter = FilterPurchaseMaincategoryWidget(parent=top_filter_row)
    subcategory_filter = FilterPurchaseSubcategoryWidget(parent=top_filter_row)
    platform_filter.라벨.setVisible(False)
    partner_filter.라벨.setVisible(False)
    item_filter.라벨.setVisible(False)
    maincategory_filter.라벨.setVisible(False)
    subcategory_filter.라벨.setVisible(False)
    platform_filter.목록새로고침()
    partner_filter.목록새로고침()
    item_filter.목록새로고침()
    maincategory_filter.목록새로고침()
    subcategory_filter.목록새로고침()

    btn_view_partner = create_purchase_view_partner_button(parent=top_filter_row, on_select=set_view_mode)
    btn_view_platform = create_purchase_view_platform_button(parent=top_filter_row, on_select=set_view_mode)
    top_filter_layout.addWidget(btn_view_partner)
    top_filter_layout.addWidget(btn_view_platform)

    top_filter_layout.addWidget(platform_filter)
    top_filter_layout.addWidget(partner_filter)
    top_filter_layout.addWidget(item_filter)
    top_filter_layout.addWidget(maincategory_filter)
    top_filter_layout.addWidget(subcategory_filter)
    top_filter_layout.addStretch(1)
    main_layout.addWidget(top_filter_row)

    # ---------------------------------------------
    # 배송 처리 영역
    # ---------------------------------------------
    delivery_row = QWidget(main_table)
    delivery_layout = QHBoxLayout(delivery_row)
    delivery_layout.setContentsMargins(0, 0, 0, 0)
    delivery_layout.setSpacing(6)

    lbl_delivery = QLabel("배송날짜")
    delivery_date_edit = QDateEdit()
    delivery_date_edit.setCalendarPopup(True)
    delivery_date_edit.setDisplayFormat("yyyy-MM-dd")
    delivery_date_edit.setDate(QDate.currentDate())
    delivery_date_edit.setFixedWidth(130)
    delivery_date_edit.setFixedHeight(BTN_HEIGHT)

    delivery_layout.addWidget(lbl_delivery)
    delivery_layout.addWidget(delivery_date_edit)
    main_layout.addWidget(delivery_row)

    # ---------------------------------------------
    # 입고 테이블
    # ---------------------------------------------
    table = QTableWidget(main_table)
    table.setObjectName("purchase_receive_table")
    table.verticalHeader().setVisible(False)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    table.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    table.setSortingEnabled(True)
    table.setAlternatingRowColors(True)
    main_layout.addWidget(table)

    # ---------------------------------------------
    # 필터 기준 조회
    # ---------------------------------------------
    def get_filter_values():
        month_text = month_filter.get_month().strip()
        platform_text = platform_filter.값읽기_플랫폼().strip()
        partner_text = partner_filter.값읽기_거래처().strip()
        item_text = item_filter.값읽기_물품명().strip()
        maincategory_text = maincategory_filter.get_maincategory().strip()
        subcategory_text = subcategory_filter.get_subcategory().strip()
        return (
            month_text,
            buyer_filter_name["value"],
            platform_text,
            partner_text,
            item_text,
            maincategory_text,
            subcategory_text,
            view_mode_state["value"],
        )

    # ---------------------------------------------
    # 테이블 새로고침
    # ---------------------------------------------
    def refresh_table():
        args = get_filter_values()
        load_receive_table(table, *args)

    def apply_view_mode_ui():
        is_partner_mode = view_mode_state["value"] == "partner"
        btn_view_partner.setStyleSheet("background-color: #2563eb; color: white;" if is_partner_mode else "")
        btn_view_platform.setStyleSheet("background-color: #2563eb; color: white;" if not is_partner_mode else "")
        partner_filter.setVisible(is_partner_mode)

    btn_delivery_done = create_purchase_receive_done_button(
        parent=delivery_row,
        main_table=main_table,
        table=table,
        delivery_date_edit=delivery_date_edit,
        refresh_table=refresh_table,
        get_view_mode=lambda: view_mode_state["value"],
    )
    btn_delivery_cancel = create_purchase_receive_cancel_button(
        parent=delivery_row,
        main_table=main_table,
        table=table,
        refresh_table=refresh_table,
        get_view_mode=lambda: view_mode_state["value"],
    )
    delivery_layout.addWidget(btn_delivery_done)
    delivery_layout.addWidget(btn_delivery_cancel)

    btn_return = create_purchase_return_button(
        delivery_row,
        main_table,
        table,
        delivery_date_edit,
        refresh_table,
        get_view_mode=lambda: view_mode_state["value"],
    )
    btn_return_cancel = create_purchase_return_cancel_button(
        delivery_row,
        main_table,
        table,
        refresh_table,
        get_view_mode=lambda: view_mode_state["value"],
    )

    delivery_layout.addWidget(btn_return)
    delivery_layout.addWidget(btn_return_cancel)
    delivery_layout.addStretch(1)

    btn_register = 버튼생성_발주관리_등록(
        parent=btn_row,
        main_table=main_table,
        get_default_buyer=lambda: buyer_filter_name["value"] if buyer_filter_name["value"] in ("덕봉식당", "덕봉관") else "",
        on_saved=refresh_table,
    )
    btn_edit = 버튼생성_발주관리_수정(
        parent=btn_row,
        main_table=main_table,
        table=table,
        on_saved=refresh_table,
    )
    btn_delete = create_purchase_delete_button(
        parent=btn_row,
        main_table=main_table,
        receipt_table=table,
        is_receipt_has_delivery=is_receipt_has_delivery,
        refresh_purchase_view=lambda _: refresh_table(),
    )
    btn_layout.insertWidget(0, btn_register)
    btn_layout.insertWidget(1, btn_edit)
    btn_layout.insertWidget(2, btn_delete)

    month_filter.monthSelected.connect(lambda _: refresh_table())
    filter_refresh_state = {"busy": False}

    def on_maincategory_changed(_=None):
        if filter_refresh_state["busy"]:
            return
        filter_refresh_state["busy"] = True
        selected_main = maincategory_filter.get_maincategory().strip()
        try:
            subcategory_filter.콤보박스.blockSignals(True)
            subcategory_filter.set_maincategory(selected_main)
            subcategory_filter.콤보박스.blockSignals(False)
            refresh_table()
        finally:
            subcategory_filter.콤보박스.blockSignals(False)
            filter_refresh_state["busy"] = False

    platform_filter.콤보박스.currentTextChanged.connect(lambda _: refresh_table())
    partner_filter.콤보박스.currentTextChanged.connect(lambda _: refresh_table())
    item_filter.콤보박스.currentTextChanged.connect(lambda _: refresh_table())
    maincategory_filter.콤보박스.currentTextChanged.connect(on_maincategory_changed)
    subcategory_filter.콤보박스.currentTextChanged.connect(lambda _: refresh_table())

    apply_view_mode_ui()
    refresh_table()
    return main_table








