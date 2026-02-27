# ---------------------------------------------
# 발주 저장 처리
# ---------------------------------------------
# 임포트
# 저장 버튼 생성
# ---------------------------------------------

# ---------------------------------------------
# 임포트
# ---------------------------------------------
import sqlite3
from PySide6.QtCore import Qt
from 공통유틸.버튼_공통 import create_btn, BTN_SAVE
from 공통유틸.constants import DB_PURCHASE, DB_PARTNER
from 지출관리.발주관리.계산.calc_pay_amount_last_item import calc_pay_amount_last_item
from 지출관리.발주관리.계산.calc_item_total import calc_item_total
from 지출관리.발주관리.계산.계산_발주번호 import 생성_발주번호_다건, 계산_사용중순번
from 공통유틸.DB조회.db조회_거래처 import db조회_거래처
from 공통유틸.DB조회.db조회_발주관리 import db조회_발주관리
from 지출관리.발주관리.purchase_validation import validate_before_purchase_save


# ---------------------------------------------
# 저장 버튼 생성
# ---------------------------------------------
def create_purchase_save_button(
    parent,
    dlg,
    item_table,
    buyer_combo,
    platform_combo,
    receipt_input,
    date_edit,
    pay_date_input,
    pay_amount_input,
    delivery_done_state,
    edit,
    has_partner_short_name,
    has_platform_short_name,
    get_platform_list,
    update_receipt_no,
    create_number_handler,
    partner_col,
    db_path=DB_PURCHASE,
    on_saved=None,
):
    btn_save = create_btn(BTN_SAVE, parent=parent)
    offline_partner_receipt_map = {}

    def 조회처리_거래처_단건(거래처목록, 대상거래처명):
        대상이름 = str(대상거래처명 or "").strip()
        if not 대상이름:
            return None
        for 거래처정보 in 거래처목록:
            거래처이름 = str((거래처정보 or {}).get("거래처명", "")).strip()
            if 거래처이름 == 대상이름:
                return 거래처정보
        return None

    def handle_save():
        buyer_name = buyer_combo.currentText().strip()
        platform_name = platform_combo.currentText().strip() or "오프라인"
        platform_combo.setCurrentText(platform_name)
        receipt_no_text = receipt_input.text().strip()

        has_error = validate_before_purchase_save(
            dlg=dlg,
            item_table=item_table,
            buyer_name=buyer_name,
            receipt_no_text=receipt_no_text,
            platform_name=platform_name,
            partner_col=partner_col,
            has_partner_short_name=has_partner_short_name,
            has_platform_short_name=has_platform_short_name,
            get_platform_list=get_platform_list,
            update_receipt_no=update_receipt_no,
        )
        if has_error:
            return

        pay_day_text_for_save = str(dlg.property("결제조건_day") or "").strip()
        partner_order = []
        if platform_name != "오프라인":
            pay_day_text_for_save = "즉시"

        seen_partner = set()
        for row_idx in range(item_table.rowCount()):
            partner_item = item_table.item(row_idx, partner_col)
            partner_name = partner_item.text().strip() if partner_item else ""
            if not partner_name or partner_name in seen_partner:
                continue
            seen_partner.add(partner_name)
            partner_order.append(partner_name)

        pay_amount_val = create_number_handler(pay_amount_input.text(), mode="number") or 0

        offline_partner_receipt_map.clear()
        if (not edit) and platform_name == "오프라인" and partner_order:
            # DB조회: 해당 일자+구입처 발주 데이터 조회
            조회결과 = db조회_발주관리(
                일자=date_edit.date().toString("yyyy-MM-dd"),
                구입처=buyer_name,
            )
            # 계산: 사용중 순번 추출
            사용중순번 = 계산_사용중순번(조회결과)
            # DB조회: 거래처별 약어 조회
            거래처목록조회결과 = db조회_거래처() or []
            거래처약어맵 = {}
            for 거래처명 in partner_order:
                거래처정보 = 조회처리_거래처_단건(거래처목록조회결과, 거래처명)
                약어 = 거래처정보["약어"] if 거래처정보 and 거래처정보["약어"] else 거래처명[:2]
                거래처약어맵[거래처명] = 약어
            # 계산: 발주번호 다건 생성
            receipt_no_result = 생성_발주번호_다건(
                일자텍스트=date_edit.date().toString("yyyy-MM-dd"),
                구입처명=buyer_name,
                거래처약어맵=거래처약어맵,
                사용중순번목록=사용중순번,
            )
            if isinstance(receipt_no_result, dict):
                offline_partner_receipt_map.update(receipt_no_result)

            if offline_partner_receipt_map:
                first_receipt_no = next(iter(offline_partner_receipt_map.values()))
                receipt_input.setText(first_receipt_no)

        item_table.setProperty("suspend_auto_calc", True)

        conn = sqlite3.connect(db_path)
        cur = conn.cursor()

        rows_to_save = []
        row_ids_to_delete = []
        date_text = date_edit.date().toString("yyyy-MM-dd")
        delivery_date_text = date_text if delivery_done_state["value"] else ""
        pay_date_text = pay_date_input.date().toString("yyyy-MM-dd")
        save_receipt_no_text = receipt_input.text().strip()

        for row_idx in range(item_table.rowCount()):
            row_values = []
            has_data = False
            has_partner_outside_data = False
            for col_idx in range(item_table.columnCount()):
                cell = item_table.item(row_idx, col_idx)
                text = cell.text().strip() if cell else ""
                if text:
                    has_data = True
                    if col_idx != partner_col:
                        has_partner_outside_data = True
                row_values.append(text)

            row_id = None
            first_cell = item_table.item(row_idx, 0)
            if first_cell is not None:
                row_id = first_cell.data(Qt.ItemDataRole.UserRole)

            if not has_data:
                if row_id:
                    row_ids_to_delete.append(row_id)
                continue

            # 거래처만 있고 나머지 데이터가 없으면 빈 행으로 처리
            if not has_partner_outside_data:
                if row_id:
                    row_ids_to_delete.append(row_id)
                continue

            partner, item_name, qty_text, order_unit, price_text, total_text, note, delivery_text_cell = row_values
            row_receipt_no = save_receipt_no_text
            if (not edit) and platform_name == "오프라인" and partner:
                row_receipt_no = offline_partner_receipt_map.get(partner, save_receipt_no_text)

            qty_val = create_number_handler(qty_text, mode="number")
            price_val = create_number_handler(price_text, mode="number")
            total_val = create_number_handler(total_text, mode="number")
            if total_val is None and qty_val is not None and price_val is not None:
                total_val = calc_item_total(qty_val, price_val)

            row_payload = {
                "row_id": row_id,
                "row_receipt_no": row_receipt_no,
                "partner": partner,
                "item_name": item_name,
                "order_unit": order_unit,
                "qty_val": qty_val,
                "price_val": price_val,
                "total_val": total_val,
                "delivery_date_text": delivery_text_cell.strip() if delivery_text_cell.strip() else delivery_date_text,
                "note": note,
            }
            rows_to_save.append(row_payload)

        calc_pay_amount_last_item(rows_to_save, pay_amount_val, platform_name, pay_day_text_for_save)

        for row_id in row_ids_to_delete:
            cur.execute("DELETE FROM 발주관리 WHERE id = ?", (row_id,))

        for row_payload in rows_to_save:
            row_id = row_payload["row_id"]
            values = (
                row_payload["row_receipt_no"],
                date_text,
                buyer_name,
                platform_name,
                row_payload["partner"],
                row_payload["item_name"],
                row_payload["order_unit"],
                row_payload["qty_val"],
                row_payload["price_val"],
                row_payload["total_val"],
                row_payload["delivery_date_text"],
                row_payload["note"],
                row_payload["pay_amount"],
                pay_date_text,
            )

            if row_id:
                cur.execute(
                    """
                    UPDATE 발주관리
                    SET 발주번호 = ?, 일자 = ?, 구입처 = ?, 플랫폼 = ?, 거래처 = ?,
                        물품 = ?, 발주단위 = ?, 수량 = ?, 가격 = ?, 금액 = ?, 배송날짜 = ?, 비고 = ?,
                        결제금액 = ?, 결제일자 = ?
                    WHERE id = ?
                    """,
                    values + (row_id,),
                )
            else:
                cur.execute(
                    """
                    INSERT INTO 발주관리
                    (발주번호, 일자, 구입처, 플랫폼, 거래처, 물품, 발주단위, 수량, 가격, 금액, 배송날짜, 비고,
                     결제금액, 결제일자)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    values,
                )

        conn.commit()
        conn.close()

        item_table.setProperty("suspend_auto_calc", False)

        dlg.setWindowFlags(dlg.windowFlags() & ~Qt.WindowType.WindowStaysOnTopHint)
        dlg.hide()

        if callable(on_saved):
            on_saved()
        dlg.close()

    btn_save.clicked.connect(handle_save)
    return btn_save





