# ---------------------------------------------
# 파일카테고리: 발주 삭제 버튼
# ---------------------------------------------
# 임포트
# 삭제 버튼 생성
# ---------------------------------------------

# ---------------------------------------------
# 임포트
# ---------------------------------------------
import sqlite3
from PySide6.QtWidgets import QMessageBox
from 공통유틸.버튼_공통 import create_btn, BTN_DELETE
from 공통유틸.constants import DB_PURCHASE

# ---------------------------------------------
# 삭제 버튼 생성
# ---------------------------------------------
def create_purchase_delete_button(
    parent,
    main_table,
    receipt_table,
    is_receipt_has_delivery,
    refresh_purchase_view,
):
    btn_delete = create_btn(BTN_DELETE, parent=parent)
    def get_selected_receipt_no_list_for_delete():
        selected_rows = sorted({index.row() for index in receipt_table.selectionModel().selectedRows()})
        receipt_no_list = []
        for row in selected_rows:
            receipt_item = receipt_table.item(row, 2)
            receipt_text = receipt_item.text().strip() if receipt_item else ""
            if receipt_text and receipt_text not in receipt_no_list:
                receipt_no_list.append(receipt_text)
        return receipt_no_list

    def handle_delete_selected():
        receipt_no_list = get_selected_receipt_no_list_for_delete()
        if not receipt_no_list:
            QMessageBox.warning(main_table, "입력 오류", "삭제할 발주번호를 선택해주세요.")
            return

        blocked_list = [receipt_no for receipt_no in receipt_no_list if is_receipt_has_delivery(receipt_no)]
        if blocked_list:
            QMessageBox.warning(
                main_table,
                "입력 오류",
                "입고 처리된 항목이 있는 발주번호는 삭제할 수 없습니다.\n"
                + "\n".join(blocked_list)
                + "\n입고해제를 먼저 진행해주세요.",
            )
            return

        reply = QMessageBox.question(
            main_table,
            "확인",
            f"선택한 발주번호 {len(receipt_no_list)}건을 삭제하시겠습니까?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        conn = sqlite3.connect(DB_PURCHASE)
        cur = conn.cursor()
        for receipt_no in receipt_no_list:
            cur.execute("DELETE FROM 발주관리 WHERE 발주번호 = ?", (receipt_no,))
        conn.commit()
        conn.close()
        refresh_purchase_view(main_table)

    btn_delete.clicked.connect(handle_delete_selected)
    return btn_delete



