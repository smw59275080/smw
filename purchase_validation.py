# ---------------------------------------------
# 즉시 매입 등록 검증
# ---------------------------------------------
# 임포트
# 물품 테이블 검증
# 종합 검증
# ---------------------------------------------

# ---------------------------------------------
# 임포트
# ---------------------------------------------
import sqlite3
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox
from 공통유틸.constants import DB_PARTNER, DB_EXPENSE_UNIT, DB_ITEM
from 공통유틸.validation.validation import (
    clear_all_errors,
    validate_required_field as common_validate_required_field,
    validate_number_field as common_validate_number_field,
)
from 지출관리.발주관리.검증.검증_콤보 import 검증_물품테이블콤보
from 지출관리.발주관리.계산.계산_결제금액 import 계산_결제금액
from 지출관리.발주관리.계산.계산_미수금 import 화면표시_발주등록창_미수금
from 공통유틸.constants import (
    PURCHASE_CARD_ITEM_COL_PARTNER,
    PURCHASE_CARD_ITEM_COL_ITEM,
    PURCHASE_CARD_ITEM_COL_ORDER_UNIT,
    PURCHASE_CARD_ITEM_COL_QUANTITY,
    PURCHASE_CARD_ITEM_COL_PRICE,
    PURCHASE_CARD_ITEM_COL_TOTAL,
)

# ---------------------------------------------
# 물품 테이블 검증
# ---------------------------------------------
def validate_instant_item_table(table, show_error_message=True):
    clear_all_errors(table)
    has_error, error_rows = common_validate_required_field(
        table,
        PURCHASE_CARD_ITEM_COL_PARTNER,
        required_name="거래처",
    )
    error_msgs = []
    if has_error:
        row_str = ", ".join(map(str, error_rows))
        error_msgs.append(f"다음 행 거래처가 누락되었습니다 {row_str}")

    number_columns = {
        PURCHASE_CARD_ITEM_COL_QUANTITY: "수량",
        PURCHASE_CARD_ITEM_COL_PRICE: "가격",
        PURCHASE_CARD_ITEM_COL_TOTAL: "금액",
    }
    for col, col_name in number_columns.items():
        num_error, num_msg = common_validate_number_field(
            table,
            col,
            col_name,
            allow_empty=True,
        )
        if num_error:
            error_msgs.append(num_msg)

    combo_error, combo_msgs, combo_detail = 검증_물품테이블콤보(table)
    if combo_error:
        error_msgs.extend(combo_msgs)

    if error_msgs:
        if show_error_message:
            QMessageBox.warning(None, "입력 오류", "\n".join(str(msg) for msg in error_msgs))
        return True, error_msgs, combo_detail
    return False, error_rows, combo_detail

# ---------------------------------------------
# 종합 검증
# ---------------------------------------------
def validate_instant_tables(item_table):
    item_error, _, _ = validate_instant_item_table(item_table)
    if item_error:
        return True
    return False


# ---------------------------------------------
# 저장 전 검증
# ---------------------------------------------
def validate_before_purchase_save(
    dlg,
    item_table,
    buyer_name,
    receipt_no_text,
    platform_name,
    partner_col,
    has_partner_short_name,
    has_platform_short_name,
    get_platform_list,
    update_receipt_no,
):
    if not buyer_name:
        QMessageBox.warning(dlg, "입력 오류", "구입처를 선택해주세요.")
        return True
    if not receipt_no_text:
        QMessageBox.warning(dlg, "입력 오류", "발주번호를 확인해주세요.")
        return True

    has_error, error_msgs, combo_detail = validate_instant_item_table(item_table, show_error_message=False)
    if has_error:
        missing_partners = combo_detail.get("missing_partners", []) if isinstance(combo_detail, dict) else []
        missing_items = combo_detail.get("missing_items", []) if isinstance(combo_detail, dict) else []
        missing_order_units = combo_detail.get("missing_order_units", []) if isinstance(combo_detail, dict) else []
        missing_order_unit_pairs = combo_detail.get("missing_order_unit_pairs", []) if isinstance(combo_detail, dict) else []

        if missing_partners:
            reply = QMessageBox.question(
                dlg,
                "확인",
                "등록되지 않은 거래처가 있습니다.\n"
                + "\n".join(missing_partners)
                + "\n거래처 등록창으로 이동하시겠습니까?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    from 지출관리.거래처관리.거래처.등록창.등록창_거래처 import partner_register_dialog

                    등록창 = partner_register_dialog(None, None, False, None, preset_names=missing_partners)
                    if 등록창 is not None:
                        def on_partner_register_closed(*_):
                            try:
                                update_receipt_no(force=True)
                                화면표시_발주등록창_미수금()
                                계산_결제금액()
                            except RuntimeError:
                                return
                        등록창.destroyed.connect(on_partner_register_closed)
                except Exception as exc:
                    QMessageBox.warning(dlg, "오류", f"거래처 등록창 처리 중 오류가 발생했습니다.\n{exc}")
            return True

        if missing_items:
            reply = QMessageBox.question(
                dlg,
                "확인",
                "등록되지 않은 물품이 있습니다.\n"
                + "\n".join(missing_items)
                + "\n물품 등록창으로 이동하시겠습니까?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    from 지출관리.물품관리.itemlist.itemlist_register import list_register_dialog

                    records = []
                    conn = sqlite3.connect(DB_ITEM)
                    cur = conn.cursor()
                    for name in missing_items:
                        cur.execute(
                            """
                            SELECT id, shortname, itemname, company, product, volume, volumeunit, maincategory, subcategory, pricebase, pricebaseunit, note
                            FROM item_itemlist
                            WHERE itemname = ?
                            ORDER BY id DESC
                            LIMIT 1
                            """,
                            (name,),
                        )
                        row = cur.fetchone()
                        if row:
                            records.append(row)
                    conn.close()

                    if records:
                        list_register_dialog(None, None, True, records, preset_itemnames=None)
                    else:
                        list_register_dialog(None, None, False, None, preset_itemnames=missing_items)
                except Exception as exc:
                    QMessageBox.warning(dlg, "오류", f"물품 등록창 처리 중 오류가 발생했습니다.\n{exc}")
            return True

        if missing_order_units or missing_order_unit_pairs:
            reply = QMessageBox.question(
                dlg,
                "확인",
                "물품명에 맞는 발주단위가 없습니다.\n"
                + "\n".join(missing_order_unit_pairs if missing_order_unit_pairs else missing_order_units)
                + "\n발주단위 등록창으로 이동하시겠습니까?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    from 지출관리.물품관리.발주단위.발주단위등록창.발주단위등록창 import 생성_발주단위등록창

                    초기행목록 = []
                    추가된쌍 = set()
                    유효쌍집합 = set(str(값 or "").strip() for 값 in (missing_order_unit_pairs or []))
                    for r in range(item_table.rowCount()):
                        item_cell = item_table.item(r, PURCHASE_CARD_ITEM_COL_ITEM)
                        unit_cell = item_table.item(r, PURCHASE_CARD_ITEM_COL_ORDER_UNIT)
                        물품명 = str(item_cell.text() if item_cell else "").strip()
                        발주단위 = str(unit_cell.text() if unit_cell else "").strip()
                        쌍키 = f"{물품명}|{발주단위}"
                        if not (물품명 and 발주단위):
                            continue
                        if 유효쌍집합 and 쌍키 not in 유효쌍집합:
                            continue
                        if 쌍키 in 추가된쌍:
                            continue
                        if (not 유효쌍집합) and (발주단위 not in missing_order_units):
                            continue
                        추가된쌍.add(쌍키)
                        초기행목록.append(
                            {
                                "itemname": 물품명,
                                "purchaseunit": 발주단위,
                                "packqty": "",
                                "packunit": "",
                                "note": "",
                            }
                        )

                    등록창 = 생성_발주단위등록창(parent=dlg, 초기행목록=초기행목록)
                    등록창.show()
                    setattr(dlg, "_발주단위등록창", 등록창)
                except Exception as exc:
                    QMessageBox.warning(dlg, "오류", f"발주단위 화면 이동 중 오류가 발생했습니다.\n{exc}")
            return True

        if error_msgs:
            QMessageBox.warning(None, "입력 오류", "\n".join(str(msg) for msg in error_msgs))
        return True

    partner_names = set()
    for r in range(item_table.rowCount()):
        partner_item = item_table.item(r, partner_col)
        partner_name = partner_item.text().strip() if partner_item else ""
        if partner_name:
            partner_names.add(partner_name)

    missing_partner_short = [name for name in sorted(partner_names) if not has_partner_short_name(name)]
    if missing_partner_short:
        reply = QMessageBox.question(
            dlg,
            "확인",
            "거래처 약어가 없는 항목이 있습니다.\n"
            + "\n".join(missing_partner_short)
            + "\n거래처 수정창으로 이동하시겠습니까?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                from 지출관리.거래처관리.거래처.등록창.등록창_거래처 import partner_register_dialog
                records = []
                conn = sqlite3.connect(DB_PARTNER)
                cur = conn.cursor()
                for name in missing_partner_short:
                    cur.execute(
                        "SELECT id, 플랫폼, 거래처명, 약어, 담당자, 전화번호, 결제방식, 결제일, 비고 FROM 거래처 WHERE 거래처명 = ? ORDER BY id DESC LIMIT 1",
                        (name,),
                    )
                    row = cur.fetchone()
                    if row:
                        records.append(row)
                conn.close()

                if records:
                    dlg_partner = partner_register_dialog(None, None, True, records, preset_names=None)
                else:
                    dlg_partner = partner_register_dialog(None, None, False, None, preset_names=missing_partner_short)

                if dlg_partner is not None:
                    def on_partner_register_closed(*_):
                        try:
                            update_receipt_no(force=True)
                            화면표시_발주등록창_미수금()
                            계산_결제금액()
                        except RuntimeError:
                            return
                    dlg_partner.destroyed.connect(on_partner_register_closed)
            except Exception as exc:
                QMessageBox.warning(dlg, "오류", f"거래처 수정창 처리 중 오류가 발생했습니다.\n{exc}")
        return True

    if not has_platform_short_name(platform_name):
        reply = QMessageBox.question(
            dlg,
            "확인",
            f"플랫폼 약어가 없습니다.\n{platform_name}\n플랫폼 수정창으로 이동하시겠습니까?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            from 지출관리.거래처관리.플랫폼.등록창_플랫폼 import platform_register_dialog
            platform_records = []
            conn_u = sqlite3.connect(DB_EXPENSE_UNIT)
            cur_u = conn_u.cursor()
            cur_u.execute(
                "SELECT id, COALESCE(name, ''), COALESCE(short_name, ''), COALESCE(note, '') FROM 플랫폼 WHERE name = ? ORDER BY id DESC LIMIT 1",
                (platform_name,),
            )
            row = cur_u.fetchone()
            if row:
                unit_text = f"{row[1]}|{row[2]}|{row[3]}"
                platform_records.append((row[0], "플랫폼", unit_text))
            conn_u.close()

            if platform_records:
                platform_register_dialog(dlg, edit=True, records=platform_records, preset_names=None)
            else:
                platform_register_dialog(dlg, edit=False, records=None, preset_names=[platform_name])
        return True

    platform_list = get_platform_list()
    if platform_list and platform_name not in platform_list:
        reply = QMessageBox.question(
            dlg,
            "확인",
            f"등록되지 않은 플랫폼입니다.\n{platform_name}\n등록하시겠습니까?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            from 지출관리.거래처관리.플랫폼.등록창_플랫폼 import platform_register_dialog
            dlg_unit = platform_register_dialog(dlg, edit=False, records=None, preset_names=[platform_name])
            if dlg_unit is not None:
                dlg_unit.raise_()
                dlg_unit.activateWindow()
                dlg_unit.setFocus()

                def on_platform_register_closed(*_):
                    try:
                        update_receipt_no(force=True)
                    except RuntimeError:
                        return

                dlg_unit.destroyed.connect(on_platform_register_closed)
        return True

    return False

# ---------------------------------------------
# 선택 행 검증
# ---------------------------------------------
def validate_selected_rows(main_table, selected_rows, action_name):
    if selected_rows:
        return True
    QMessageBox.warning(main_table, "입력 오류", f"{action_name} 처리할 행을 선택하세요.")
    return False


def get_order_partner_from_row(table, row_idx):
    base_item = table.item(row_idx, 0)
    row_data = base_item.data(Qt.ItemDataRole.UserRole) if base_item else None
    if not isinstance(row_data, dict):
        return "", ""
    order_no = str(row_data.get("order_no") or "").strip()
    partner_name = str(row_data.get("partner") or "").strip()
    return order_no, partner_name

# ---------------------------------------------
# 저장 행 검증
# ---------------------------------------------
def has_receive_row_data(
    date_text,
    receipt_text,
    buyer_text,
    partner_text,
    item_text,
    qty_val,
    price_val,
    total_val,
    delivery_text,
    note_text,
):
    return any(
        [
            date_text,
            receipt_text,
            buyer_text,
            partner_text,
            item_text,
            qty_val not in (None, 0),
            price_val not in (None, 0),
            total_val not in (None, 0),
            delivery_text,
            note_text,
        ]
    )


def validate_receive_save_row(
    date_text,
    receipt_text,
    buyer_text,
    partner_text,
    item_text,
):
    required_map = {
        "주문날짜": date_text,
        "발주번호": receipt_text,
        "구입처": buyer_text,
        "거래처": partner_text,
        "물품": item_text,
    }
    for title, value in required_map.items():
        if not str(value or "").strip():
            return False, f"{title} 값은 필수입니다."
    return True, ""


# ---------------------------------------------
# 입고 화면 검증
# ---------------------------------------------
def validate_partner_view_mode(main_table, view_mode, action_name):
    if str(view_mode or "") == "partner":
        return True
    QMessageBox.warning(main_table, "입력 오류", f"거래처 보기에서만 {action_name} 처리가 가능합니다.")
    return False


def validate_not_delivery_locked(main_table, row_data, action_name):
    if not isinstance(row_data, dict):
        return False
    if str(row_data.get("delivery_date") or "").strip():
        QMessageBox.warning(main_table, "입력 오류", f"입고완료 데이터는 {action_name} 처리할 수 없습니다.")
        return False
    return True








