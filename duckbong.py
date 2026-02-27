# -*- coding: utf-8 -*-
# ---------------------------------------------
# __pycache__ 폴더 생성 방지 (최상단 적용)
# ---------------------------------------------
import sys
import os
import tempfile

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
# 임시 폴더로 캐시 경로 변경 (혹시라도 생성된다면)
pycache_root = os.path.join(tempfile.gettempdir(), "duckbong_pycache")
os.environ["PYTHONPYCACHEPREFIX"] = pycache_root
sys.pycache_prefix = pycache_root

# ---------------------------------------------
# duckbong 프로그램 진입점
# 메인 관리 테이블 실행
# ---------------------------------------------

# ---------------------------------------------
# 임포트
# ---------------------------------------------
from PySide6.QtWidgets import QApplication, QMainWindow
from 공통유틸.formats.formats_text import get_main_font
from 지출관리.발주관리.발주관리 import create_purchase_view
from 지출관리.거래처관리.거래처.db.db생성_거래처 import db생성_거래처
from 지출관리.물품관리.itemlist.itemlist import init_item_list_db
from 지출관리.물품관리.itemunit.itemunit_save import ensure_itemunit_table
# ---------------------------------------------
# 프로그램 시작
# ---------------------------------------------
def main():
    # DB 테이블 생성: 거래처
    db생성_거래처()
    # DB 테이블 생성: 물품
    init_item_list_db()
    # DB 테이블 생성: 물품단위
    ensure_itemunit_table()
    app = QApplication(sys.argv)
    app.setFont(get_main_font())
    # QMainWindow 기반 메인 프레임 생성
    class MainWindow(QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle('발주 관리')
            self.setCentralWidget(create_purchase_view())
    window = MainWindow()
    window.showMaximized()
    sys.exit(app.exec())

# ---------------------------------------------
# 진입점
# ---------------------------------------------
if __name__ == "__main__":
    main()







