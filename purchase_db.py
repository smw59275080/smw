# ---------------------------------------------
# 발주 DB 처리
# ---------------------------------------------
# 임포트
# 테이블 생성
# 발주 번호 생성
# 발주 데이터 조회
# 데이터 정리
# 반품 데이터 생성
# 결제 정보 조회
# ---------------------------------------------

# ---------------------------------------------
# 임포트
# ---------------------------------------------
import sqlite3
from 공통유틸.constants import DB_PURCHASE, DB_EXPENSE_UNIT, DB_PARTNER
from 지출관리.거래처관리.플랫폼.플랫폼_로드 import init_platform_db
from 지출관리.발주관리.계산.계산_발주번호 import 생성_발주번호, 계산_사용중순번
from 공통유틸.DB조회.db조회_거래처 import db조회_거래처
from 공통유틸.DB조회.db조회_플랫폼 import db조회_플랫폼
from 공통유틸.DB조회.db조회_발주관리 import db조회_발주관리

# ---------------------------------------------
# 테이블 생성
# ---------------------------------------------
def init_purchase_card_db():
    conn = sqlite3.connect(DB_PURCHASE)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS 발주관리 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            발주번호 TEXT,
            일자 TEXT,
            구입처 TEXT,
            플랫폼 TEXT,
            거래처 TEXT,
            물품 TEXT,
            발주단위 TEXT,
            수량 REAL,
            가격 REAL,
            금액 REAL,
            비고 TEXT,
            배송날짜 TEXT,
            결제금액 REAL,
            결제일자 TEXT
        )
        """
    )

    cur.execute("PRAGMA table_info(발주관리)")
    item_columns = [row[1] for row in cur.fetchall()]

    컬럼변환목록 = [
        ("receipt_no", "발주번호"),
        ("date", "일자"),
        ("buyer", "구입처"),
        ("platform", "플랫폼"),
        ("partner", "거래처"),
        ("item", "물품"),
        ("order_unit", "발주단위"),
        ("quantity", "수량"),
        ("price", "가격"),
        ("total", "금액"),
        ("note", "비고"),
        ("delivery_date", "배송날짜"),
        ("pay_amount", "결제금액"),
        ("pay_date", "결제일자"),
    ]
    for 이전컬럼, 새컬럼 in 컬럼변환목록:
        if 이전컬럼 in item_columns and 새컬럼 not in item_columns:
            cur.execute(f"ALTER TABLE 발주관리 RENAME COLUMN {이전컬럼} TO {새컬럼}")

    cur.execute("PRAGMA table_info(발주관리)")
    item_columns = [row[1] for row in cur.fetchall()]
    if "배송날짜" not in item_columns:
        cur.execute("ALTER TABLE 발주관리 ADD COLUMN 배송날짜 TEXT")
    if "결제금액" not in item_columns:
        cur.execute("ALTER TABLE 발주관리 ADD COLUMN 결제금액 REAL")
    if "결제일자" not in item_columns:
        cur.execute("ALTER TABLE 발주관리 ADD COLUMN 결제일자 TEXT")
    if "발주단위" not in item_columns:
        cur.execute("ALTER TABLE 발주관리 ADD COLUMN 발주단위 TEXT")

    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='purchase'")
    if cur.fetchone():
        cur.execute(
            """
            INSERT INTO 발주관리
            (id, 발주번호, 일자, 구입처, 플랫폼, 거래처, 물품, 발주단위, 수량, 가격, 금액, 비고, 배송날짜, 결제금액, 결제일자)
            SELECT
                p.id,
                p.receipt_no,
                p.date,
                p.buyer,
                p.platform,
                p.partner,
                p.item,
                COALESCE(p.order_unit, ''),
                p.quantity,
                p.price,
                p.total,
                p.note,
                p.delivery_date,
                p.pay_amount,
                p.pay_date
            FROM purchase p
            WHERE NOT EXISTS (
                SELECT 1 FROM 발주관리 n WHERE n.id = p.id
            )
            """
        )

    cur.execute("DROP TABLE IF EXISTS purchase_card_bill")

    conn.commit()
    conn.close()

# ---------------------------------------------
# 플랫폼 약어 존재 확인
# ---------------------------------------------
def has_platform_short_name(platform_name):
    platform_text = str(platform_name).strip() if platform_name is not None else ""
    if not platform_text:
        return False
    init_platform_db()
    conn = sqlite3.connect(DB_EXPENSE_UNIT)
    cur = conn.cursor()
    cur.execute(
        "SELECT COALESCE(short_name, '') FROM 플랫폼 WHERE name = ? ORDER BY id DESC LIMIT 1",
        (platform_text,),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return False
    short_text = str(row[0] or "").strip()
    return bool(short_text)
# ---------------------------------------------
# 거래처 약어 존재 확인
# ---------------------------------------------
def has_partner_short_name(partner_name):
    partner_text = str(partner_name).strip() if partner_name is not None else ""
    if not partner_text:
        return False
    conn = sqlite3.connect(DB_PARTNER)
    cur = conn.cursor()
    cur.execute(
        "SELECT COALESCE(약어, '') FROM 거래처 WHERE 거래처명 = ? ORDER BY id DESC LIMIT 1",
        (partner_text,),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return False
    short_text = str(row[0] or "").strip()
    return bool(short_text)
# ---------------------------------------------
# 발주 기본 정보 조회
# ---------------------------------------------
def get_receipt_header(receipt_no):
    if not receipt_no:
        return None
    conn = sqlite3.connect(DB_PURCHASE)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT 일자, 구입처, 플랫폼
        FROM 발주관리
        WHERE 발주번호 = ?
        ORDER BY id
        LIMIT 1
        """,
        (receipt_no,),
    )
    row = cur.fetchone()
    if row:
        conn.close()
        return row
    conn.close()
    return None

# ---------------------------------------------
# 발주 물품 조회
# ---------------------------------------------
def load_receipt_items(receipt_no):
    conn = sqlite3.connect(DB_PURCHASE)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, 거래처, 물품, COALESCE(발주단위, ''), 수량, 가격, 금액, 비고, 배송날짜
        FROM 발주관리
        WHERE 발주번호 = ?
        ORDER BY id
        """,
        (receipt_no,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------
# 발주 배송 일부완료 여부 조회
# ---------------------------------------------
def is_receipt_has_delivery(receipt_no):
    if not receipt_no:
        return False
    conn = sqlite3.connect(DB_PURCHASE)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT COUNT(*)
                FROM 발주관리
                WHERE 발주번호 = ?
                    AND 배송날짜 IS NOT NULL
                    AND TRIM(배송날짜) != ''
        """,
        (receipt_no,),
    )
    row = cur.fetchone()
    conn.close()
    return int(row[0] or 0) > 0

# ---------------------------------------------
# 발주 배송날짜 저장
# ---------------------------------------------
def set_receipt_delivery_date(receipt_no, partner=None, delivery_date=None):
    if not receipt_no:
        return

    conn = sqlite3.connect(DB_PURCHASE)
    cur = conn.cursor()
    partner_text = str(partner or "").strip()

    where_sql = "발주번호 = ?"
    where_params = [receipt_no]
    if partner_text:
        where_sql += " AND 거래처 = ?"
        where_params.append(partner_text)

    if delivery_date:
        cur.execute(
            f"""
            UPDATE 발주관리
            SET 배송날짜 = ?,
                결제일자 = CASE
                    WHEN 결제일자 IS NULL OR TRIM(결제일자) = '' THEN ?
                    ELSE 결제일자
                END
            WHERE {where_sql}
            """,
            (delivery_date, delivery_date, *where_params),
        )
    else:
        cur.execute(
            f"""
            UPDATE 발주관리
            SET 배송날짜 = NULL
            WHERE {where_sql}
            """,
            tuple(where_params),
        )

    conn.commit()
    conn.close()


# ---------------------------------------------
# 반품 항목 저장
# ---------------------------------------------
def create_return_item_rows(receipt_no, partner=None, refund_date=None):
    if not receipt_no or not partner or not refund_date:
        return 0

    conn = sqlite3.connect(DB_PURCHASE)
    cur = conn.cursor()
    cur.execute(
        """
                SELECT 구입처, 플랫폼, 거래처, 물품, COALESCE(발주단위, ''), 수량, 가격
                FROM 발주관리
                WHERE 발주번호 = ? AND 거래처 = ?
                    AND (비고 IS NULL OR TRIM(비고) != '반품')
        ORDER BY id
        """,
        (receipt_no, partner),
    )
    source_rows = cur.fetchall()
    if not source_rows:
        conn.close()
        return 0

    first_buyer = str(source_rows[0][0]).strip() if source_rows[0][0] is not None else ""
    first_platform = str(source_rows[0][1]).strip() if source_rows[0][1] is not None else ""

    # DB조회: 해당 일자+구입처 발주 데이터 조회
    조회결과 = db조회_발주관리(일자=refund_date, 구입처=first_buyer)
    # 계산: 사용중 순번 추출
    사용중순번 = 계산_사용중순번(조회결과)
    # DB조회: 약어 조회 (플랫폼 또는 거래처)
    플랫폼텍스트 = str(first_platform or "").strip()
    if 플랫폼텍스트 and 플랫폼텍스트 != "오프라인":
        플랫폼정보 = db조회_플랫폼(플랫폼텍스트)
        약어 = 플랫폼정보["약어"] if 플랫폼정보 and 플랫폼정보["약어"] else 플랫폼텍스트[:2]
    else:
        거래처정보 = None
        거래처목록조회결과 = db조회_거래처() or []
        대상거래처명 = str(partner or "").strip()
        for 항목 in 거래처목록조회결과:
            거래처이름 = str((항목 or {}).get("거래처명", "")).strip()
            if 거래처이름 == 대상거래처명:
                거래처정보 = 항목
                break
        약어 = 거래처정보["약어"] if 거래처정보 and 거래처정보["약어"] else str(partner or "")[:2]
    # 계산: 발주번호 생성
    return_receipt_no = 생성_발주번호(refund_date, first_buyer, 사용중순번, 약어)
    if not return_receipt_no:
        conn.close()
        return 0

    insert_rows = []
    for source_row in source_rows:
        buyer, platform, partner_name, item_name, order_unit, quantity, price = source_row
        row_qty = -abs(float(quantity or 0))
        row_price = float(price or 0)
        row_total = row_price * row_qty
        insert_rows.append((
            return_receipt_no, refund_date, buyer, platform, partner_name, item_name,
            order_unit, row_qty, row_price, row_total, refund_date, "반품", refund_date, row_total,
        ))

    cur.executemany(
        """
        INSERT INTO 발주관리
        (발주번호, 일자, 구입처, 플랫폼, 거래처, 물품, 발주단위, 수량, 가격, 금액, 배송날짜, 비고, 결제일자, 결제금액)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        insert_rows,
    )
    conn.commit()
    conn.close()
    return len(insert_rows)








