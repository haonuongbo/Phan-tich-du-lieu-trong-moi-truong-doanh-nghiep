"""Ước tính doanh thu, số đơn, chi phí và lợi nhuận từng cửa hàng KFC tại TP.HCM, 2023–2025 và tháng 1–6/2026.

ĐÂY LÀ SỐ ƯỚC TÍNH dựng từ nguồn công khai: báo chí tài chính, khảo sát người tiêu dùng,
và danh sách cửa hàng trên API công khai của kfcvietnam.com.vn (lấy ngày 15/12/2026).
KFC không công bố số liệu cấp cửa hàng. Mọi con số dưới đây là kết quả mô hình,
không phải dữ liệu bán hàng (POS) hay số liệu kế toán của KFC.

Cách tính, tóm tắt:
1. Từ trên xuống: doanh thu KFC Việt Nam mỗi năm / số cửa hàng bình quân toàn quốc
   = doanh thu bình quân một cửa hàng. Cửa hàng TP.HCM = mức đó × hệ số TP.HCM.
2. Phân bổ cho từng cửa hàng theo vùng giá, loại vị trí, số KFC lân cận (ăn chia khách),
   thời gian đã mở, mùa vụ và Tết.
3. Tách kênh (tại quán / nền tảng giao hàng / online riêng của KFC) theo tỷ trọng đơn và
   giá trị đơn trung bình (AOV) từng kênh; số đơn = doanh thu / AOV.
4. Chi phí theo đúng 7 khoản của dự án; lợi nhuận tính như DULIEUSACH.csv.

Chạy:  python Script/uoc_tinh_doanh_thu_kfc_hcm.py
Đầu vào:  CSV_KhongDocTuDong/UocTinhCongKhai/Nguon_KFC_API_CuaHang_2026-12-15.csv (88 cửa hàng TP.HCM cũ)
Đầu ra (cùng thư mục):
  Dim_CuaHang_KFC_HCM_UocTinh.csv   cửa hàng TP.HCM cũ (88 bản ghi) + khu vực, loại vị trí, ngày mở ước tính
  ThongSo_Nam_KFC_HCM.csv           thông số theo năm 2023–2026 (nguon_dong_van_hanh trỏ vào dòng của tệp này)
  KFC_HCM_UocTinh_2023_2025.csv     cửa hàng × tháng, 49 cột như DULIEUSACH.csv (kịch bản cơ sở)
  GiaDinh_UocTinh_KFC_HCM.csv       bảng giả định kèm nguồn và mức tin cậy
  TongHop_KichBan_KFC_HCM.csv       tổng năm theo kịch bản thấp / cơ sở / cao
  DoNhay_KFC_HCM_2025.csv           độ nhạy doanh thu và lợi nhuận năm 2025
  Menu_KFC_HCM_UocTinh_2023_2025.csv  cửa hàng × tháng × kênh × món (26 món), chia từ doanh thu từng kênh
  KFC_HCM_UocTinh_2026_T1-T6.csv    tháng 1–6/2026, cùng 49 cột và cùng cách tính (kịch bản cơ sở)
  Menu_KFC_HCM_UocTinh_2026_T1-T6.csv  số liệu theo món tháng 1–6/2026
và BaoCao/dashboard_KFC_HCM_UocTinh.html: dashboard của dự án, chỉ chứa bộ ước tính này.
"""
from __future__ import annotations

import calendar
import json
import math
import re
from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'CSV_KhongDocTuDong' / 'UocTinhCongKhai'
RAW = OUT / 'Nguon_KFC_API_CuaHang_2026-12-15.csv'
CLEAN = ROOT / 'CSV_DangSuDung' / 'DataSach' / 'DULIEUSACH.csv'
MENU_DIM = ROOT / 'CSV_DangSuDung' / 'DataMenuMoPhong' / 'Dim_Menu_MoPhong.csv'
TEMPLATE = ROOT / 'Script' / 'dashboard.html'
DASHBOARD = ROOT / 'BaoCao' / 'dashboard_KFC_HCM_UocTinh.html'

YEARS = (2023, 2024, 2025)
PHIEN_BAN = 'KFC_HCM_UOCTINH_v1'
NGUON_TEP = 'ThongSo_Nam_KFC_HCM.csv'
CO_SO_VI_TRI = 'UOC_TINH_TU_NGUON_CONG_KHAI_KHONG_PHAI_POS'

# ---------------------------------------------------------------- số liệu toàn quốc
MOC_1830_TY = 1_830e9         # doanh thu thuần "khoảng 1.830 tỷ": Vietdata ghi năm 2023, một bài khác ghi năm 2024
TANG_TRUONG_2024 = 0.0782     # doanh thu thuần 2024 +7,82% (VietnamFinance; báo khác: "gần 8%")
# Số cửa hàng KFC toàn quốc bình quân năm. Ước tính: cuối 2024 = 218 (VCCI, 5/2025),
# cửa hàng thứ 250 mở khoảng giữa 2026, nhịp mở mới suy từ dãy mã KFCVNxxxx.
SO_CH_TOAN_QUOC = {2023: 185.0, 2024: 209.0, 2025: 230.0, 2026: 250.0}

# Năm 2026: mô hình chạy đủ 12 tháng để chuẩn hóa mùa vụ và cấu trúc như các năm trước, rồi chỉ xuất
# 6 tháng đầu (kịch bản cơ sở) ra tệp riêng; bộ 2023–2025 không đổi.
NAM_MOI, THANG_CUOI_NAM_MOI = 2026, 6
TANG_TRUONG_2026 = 0.08       # giả định bằng kịch bản cơ sở 2025; chưa có số công bố
TEP_2026 = 'KFC_HCM_UocTinh_2026_T1-T6.csv'
MENU_2026 = 'Menu_KFC_HCM_UocTinh_2026_T1-T6.csv'
CAC_NAM_THONG_SO = (*YEARS, NAM_MOI)   # các dòng của ThongSo_Nam_KFC_HCM.csv


@dataclass(frozen=True)
class KichBan:
    ten: str
    dt_2023: float                   # doanh thu thuần KFC VN 2023 (VND)
    tang_truong_2025: float          # doanh thu KFC VN 2025 so với 2024 (chưa có số công bố)
    he_so_so_cua_hang: float         # nhân với số cửa hàng toàn quốc ước tính
    k_hcm: float                     # năng suất cửa hàng TP.HCM / bình quân toàn quốc
    ngay_dong_q7: date | None        # KFCVN0058, KFCVN0113 có cờ shutdown; ngày đóng thật không rõ


KICH_BAN = {
    # Kịch bản thấp đọc mốc 1.830 tỷ là năm 2024, nên năm 2023 = 1.830 / 1,0782.
    'thap': KichBan('Thấp', MOC_1830_TY / (1 + TANG_TRUONG_2024), 0.04, 1.06, 1.00, date(2023, 1, 1)),
    'co_so': KichBan('Cơ sở', MOC_1830_TY, 0.08, 1.00, 1.10, date(2025, 1, 1)),
    'cao': KichBan('Cao', MOC_1830_TY, 0.12, 0.94, 1.20, None),
}


def dt_toan_quoc(nam: int, kb: KichBan) -> float:
    dt = kb.dt_2023
    if nam >= 2024:
        dt *= 1 + TANG_TRUONG_2024
    if nam >= 2025:
        dt *= 1 + kb.tang_truong_2025
    if nam >= 2026:
        dt *= 1 + TANG_TRUONG_2026
    return dt


# ---------------------------------------------------------------- lịch, mùa vụ, Tết
TET = {2023: date(2023, 1, 22), 2024: date(2024, 2, 10), 2025: date(2025, 1, 29), 2026: date(2026, 2, 17)}
MUA_VU = {1: 1.00, 2: 0.97, 3: 0.95, 4: 0.99, 5: 1.00, 6: 1.05,
          7: 1.06, 8: 1.04, 9: 0.96, 10: 0.95, 11: 0.97, 12: 1.06}
MUA_MUA = range(5, 12)  # tháng 5–11: mùa mưa, khách chuyển sang gọi giao hàng


def he_so_ngay(d: date) -> float:
    k = (d - TET[d.year]).days
    if -1 <= k <= 4:      # 30 Tết đến mùng 5: người nhập cư về quê, nhiều quán giảm giờ
        return 0.55
    if 5 <= k <= 9:
        return 0.85
    if -10 <= k <= -2:    # cận Tết: thưởng cuối năm, mua sắm
        return 1.12
    return 1.0


def so_ngay(nam: int, thang: int) -> int:
    return calendar.monthrange(nam, thang)[1]


def he_so_mua_vu(cac_nam: tuple[int, ...] = YEARS) -> dict[tuple[int, int], float]:
    """Hệ số tháng đã chuẩn hóa: bình quân theo số ngày trong năm bằng 1."""
    out = {}
    for nam in cac_nam:
        raw = {}
        for th in range(1, 13):
            n = so_ngay(nam, th)
            raw[th] = MUA_VU[th] * sum(he_so_ngay(date(nam, th, d)) for d in range(1, n + 1)) / n
        tb = sum(raw[th] * so_ngay(nam, th) for th in raw) / sum(so_ngay(nam, th) for th in raw)
        out.update({(nam, th): raw[th] / tb for th in raw})
    return out


def co_tet(nam: int, thang: int) -> bool:
    t = TET[nam]
    return any(date(nam, thang, 1) <= t + timedelta(days=k) <= date(nam, thang, so_ngay(nam, thang))
               for k in range(-1, 5))


# ---------------------------------------------------------------- phân loại cửa hàng
PHAM_VI_KHAC = [
    ('Bình Dương cũ', ('Bình Dương', 'Thủ Dầu Một', 'Dĩ An', 'Thuận An', 'Tân Uyên', 'Bến Cát', 'Phú Lợi')),
    ('Bà Rịa – Vũng Tàu cũ', ('Bà Rịa', 'Vũng Tàu', 'Long Hải', 'Xuyên Mộc', 'Thị Xã Phú Mỹ')),
    ('Đồng Nai', ('Đồng Nai', 'Biên Hòa', 'Biên Hoà')),
    ('Long An', ('Long An',)),
    ('Tây Ninh', ('Tây Ninh',)),
    ('Bến Tre', ('Bến Tre',)),
]

# Địa chỉ không ghi quận cũ: gán theo phường (ranh giới trước 1/7/2025).
QUAN_THEO_PHUONG = {
    'KFCVN0212': 'Bình Thạnh',  # 217 Nguyễn Xí, P.13, Bình Thạnh
    'KFCVN0253': 'Quận 2',      # Bình Trưng Đông
    'KFCVN0288': 'Quận 2',      # Cát Lái
    'KFCVN0243': 'Quận 9',      # Long Thạnh Mỹ
    'KFCVN0256': 'Quận 9',      # Long Trường
    'KFCVN0315': 'Thủ Đức',     # Bình Chiểu
    'KFCVN0336': 'Thủ Đức',     # Linh Xuân
    'KFCVN0341': 'Bình Thạnh',  # Lê Văn Duyệt, phường Gia Định (mới)
    'KFCVN0347': 'Quận 12',     # Tân Thới Hiệp
    'KFCVN0326': 'Tân Phú',     # Tây Thạnh
    'KFCVN0328': 'Củ Chi',      # Hòa Phú
}
TEN_QUAN = ['Tân Bình', 'Phú Nhuận', 'Bình Thạnh', 'Tân Phú', 'Gò Vấp', 'Bình Tân', 'Thủ Đức',
            'Hóc Môn', 'Củ Chi', 'Bình Chánh', 'Nhà Bè', 'Cần Giờ']
RE_QUAN_SO = re.compile(r'(?:Q\.|Quận|quận)\s*(\d{1,2})\b')
RE_QUAN_TEN = re.compile(r'(?:Q\.|Quận|quận|H\.|Huyện|huyện)\s*(' + '|'.join(TEN_QUAN) + ')')

VUNG = {  # vùng giá thuê và sức mua
    'Trung tâm': ['Quận 1', 'Quận 3'],
    'Nội thành': ['Quận 4', 'Quận 5', 'Quận 6', 'Quận 8', 'Quận 10', 'Quận 11',
                  'Phú Nhuận', 'Bình Thạnh', 'Tân Bình'],
    'Ngoại vi': ['Quận 2', 'Quận 7', 'Quận 9', 'Quận 12', 'Thủ Đức', 'Gò Vấp', 'Tân Phú', 'Bình Tân'],
    'Huyện': ['Hóc Môn', 'Củ Chi', 'Bình Chánh', 'Nhà Bè', 'Cần Giờ'],
}
VUNG_CUA_QUAN = {q: v for v, qs in VUNG.items() for q in qs}

TU_KHOA_TTTM = ('CO.OPMART', 'COOPMART', 'CO.OP', 'BIG C', 'GO!', ' GO ', 'MINI GO', 'MINIGO', 'LOTTE',
                'AEON', 'EMART', 'VINCOM', 'CRESCENT', 'ESTELLA', 'PANDORA', 'CENTRAL PLAZA',
                'CENTRE MALL', 'GIGA MALL', 'TOPS MARKET', 'THISO', 'CENTRAL PREMIUM', 'MAXIMARK',
                'SENSE CITY', 'KNG MALL', 'SORA', 'UYÊN HƯNG MALL')

# Cụm trường đại học lớn, tọa độ gần đúng (dùng để gán nhãn "Gần trường học" trong bán kính 1,2 km).
TRUONG_DH = {
    'ĐH Sư phạm Kỹ thuật': (10.8507, 106.7719),
    'ĐH Khoa học Tự nhiên – ĐH Sài Gòn': (10.7626, 106.6822),
    'ĐH Bách khoa': (10.7726, 106.6579),
    'ĐH Kinh tế TP.HCM': (10.7831, 106.6946),
    'ĐH Tôn Đức Thắng': (10.7324, 106.6992),
    'ĐH Công nghiệp TP.HCM': (10.8221, 106.6870),
    'ĐH HUTECH': (10.8016, 106.7147),
    'ĐH Văn Lang cơ sở 3': (10.8270, 106.6990),
    'Học viện Bưu chính – ĐH GTVT cơ sở 2': (10.8478, 106.7866),
    'Làng Đại học Thủ Đức': (10.8700, 106.8030),
}
BAN_KINH_TRUONG_KM = 1.2

# Mốc mở cửa dùng để nội suy ngày mở theo số thứ tự mã KFCVNxxxx (mã cấp tăng dần khi mở mới,
# dùng chung cả nước). Mốc 247, 269 và 352 là cửa hàng ngoài TP.HCM cũ nên không có trong tệp nguồn.
MOC_MO_CUA = [
    (233, date(2022, 12, 1)),   # Thiso Mall Sala: Emart Sala trong TTTM mở 3/11/2022
    (247, date(2023, 4, 20)),   # mini go! Nhơn Trạch khai trương 20/4/2023
    (269, date(2023, 10, 10)),  # mini go! Hòa Thành khai trương 10/10/2023
    (296, date(2024, 11, 15)),  # Co.opXtra trong TTTM Central Premium mở 15/11/2024
    (336, date(2026, 6, 15)),   # nhà hàng thứ 250 (47 Hoàng Diệu 2), khoảng giữa 2026
    (352, date(2026, 12, 1)),   # mã mới nhất trên API ngày 15/12/2026
]

DONG_TRUOC_2023 = {
    'KFCVN0009': 'Có cờ shutdown; giả định đóng trước 2023, thay bằng KFCVN0230 cách khoảng 400 m',
    'KFCVN0118': 'Có cờ shutdown; giả định đóng trước 2023, thay bằng KFCVN0222 cách khoảng 350 m',
}
DONG_KHONG_RO = ('KFCVN0058', 'KFCVN0113')
BAN_GHI_TRUNG = {
    'KFCVN0002': 'Bản ghi cũ trùng địa điểm với KFCVN0312 (Big C đổi tên GO!)',
    'KFCVN0148': 'Bản ghi cũ trùng địa điểm với KFCVN0305 (Big C đổi tên GO!)',
}
BAN_GHI_THU = 'KFCVN1238'


def km(a: tuple[float, float], b: tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(h))


def ngay_mo_uoc_tinh(so: int) -> date | None:
    if so < MOC_MO_CUA[0][0]:
        return None  # mở trước 2023
    for (a, da), (b, db) in zip(MOC_MO_CUA, MOC_MO_CUA[1:]):
        if a <= so <= b:
            return da + timedelta(days=round((so - a) / (b - a) * (db - da).days))
    return MOC_MO_CUA[-1][1]


def phan_loai(raw: pd.DataFrame) -> pd.DataFrame:
    d = raw.copy()
    d['co_shutdown'] = d['co_shutdown'].fillna('').astype(str)
    d['so_ma'] = d['store_id'].str.replace('KFCVN', '', regex=False).astype(int)

    def pham_vi(r):
        if r.store_id == BAN_GHI_THU:
            return 'Bản ghi thử nghiệm'
        text = f'{r.ten_cua_hang} {r.dia_chi}'
        for ten, keys in PHAM_VI_KHAC:
            if any(k in text for k in keys):
                return ten
        return 'TP.HCM cũ'

    def quan(r):
        if r.pham_vi != 'TP.HCM cũ':
            return ''
        if r.store_id in QUAN_THEO_PHUONG:
            return QUAN_THEO_PHUONG[r.store_id]
        m = RE_QUAN_SO.search(r.dia_chi)
        if m:
            return f'Quận {int(m.group(1))}'
        m = RE_QUAN_TEN.search(r.dia_chi)
        if m:
            return m.group(1)
        raise ValueError(f'Không xác định được quận cho {r.store_id}: {r.dia_chi}')

    d['pham_vi'] = d.apply(pham_vi, axis=1)
    d['quan_cu'] = d.apply(quan, axis=1)
    d['khu_vuc_gia_dinh'] = d['quan_cu'].map(lambda q: f'Khu vực {q}' if q else '')
    d['vung_gia'] = d['quan_cu'].map(lambda q: VUNG_CUA_QUAN.get(q, ''))

    def truong_gan(r):
        ten, kc = min(((t, km((r.vi_do, r.kinh_do), p)) for t, p in TRUONG_DH.items()), key=lambda x: x[1])
        return ten, kc

    gan = d.apply(truong_gan, axis=1)
    d['truong_gan_nhat'] = [g[0] for g in gan]
    d['km_toi_truong'] = [round(g[1], 2) for g in gan]
    ten_hoa = (' ' + d['ten_cua_hang'].str.upper() + ' ')
    d['la_tttm'] = ten_hoa.map(lambda t: any(k in t for k in TU_KHOA_TTTM))

    def loai(r):
        if r.la_tttm:
            return 'Trung tâm thương mại'
        if r.vung_gia == 'Trung tâm':
            return 'Văn phòng'
        if r.km_toi_truong <= BAN_KINH_TRUONG_KM:
            return 'Gần trường học'
        return 'Khu dân cư'

    d['loai_vi_tri_gia_dinh'] = d.apply(loai, axis=1)
    # dtype=object giữ None (mở trước 2023) thay vì để pandas đổi thành NaN
    d['ngay_mo'] = pd.Series([ngay_mo_uoc_tinh(s) for s in d['so_ma']], index=d.index, dtype=object)

    def trang_thai(r):
        if r.store_id == BAN_GHI_THU:
            return 'Bản ghi thử nghiệm (không phải cửa hàng)'
        if r.store_id in BAN_GHI_TRUNG:
            return 'Bản ghi cũ trùng địa điểm'
        if r.co_shutdown == 'true':
            return 'Đã đóng (cờ shutdown trên API)'
        if r.dat_online_web != 'co':
            return 'Hoạt động, không nhận giao/nhận qua web KFC'
        return 'Hoạt động'

    d['trang_thai'] = d.apply(trang_thai, axis=1)
    return d


def ngay_dong(store_id: str, kb: KichBan) -> date | None:
    """Ngày ngừng hoạt động dùng trong mô hình; None = còn hoạt động."""
    if store_id in DONG_TRUOC_2023 or store_id in BAN_GHI_TRUNG or store_id == BAN_GHI_THU:
        return date(2000, 1, 1)
    if store_id in DONG_KHONG_RO:
        return kb.ngay_dong_q7
    return None


# ---------------------------------------------------------------- giả định vận hành
HE_SO_VUNG = {'Trung tâm': 1.30, 'Nội thành': 1.08, 'Ngoại vi': 1.00, 'Huyện': 0.85}
HE_SO_LOAI = {'Trung tâm thương mại': 0.95, 'Văn phòng': 1.05, 'Gần trường học': 1.05, 'Khu dân cư': 1.00}
BAN_KINH_AN_CHIA_KM = 1.5
MUC_AN_CHIA = 0.05          # mỗi KFC khác trong 1,5 km làm doanh thu tương đối giảm khoảng 5%

TY_TRONG_DON = {            # (tại quán, nền tảng, online riêng) theo số đơn, cửa hàng mặt phố
    2023: (0.60, 0.29, 0.11),
    2024: (0.57, 0.31, 0.12),
    2025: (0.54, 0.33, 0.13),
    2026: (0.51, 0.35, 0.14),   # nối xu hướng 2023–2025
}
AOV = {                     # VND/đơn, chưa gồm VAT: (tại quán, nền tảng, online riêng)
    2023: (111_000, 133_500, 148_500),
    2024: (114_500, 137_700, 153_300),
    2025: (118_000, 142_000, 158_000),
    2026: (121_500, 146_300, 162_700),   # +3% như 2024–2025
}
TY_LE_GIA_VON = 0.35
TY_LE_PHI_NEN_TANG = 0.22
TY_LE_NHUONG_QUYEN = 0.05
# VND/cửa hàng/tháng; 2026: 93 triệu × 5,31 / 4,96 (lương tối thiểu vùng I theo NĐ 293/2025, từ 1/1/2026)
LUONG_CO_DINH = {2023: 85e6, 2024: 88e6, 2025: 93e6, 2026: 100e6}
LUONG_BIEN_DOI = 0.08                                   # phần lương theo doanh thu
THUE_MAT_PHO_2023 = {'Trung tâm': 190e6, 'Nội thành': 110e6, 'Ngoại vi': 85e6, 'Huyện': 60e6}
TANG_GIA_THUE = 0.04
THUE_TTTM_TY_LE, THUE_TTTM_SAN = 0.12, 80e6
KHAC_CO_DINH_2023, TANG_KHAC, KHAC_BIEN_DOI = 30e6, 0.03, 0.065
KHAU_HAO = {'mat_pho': 50e6, 'tttm': 40e6}


def he_so_mo_moi(ngay_mo: date | None, nam: int, thang: int) -> float:
    if ngay_mo is None:
        return 1.0
    m = (nam - ngay_mo.year) * 12 + (thang - ngay_mo.month)
    if m == 0:
        return 1.10   # khuyến mãi khai trương
    if m in (1, 2):
        return 1.05
    if 3 <= m <= 11:
        return 0.93
    return 1.0


def ty_le_mo(ngay_mo: date | None, ngay_dong_: date | None, nam: int, thang: int) -> float:
    dau, n = date(nam, thang, 1), so_ngay(nam, thang)
    cuoi = date(nam, thang, n)
    bat_dau = max(dau, ngay_mo) if ngay_mo else dau
    ket_thuc = min(cuoi, ngay_dong_ - timedelta(days=1)) if ngay_dong_ else cuoi
    return max(0, (ket_thuc - bat_dau).days + 1) / n


def ty_trong_kenh(r, nam: int, thang: int) -> tuple[float, float, float]:
    _, nt, ol = TY_TRONG_DON[nam]
    if r.loai_vi_tri_gia_dinh == 'Trung tâm thương mại':
        nt, ol = nt * 0.65, ol * 0.60
    elif r.vung_gia == 'Trung tâm':
        nt *= 1.10
    if r.vung_gia == 'Huyện':
        nt, ol = nt * 0.85, ol * 0.90
    if r.dat_online_web != 'co':
        ol = 0.0
    if thang in MUA_MUA:
        nt, ol = nt * 1.05, ol * 1.05
    if co_tet(nam, thang):
        nt, ol = nt * 1.08, ol * 1.08
    return 1 - nt - ol, nt, ol


def aov_kenh(r, nam: int, thang: int | None) -> tuple[int, int, int]:
    tq, nt, ol = AOV[nam]
    he_so = 1.0
    if r.vung_gia == 'Trung tâm':
        he_so *= 1.03
    if r.vung_gia == 'Huyện':
        he_so *= 0.96
    if thang is not None and co_tet(nam, thang):
        he_so *= 1.04
    tq_tttm = 1.04 if r.loai_vi_tri_gia_dinh == 'Trung tâm thương mại' else 1.0
    return round(tq * he_so * tq_tttm), round(nt * he_so), round(ol * he_so)


def thue_co_so(r, nam: int) -> float:
    if r.loai_vi_tri_gia_dinh == 'Trung tâm thương mại':
        return THUE_TTTM_SAN
    return THUE_MAT_PHO_2023[r.vung_gia] * (1 + TANG_GIA_THUE) ** (nam - 2023)


# ---------------------------------------------------------------- mô hình
def chay(dim: pd.DataFrame, kb: KichBan, cac_nam: tuple[int, ...] = YEARS) -> pd.DataFrame:
    mua_vu = he_so_mua_vu(cac_nam)
    hcm = dim[dim['pham_vi'] == 'TP.HCM cũ']
    khac = dim[~dim['store_id'].isin(hcm['store_id'])]
    toa_do = {r.store_id: (r.vi_do, r.kinh_do) for r in dim.itertuples()}

    def dang_mo(r, nam, thang) -> bool:
        return ty_le_mo(r.ngay_mo, ngay_dong(r.store_id, kb), nam, thang) > 0

    dong = []
    for nam in cac_nam:
        p_nam = dt_toan_quoc(nam, kb) / (SO_CH_TOAN_QUOC[nam] * kb.he_so_so_cua_hang * 12)
        ngay_nam = 366 if calendar.isleap(nam) else 365
        tam = []
        for thang in range(1, 13):
            mo = [r for r in dim.itertuples() if dang_mo(r, nam, thang)]
            for r in (x for x in mo if x.pham_vi == 'TP.HCM cũ'):
                lan_can = sum(1 for o in mo if o.store_id != r.store_id
                              and km(toa_do[r.store_id], toa_do[o.store_id]) <= BAN_KINH_AN_CHIA_KM)
                tam.append({'r': r, 'nam': nam, 'thang': thang, 'lan_can': lan_can,
                            'cau_truc': HE_SO_VUNG[r.vung_gia] * HE_SO_LOAI[r.loai_vi_tri_gia_dinh]
                            / (1 + MUC_AN_CHIA * lan_can)})
        tb_cau_truc = sum(t['cau_truc'] for t in tam) / len(tam)
        for t in tam:
            r, thang = t['r'], t['thang']
            n = so_ngay(nam, thang)
            mo_ty_le = ty_le_mo(r.ngay_mo, ngay_dong(r.store_id, kb), nam, thang)
            cau_truc = t['cau_truc'] / tb_cau_truc
            muc_tieu = (kb.k_hcm * p_nam * cau_truc * he_so_mo_moi(r.ngay_mo, nam, thang)
                        * mua_vu[(nam, thang)] * n / (ngay_nam / 12) * mo_ty_le)
            s = ty_trong_kenh(r, nam, thang)
            a = aov_kenh(r, nam, thang)
            tong_trong_so = sum(si * ai for si, ai in zip(s, a))
            don = [round(muc_tieu * si * ai / tong_trong_so / ai) for si, ai in zip(s, a)]
            dt = [d * ai for d, ai in zip(don, a)]
            dt_tong = sum(dt)
            # chi phí; phần cố định của tháng khai trương tính theo số ngày đã mở
            tttm = r.loai_vi_tri_gia_dinh == 'Trung tâm thương mại'
            gia_von = TY_LE_GIA_VON * dt_tong
            phi_nt = TY_LE_PHI_NEN_TANG * dt[1]
            phi_nq = TY_LE_NHUONG_QUYEN * dt_tong
            luong = LUONG_CO_DINH[nam] * mo_ty_le + LUONG_BIEN_DOI * dt_tong
            thue = (max(THUE_TTTM_SAN * mo_ty_le, THUE_TTTM_TY_LE * dt_tong) if tttm
                    else thue_co_so(r, nam) * mo_ty_le)
            khac_cp = KHAC_CO_DINH_2023 * (1 + TANG_KHAC) ** (nam - 2023) * mo_ty_le + KHAC_BIEN_DOI * dt_tong
            khau_hao = KHAU_HAO['tttm' if tttm else 'mat_pho'] * mo_ty_le
            ln_gop = dt_tong - gia_von
            ln = ln_gop - phi_nt - phi_nq - luong - thue - khac_cp - khau_hao
            # giá trị cơ sở (không mùa vụ, không hiệu ứng mở mới)
            s0 = ty_trong_kenh(r, nam, 3)  # tháng 3: ngoài mùa mưa, không có Tết
            a0 = aov_kenh(r, nam, None)
            aov0 = sum(si * ai for si, ai in zip(s0, a0))
            dong.append({
                'thang': date(nam, thang, 1).isoformat(), 'nam': nam, 'quy': (thang - 1) // 3 + 1,
                'store_id': r.store_id, 'thanh_pho': 'TP.HCM',
                'don_tai_quan': don[0], 'don_nen_tang': don[1], 'don_online_rieng': don[2],
                'AOV_tai_quan': a[0], 'AOV_nen_tang': a[1], 'AOV_online_rieng': a[2],
                'ty_le_gia_von': TY_LE_GIA_VON, 'ty_le_phi_nen_tang': TY_LE_PHI_NEN_TANG,
                'ty_le_nhuong_quyen': TY_LE_NHUONG_QUYEN,
                'luong_VND': round(luong), 'thue_VND': round(thue), 'khac_VND': round(khac_cp),
                'khau_hao_VND': round(khau_hao),
                'DT_tai_quan': dt[0], 'DT_nen_tang': dt[1], 'DT_online_rieng': dt[2], 'DT_tong': dt_tong,
                'tong_don': sum(don), 'gia_von_VND': round(gia_von), 'phi_nen_tang_VND': round(phi_nt),
                'phi_nhuong_quyen_VND': round(phi_nq), 'loi_nhuan_gop': None, 'LN_van_hanh_mo_hinh': None,
                'bien_LN_van_hanh': None, 'AOV_tong': None, 'ty_trong_DT_online': None,
                'phien_ban': PHIEN_BAN, 'nguon_dong_van_hanh': CAC_NAM_THONG_SO.index(nam) + 2,
                'bien_LN_gop': None, 'nguon_tep': NGUON_TEP,
                'ngay_mo': r.ngay_mo.isoformat() if r.ngay_mo else '',
                'don_co_so': round(kb.k_hcm * p_nam * cau_truc / aov0),
                'AOV_co_so_VND': round(aov0), 'ty_le_gia_von_co_so': TY_LE_GIA_VON,
                'ty_le_nen_tang': round(s0[1], 6), 'ty_le_online_rieng': round(s0[2], 6),
                'luong_co_so_VND': round(LUONG_CO_DINH[nam]),
                'thue_co_so_VND': round(thue_co_so(r, nam)),
                'khac_co_so_VND': round(KHAC_CO_DINH_2023 * (1 + TANG_KHAC) ** (nam - 2023)),
                'khau_hao_co_so_VND': KHAU_HAO['tttm' if tttm else 'mat_pho'],
                'nguon_dong_cua_hang': int(r.dong_trong_dim),
                'khu_vuc_gia_dinh': r.khu_vuc_gia_dinh, 'loai_vi_tri_gia_dinh': r.loai_vi_tri_gia_dinh,
                'co_so_vi_tri': CO_SO_VI_TRI,
                '_lan_can': t['lan_can'], '_vung_gia': r.vung_gia,
            })
    f = pd.DataFrame(dong)
    # Lợi nhuận và tỷ số tính lại từ các cột đã làm tròn, đúng công thức của DULIEUSACH.csv.
    f['loi_nhuan_gop'] = f['DT_tong'] - f['gia_von_VND']
    f['LN_van_hanh_mo_hinh'] = (f['loi_nhuan_gop'] - f['phi_nen_tang_VND'] - f['phi_nhuong_quyen_VND']
                                - f['luong_VND'] - f['thue_VND'] - f['khac_VND'] - f['khau_hao_VND'])
    f['bien_LN_van_hanh'] = (f['LN_van_hanh_mo_hinh'] / f['DT_tong']).round(6)
    f['bien_LN_gop'] = (f['loi_nhuan_gop'] / f['DT_tong']).round(6)
    f['AOV_tong'] = (f['DT_tong'] / f['tong_don']).round(2)
    f['ty_trong_DT_online'] = ((f['DT_nen_tang'] + f['DT_online_rieng']) / f['DT_tong']).round(6)
    return f


# ---------------------------------------------------------------- tổng hợp
def tong_nam(f: pd.DataFrame) -> pd.DataFrame:
    g = f.groupby('nam').agg(DT_tong=('DT_tong', 'sum'), tong_don=('tong_don', 'sum'),
                             LN_van_hanh=('LN_van_hanh_mo_hinh', 'sum'),
                             DT_nen_tang=('DT_nen_tang', 'sum'), DT_online_rieng=('DT_online_rieng', 'sum'),
                             cua_hang_thang=('store_id', 'size'), cua_hang_hoat_dong_trong_nam=('store_id', 'nunique'))
    g['cua_hang_cuoi_nam'] = f[f['thang'].str[5:7] == '12'].groupby('nam')['store_id'].nunique()
    g['cua_hang_binh_quan'] = g['cua_hang_thang'] / 12
    g['AOV'] = g['DT_tong'] / g['tong_don']
    g['bien_LN_van_hanh'] = g['LN_van_hanh'] / g['DT_tong']
    g['ty_trong_online'] = (g['DT_nen_tang'] + g['DT_online_rieng']) / g['DT_tong']
    g['DT_moi_cua_hang'] = g['DT_tong'] / g['cua_hang_binh_quan']
    g['don_moi_cua_hang_ngay'] = g['tong_don'] / g['cua_hang_thang'] / (365 / 12)
    return g


def do_nhay(dim: pd.DataFrame, f_co_so: pd.DataFrame) -> pd.DataFrame:
    """Đổi từng giả định một, giữ nguyên các giả định khác; đo doanh thu và lợi nhuận năm 2025."""
    kb = KICH_BAN['co_so']
    y = f_co_so[f_co_so['nam'] == 2025]
    dt0, ln0 = y['DT_tong'].sum(), y['LN_van_hanh_mo_hinh'].sum()
    rows = []

    def tong_2025(**thay):
        y2 = chay(dim, replace(kb, **thay))
        y2 = y2[y2['nam'] == 2025]
        return y2['DT_tong'].sum(), y2['LN_van_hanh_mo_hinh'].sum()

    for yeu_to, xau_nhan, xau, tot_nhan, tot in [
        ('Năm của mốc doanh thu 1.830 tỷ (cơ sở: năm 2023)', 'năm 2024', {'dt_2023': MOC_1830_TY / (1 + TANG_TRUONG_2024)},
         'năm 2023', {}),
        ('Hệ số năng suất TP.HCM (cơ sở 1,10)', '1,00', {'k_hcm': 1.00}, '1,20', {'k_hcm': 1.20}),
        ('Tăng trưởng doanh thu KFC VN 2025 (cơ sở +8%)', '+4%', {'tang_truong_2025': 0.04},
         '+12%', {'tang_truong_2025': 0.12}),
        ('Số cửa hàng toàn quốc (cơ sở 230 năm 2025)', '+6%', {'he_so_so_cua_hang': 1.06},
         '−6%', {'he_so_so_cua_hang': 0.94}),
        ('Ngày đóng Lotte Him Lam, Crescent Mall (cơ sở 1/2025)', 'đã đóng trước 2023',
         {'ngay_dong_q7': date(2023, 1, 1)}, 'vẫn mở hết 2025', {'ngay_dong_q7': None}),
    ]:
        (dx, lx), (dt_t, lt) = tong_2025(**xau), tong_2025(**tot)
        rows.append({'yeu_to': yeu_to, 'gia_tri_xau': xau_nhan, 'gia_tri_tot': tot_nhan,
                     'DT_xau': dx, 'DT_tot': dt_t, 'LN_xau': lx, 'LN_tot': lt})
    for yeu_to, xau_nhan, tot_nhan, delta in [
        ('Giá vốn (cơ sở 35% doanh thu)', '38%', '32%', 0.03 * dt0),
        ('Phí nền tảng giao hàng (cơ sở 22%)', '25%', '18%', None),
        ('Phí nhượng quyền (cơ sở 5%)', '6%', '3%', None),
        ('Tiền thuê mặt bằng (cơ sở)', '+20%', '−20%', 0.20 * y['thue_VND'].sum()),
        ('Lương (cơ sở)', '+10%', '−10%', 0.10 * y['luong_VND'].sum()),
    ]:
        if yeu_to.startswith('Phí nền tảng'):
            xau_d, tot_d = 0.03 * y['DT_nen_tang'].sum(), 0.04 * y['DT_nen_tang'].sum()
        elif yeu_to.startswith('Phí nhượng quyền'):
            xau_d, tot_d = 0.01 * dt0, 0.02 * dt0
        else:
            xau_d = tot_d = delta
        rows.append({'yeu_to': yeu_to, 'gia_tri_xau': xau_nhan, 'gia_tri_tot': tot_nhan,
                     'DT_xau': dt0, 'DT_tot': dt0, 'LN_xau': ln0 - xau_d, 'LN_tot': ln0 + tot_d})
    out = pd.DataFrame(rows)
    for c in ['DT_xau', 'DT_tot', 'LN_xau', 'LN_tot']:
        out[c.replace('_xau', '_xau_ty').replace('_tot', '_tot_ty')] = (out.pop(c) / 1e9).round(1)
    out['bien_do_LN_ty'] = (out['LN_tot_ty'] - out['LN_xau_ty']).round(1)
    out.insert(1, 'DT_co_so_ty', round(dt0 / 1e9, 1))
    out.insert(2, 'LN_co_so_ty', round(ln0 / 1e9, 1))
    return out.sort_values('bien_do_LN_ty', ascending=False, ignore_index=True)


def bang_gia_dinh() -> pd.DataFrame:
    N = [
        ('Toàn quốc', 'Doanh thu thuần KFC Việt Nam 2023', '1.830 (cơ sở, cao); 1.697 (thấp)', 'tỷ VND',
         'Vietdata qua VietnamFinance, VietTimes, VnBusiness, Thương Trường (4/2026): năm 2023 khoảng 1.830 tỷ, lỗ 23 tỷ',
         'Trung bình',
         'Một bài khác gán 1.830 tỷ cho năm 2024; kịch bản thấp theo cách đọc này (2023 = 1.830 / 1,0782).'),
        ('Toàn quốc', 'Tăng trưởng doanh thu 2024', '+7,82%', '%', 'VietnamFinance (4/2026); bài khác ghi "gần 8%"',
         'Trung bình', 'Suy ra doanh thu 2024 khoảng 1.973 tỷ.'),
        ('Toàn quốc', 'Tăng trưởng doanh thu 2025', '+4% / +8% / +12%', '%', 'Giả định (chưa có số công bố)',
         'Thấp', 'Kịch bản thấp / cơ sở / cao; số cửa hàng tăng khoảng 10%.'),
        ('Toàn quốc', 'Số cửa hàng bình quân năm 2023 / 2024 / 2025', '185 / 209 / 230', 'cửa hàng',
         'Ước tính: 218 cuối 2024 (VCCI 5/2025); cửa hàng thứ 250 khoảng giữa 2026; nhịp cấp mã KFCVN; '
         'có tính cửa hàng đóng', 'Trung bình',
         'Kịch bản thấp ×1,06, cao ×0,94. Q&Me đếm thấp hơn (145 năm 2023, 172 năm 2025).'),
        ('TP.HCM', 'Hệ số năng suất cửa hàng TP.HCM', '1,00 / 1,10 / 1,20', 'lần',
         'Giả định: đô thị đông dân, thu nhập cao hơn bình quân; KFC không công bố', 'Thấp', ''),
        ('TP.HCM', 'Danh sách cửa hàng', '88 bản ghi (84 còn hoạt động)', 'cửa hàng',
         'API công khai kfcvietnam.com.vn, lấy 15/12/2026', 'Cao', 'Ranh giới trước 1/7/2025.'),
        ('TP.HCM', 'Ngày mở cửa hàng mở từ 2023', 'nội suy theo mã KFCVN', 'ngày',
         'Mốc: Emart Sala 3/11/2022; mini go! Nhơn Trạch 20/4/2023; mini go! Hòa Thành 10/10/2023; '
         'Co.opXtra Tạ Quang Bửu 15/11/2024; nhà hàng thứ 250 giữa 2026', 'Trung bình', 'Sai số khoảng ±3 tháng.'),
        ('TP.HCM', 'Cửa hàng có cờ shutdown', '0009, 0118 đóng trước 2023; 0058, 0113 đóng từ 1/2025', '',
         'API kfcvietnam.com.vn (cờ shutdown); ngày đóng là giả định', 'Thấp', 'Kịch bản thấp/cao đổi ngày đóng.'),
        ('Cửa hàng', 'Hệ số vùng', 'Trung tâm 1,30; Nội thành 1,08; Ngoại vi 1,00; Huyện 0,85', 'lần', 'Giả định', 'Thấp',
         'Trung tâm: Quận 1, 3. Nội thành: Quận 4, 5, 6, 8, 10, 11, Phú Nhuận, Bình Thạnh, Tân Bình. '
         'Huyện: Hóc Môn, Củ Chi, Bình Chánh, Nhà Bè. Còn lại: Ngoại vi.'),
        ('Cửa hàng', 'Hệ số loại vị trí', 'TTTM 0,95; Văn phòng 1,05; Gần trường 1,05; Khu dân cư 1,00', 'lần',
         'Giả định', 'Thấp', 'Gần trường: trong 1,2 km quanh 10 cụm đại học (tọa độ gần đúng).'),
        ('Cửa hàng', 'Ăn chia khách', '−5% cho mỗi KFC khác trong 1,5 km', '%', 'Giả định', 'Thấp',
         'Tính lại mỗi tháng theo cửa hàng đang mở.'),
        ('Cửa hàng', 'Cửa hàng mới', 'tháng mở 1,10; tháng 2–3: 1,05; tháng 4–12: 0,93', 'lần', 'Giả định', 'Thấp', ''),
        ('Mùa vụ', 'Hệ số tháng', 'T1 1,00 … T6 1,05; T7 1,06; T12 1,06; T3 0,95; T10 0,95', 'lần', 'Giả định',
         'Thấp', 'Chuẩn hóa bình quân năm = 1.'),
        ('Mùa vụ', 'Tết Nguyên đán', '30 Tết–mùng 5: 0,55; mùng 6–10: 0,85; 10 ngày cận Tết: 1,12', 'lần',
         'Giả định; ngày Tết 22/1/2023, 10/2/2024, 29/1/2025', 'Thấp',
         'Tháng có Tết: đơn giao hàng ×1,08, AOV ×1,04. Tháng 5–11 (mùa mưa): đơn giao hàng ×1,05.'),
        ('Kênh', 'Tỷ trọng đơn tại quán / nền tảng / online riêng', '2023: 60/29/11; 2024: 57/31/12; 2025: 54/33/13',
         '%', 'Insight Asia 2026: hơn 47% đơn đồ ăn nhanh qua nền tảng giao hàng; Momentum Works: giao đồ ăn +26% năm 2024',
         'Trung bình', 'TTTM: nền tảng ×0,65, online ×0,6; cửa hàng không nhận đặt web: online = 0.'),
        ('Kênh', 'AOV chưa VAT 2025 (tại quán / nền tảng / online)', '118.000 / 142.000 / 158.000', 'VND/đơn',
         'Q&Me 2025: 144.500 VND/hóa đơn; Insight Asia 2026: 135.000 VND/lượt (đã gồm VAT)', 'Trung bình',
         'AOV 2023, 2024 thấp hơn khoảng 6% và 3%. Trung tâm ×1,03; huyện ×0,96; tại quán trong TTTM ×1,04.'),
        ('Chi phí', 'Giá vốn (nguyên liệu, bao bì)', '35%', '% doanh thu',
         'MISA: tham chiếu 28–35%; iPOS: 44,8% doanh nghiệp F&B có chi phí nguyên liệu từ 30% giá bán', 'Trung bình', ''),
        ('Chi phí', 'Phí nền tảng giao hàng', '22%', '% doanh thu nền tảng',
         'GrabFood thu 20–30% (Báo Pháp Luật, Sapo); khoảng 25% ở TP.HCM (Sài Gòn Times)', 'Trung bình',
         'Giả định chuỗi lớn đàm phán được mức thấp hơn mức niêm yết.'),
        ('Chi phí', 'Phí nhượng quyền trả Yum!', '5%', '% doanh thu',
         'Giả định; tham chiếu Yum China trả 3% doanh thu hệ thống (10-K)', 'Thấp', 'Không có số công bố cho Việt Nam.'),
        ('Chi phí', 'Lương 2023 / 2024 / 2025', '85 / 88 / 93 triệu cố định + 8% doanh thu', 'VND/tháng',
         'Lương tối thiểu vùng I 4,68 triệu (đến 6/2024), 4,96 triệu từ 7/2024 (NĐ 74/2024)', 'Trung bình', ''),
        ('Chi phí', 'Thuê mặt bằng mặt phố 2023', 'Trung tâm 190; Nội thành 110; Ngoại vi 85; Huyện 60', 'triệu VND/tháng',
         'Giá rao batdongsan.com.vn (Q1 80–500 triệu; Q3 68–600 triệu; Gò Vấp 130 triệu cho 512 m²); '
         'CBRE Q2/2024: bán lẻ khu trung tâm gần 280 USD/m²/tháng, +18,5%',
         'Thấp', 'Tăng 4%/năm. TTTM: 12% doanh thu, tối thiểu 80 triệu.'),
        ('Chi phí', 'Chi phí khác', '30 triệu (+3%/năm) + 6,5% doanh thu', 'VND/tháng',
         'Giả định: điện nước, vật tư, sửa chữa, phí thanh toán, khuyến mãi đồng tài trợ trên app', 'Thấp', ''),
        ('Chi phí', 'Khấu hao', '50 triệu (mặt phố); 40 triệu (TTTM)', 'VND/tháng',
         'Giả định: đầu tư 4–5 tỷ/cửa hàng, khấu hao 8–10 năm', 'Thấp', ''),
        ('Menu', 'Cơ cấu doanh thu theo món trong từng kênh', '26 món; tỷ trọng riêng cho tại quán / nền tảng / online',
         '% doanh thu kênh', 'Theo bộ menu 2023–2025 của dự án; KFC không công bố cơ cấu món. '
         'Q&Me: 85% combo trong mẫu 400 hóa đơn là gà', 'Thấp',
         'Không thêm nhiễu ngẫu nhiên; tổng doanh thu các món khớp đúng doanh thu từng kênh.'),
        ('Menu', 'Hệ số mùa vụ theo nhóm món', 'Combo ×1,07 tháng 11–2; món phụ ×1,07 tháng 6–8', 'lần',
         'Theo bộ menu 2023–2025 của dự án', 'Thấp', 'Chỉ đổi cơ cấu món trong tháng, không đổi doanh thu.'),
        ('Menu', 'Giá niêm yết', 'Bảng giá chốt 14/12/2026, dùng cho cả 2023–2025', 'VND/món',
         'kfcvietnam.com.vn', 'Trung bình',
         'Giá các năm trước có thể thấp hơn, nên số lượng 2023–2024 có thể thấp hơn thực tế vài phần trăm.'),
        ('Năm 2026', 'Phạm vi bộ 2026', 'Tháng 1–6/2026, kịch bản cơ sở', '',
         'Cùng mô hình và cùng giả định với 2023–2025, trừ các dòng năm 2026 dưới đây', '',
         'Mô hình chạy đủ 12 tháng để chuẩn hóa mùa vụ và cấu trúc cửa hàng, rồi chỉ xuất 6 tháng đầu.'),
        ('Năm 2026', 'Tăng trưởng doanh thu KFC Việt Nam 2026', '+8%', '%',
         'Giả định bằng kịch bản cơ sở 2025; chưa có số công bố', 'Thấp', ''),
        ('Năm 2026', 'Số cửa hàng bình quân toàn quốc 2026', '250', 'cửa hàng',
         'Nhà hàng thứ 250 (KFCVN0336, 47 Hoàng Diệu 2) khoảng giữa 2026', 'Trung bình',
         'Doanh thu bình quân mỗi cửa hàng toàn quốc giảm khoảng 0,6% so với 2025.'),
        ('Năm 2026', 'Cửa hàng TP.HCM mở trong 6 tháng đầu 2026', '7 cửa hàng: KFCVN0326, 0327, 0328, 0330, 0332, 0333, 0336',
         'cửa hàng', 'API kfcvietnam.com.vn; ngày mở nội suy theo mã KFCVN', 'Trung bình', 'Sai số khoảng ±3 tháng.'),
        ('Năm 2026', 'Tết Nguyên đán 2026', '17/2/2026', 'ngày', 'Âm lịch', 'Cao', 'Cùng hệ số ngày Tết như các năm trước.'),
        ('Năm 2026', 'Tỷ trọng đơn tại quán / nền tảng / online riêng 2026', '51 / 35 / 14', '%',
         'Nối xu hướng 2023–2025: tại quán −3 điểm, nền tảng +2 điểm, online +1 điểm mỗi năm', 'Thấp', ''),
        ('Năm 2026', 'AOV chưa VAT 2026 (tại quán / nền tảng / online)', '121.500 / 146.300 / 162.700', 'VND/đơn',
         '+3% so với 2025, như mức tăng 2024–2025', 'Thấp', 'Giá niêm yết dùng cho số lượng món vẫn là bảng giá 14/12/2026.'),
        ('Năm 2026', 'Lương cố định 2026', '100 triệu + 8% doanh thu', 'VND/tháng',
         'Lương tối thiểu vùng I 5,31 triệu từ 1/1/2026 (NĐ 293/2025), tăng 7,1% so với 4,96 triệu', 'Trung bình',
         '93 triệu × 5,31 / 4,96, làm tròn.'),
    ]
    return pd.DataFrame(N, columns=['nhom', 'tham_so', 'gia_tri', 'don_vi', 'nguon', 'do_tin_cay', 'ghi_chu'])


def thong_so_nam(kb: KichBan) -> pd.DataFrame:
    rows = []
    for nam in CAC_NAM_THONG_SO:
        dt = dt_toan_quoc(nam, kb)
        so_ch = SO_CH_TOAN_QUOC[nam] * kb.he_so_so_cua_hang
        rows.append({'nam': nam, 'DT_toan_quoc_VND': round(dt), 'so_cua_hang_toan_quoc_bq': so_ch,
                     'DT_bq_cua_hang_thang_VND': round(dt / so_ch / 12), 'he_so_TPHCM': kb.k_hcm,
                     'ty_trong_don_tai_quan': TY_TRONG_DON[nam][0], 'ty_trong_don_nen_tang': TY_TRONG_DON[nam][1],
                     'ty_trong_don_online_rieng': TY_TRONG_DON[nam][2], 'AOV_tai_quan': AOV[nam][0],
                     'AOV_nen_tang': AOV[nam][1], 'AOV_online_rieng': AOV[nam][2],
                     'ty_le_gia_von': TY_LE_GIA_VON, 'ty_le_phi_nen_tang': TY_LE_PHI_NEN_TANG,
                     'ty_le_nhuong_quyen': TY_LE_NHUONG_QUYEN, 'luong_co_dinh_VND': LUONG_CO_DINH[nam],
                     'ngay_Tet': TET[nam].isoformat(), 'kich_ban': kb.ten})
    return pd.DataFrame(rows)


# Cơ cấu món: tỷ trọng doanh thu bình quân của 26 món trong từng kênh và hệ số mùa vụ theo nhóm món,
# lấy theo bộ menu 2023–2025 của dự án (script tạo menu trong thư mục Script). KFC không công bố cơ cấu món.
MENU_TY_TRONG = {
    'tai_quan': {'M001': 0.0741, 'M002': 0.0372, 'M003': 0.0212, 'M004': 0.0370, 'M005': 0.0424, 'M006': 0.0264,
                 'M007': 0.0467, 'M008': 0.0365, 'M009': 0.0312, 'M010': 0.0574, 'M011': 0.0313, 'M012': 0.0260,
                 'M013': 0.0365, 'M014': 0.0260, 'M015': 0.0259, 'M016': 0.0408, 'M017': 0.0525, 'M018': 0.0233,
                 'M019': 0.0232, 'M020': 0.0234, 'M021': 0.0680, 'M022': 0.0511, 'M023': 0.0384, 'M024': 0.0384,
                 'M025': 0.0382, 'M026': 0.0467},
    'nen_tang': {'M001': 0.0595, 'M002': 0.0299, 'M003': 0.0171, 'M004': 0.0299, 'M005': 0.0342, 'M006': 0.0213,
                 'M007': 0.0393, 'M008': 0.0304, 'M009': 0.0262, 'M010': 0.0479, 'M011': 0.0261, 'M012': 0.0218,
                 'M013': 0.0305, 'M014': 0.0219, 'M015': 0.0217, 'M016': 0.0257, 'M017': 0.0329, 'M018': 0.0146,
                 'M019': 0.0147, 'M020': 0.0147, 'M021': 0.1067, 'M022': 0.0800, 'M023': 0.0600, 'M024': 0.0601,
                 'M025': 0.0598, 'M026': 0.0734},
    'online_rieng': {'M001': 0.0583, 'M002': 0.0292, 'M003': 0.0166, 'M004': 0.0292, 'M005': 0.0335, 'M006': 0.0208,
                     'M007': 0.0422, 'M008': 0.0328, 'M009': 0.0282, 'M010': 0.0517, 'M011': 0.0281, 'M012': 0.0234,
                     'M013': 0.0328, 'M014': 0.0234, 'M015': 0.0235, 'M016': 0.0274, 'M017': 0.0353, 'M018': 0.0157,
                     'M019': 0.0156, 'M020': 0.0157, 'M021': 0.1009, 'M022': 0.0759, 'M023': 0.0568, 'M024': 0.0568,
                     'M025': 0.0565, 'M026': 0.0696},
}
MENU_NHOM = ['Burger - cơm - mì Ý', 'Combo', 'Gà rán - gà quay', 'Món phụ']
# Hệ số theo tháng, cùng thứ tự MENU_NHOM: combo cao dịp Tết (tháng 11–2), món phụ cao mùa hè (tháng 6–8).
MENU_MUA_VU = {
    1: (0.971, 1.067, 0.971, 0.942), 2: (0.971, 1.067, 0.971, 0.944), 3: (1.018, 0.974, 1.021, 0.993),
    4: (1.020, 0.973, 1.019, 0.993), 5: (1.017, 0.978, 1.016, 0.994), 6: (1.005, 0.962, 1.005, 1.074),
    7: (1.002, 0.962, 1.006, 1.077), 8: (1.007, 0.961, 1.004, 1.073), 9: (1.016, 0.975, 1.019, 0.996),
    10: (1.021, 0.973, 1.018, 0.992), 11: (0.970, 1.067, 0.970, 0.947), 12: (0.972, 1.067, 0.970, 0.943),
}
KENH_DT = {'tai_quan': 'DT_tai_quan', 'nen_tang': 'DT_nen_tang', 'online_rieng': 'DT_online_rieng'}


def chia_menu(f: pd.DataFrame) -> pd.DataFrame:
    """Chia doanh thu từng kênh của mỗi cửa hàng–tháng cho 26 món trong danh mục.

    Không thêm nhiễu ngẫu nhiên: cơ cấu món chỉ khác nhau theo kênh và tháng. Doanh thu món làm tròn đến đồng,
    phần dư dồn cho món có phần lẻ lớn nhất, nên tổng các món khớp đúng doanh thu kênh. Số lượng = doanh thu món
    / giá niêm yết, làm tròn. Kênh có doanh thu 0 (cửa hàng không nhận đặt qua web) không có dòng.
    """
    danh_muc = pd.read_csv(MENU_DIM, encoding='utf-8-sig')
    ma_mon = danh_muc['menu_id'].tolist()
    gia = danh_muc['gia_niem_yet_VND'].to_numpy(dtype=float)
    nhom = danh_muc['nhom_mon'].map({g: i for i, g in enumerate(MENU_NHOM)})
    assert nhom.notna().all(), 'Danh mục món có nhóm chưa có hệ số mùa vụ'
    nhom = nhom.to_numpy(dtype=int)
    rows = []
    for r in f.loc[:, ['thang', 'store_id', *KENH_DT.values()]].sort_values(['thang', 'store_id']).itertuples(index=False):
        thang = pd.Timestamp(r.thang)
        mua_vu = np.array(MENU_MUA_VU[thang.month])[nhom]
        for kenh, cot in KENH_DT.items():
            dt = int(round(getattr(r, cot)))
            if dt <= 0:
                continue
            w = np.array([MENU_TY_TRONG[kenh][m] for m in ma_mon]) * mua_vu
            le = dt * w / w.sum()
            dt_mon = np.floor(le).astype(np.int64)
            du = dt - int(dt_mon.sum())
            if du > 0:
                dt_mon[np.argsort(-(le - dt_mon))[:du]] += 1
            sl = np.where(dt_mon > 0, np.maximum(1, np.round(dt_mon / gia)), 0).astype(np.int64)
            for i, m in enumerate(ma_mon):
                rows.append((thang.strftime('%Y-%m-%d'), thang.year, (thang.month - 1) // 3 + 1, r.store_id, kenh, m,
                             int(sl[i]), int(gia[i]), round(dt_mon[i] / sl[i], 2) if sl[i] else float(gia[i]),
                             int(dt_mon[i]), round(dt_mon[i] / dt, 8)))
    return pd.DataFrame(rows, columns=['thang', 'nam', 'quy', 'store_id', 'kenh', 'menu_id', 'so_luong',
                                       'gia_niem_yet_VND', 'gia_ban_binh_quan_VND', 'doanh_thu_VND',
                                       'ty_trong_doanh_thu_kenh'])


def tao_dashboard(f: pd.DataFrame, dim: pd.DataFrame, menu: pd.DataFrame) -> None:
    cols = ['thang', 'nam', 'quy', 'store_id', 'luong_VND', 'thue_VND', 'khac_VND', 'khau_hao_VND',
            'DT_tai_quan', 'DT_nen_tang', 'DT_online_rieng', 'DT_tong', 'tong_don', 'gia_von_VND',
            'phi_nen_tang_VND', 'phi_nhuong_quyen_VND', 'loi_nhuan_gop', 'LN_van_hanh_mo_hinh', 'bien_LN_van_hanh']
    fact = f.loc[:, cols].copy()
    fact['thang'] = pd.to_datetime(fact['thang'])
    stores = f.loc[:, ['store_id', 'khu_vuc_gia_dinh', 'loai_vi_tri_gia_dinh']].drop_duplicates().sort_values('store_id')
    assert not stores['store_id'].duplicated().any()
    payload = {'fact': json.loads(fact.to_json(orient='records', date_format='iso')),
               'stores': json.loads(stores.to_json(orient='records')),
               # Dạng cột–dòng để file nhẹ hơn (khoảng 180 nghìn dòng); trang Menu đổi lại thành danh sách bản ghi.
               'menuFact': {'cot': menu.columns.tolist(), 'dong': json.loads(menu.to_json(orient='values'))},
               'menuDim': json.loads(pd.read_csv(MENU_DIM).to_json(orient='records'))}
    html = TEMPLATE.read_text(encoding='utf-8')
    assert html.count('menuFact=payload.menuFact||[]') == 1
    for cu, moi in [
        ('<title>KFC TP.HCM · Phân tích doanh thu</title>', '<title>KFC TP.HCM · Ước tính từ nguồn công khai</title>'),
        ('menuFact=payload.menuFact||[]',
         'menuFact=(m=>Array.isArray(m)?m:m.dong.map(d=>Object.fromEntries(m.cot.map((c,i)=>[c,d[i]]))))'
         '(payload.menuFact||[])'),
        ("'Khu vực Quận 1':'Q1',", "'Khu vực Quận 1':'Q1','Khu vực Hóc Môn':'HM','Khu vực Củ Chi':'CC',"
                                   "'Khu vực Bình Chánh':'BC','Khu vực Nhà Bè':'NB',"),
        # Bốn huyện ngoại thành hiển thị "Huyện …" thay vì "Quận …"
        ("return name.startsWith('Quận ')?name:'Quận '+name;",
         "return name.startsWith('Quận ')?name:(['Hóc Môn','Củ Chi','Bình Chánh','Nhà Bè','Cần Giờ'].includes(name)"
         "?'Huyện ':'Quận ')+name;"),
    ]:
        assert html.count(cu) >= 1, cu
        html = html.replace(cu, moi, 1)
    assert html.count('__PAYLOAD__') == 1
    html = html.replace('__PAYLOAD__', json.dumps(payload, ensure_ascii=False).replace('</', '<\\/'))
    DASHBOARD.write_text(html, encoding='utf-8')


def main() -> None:
    dim = phan_loai(pd.read_csv(RAW, encoding='utf-8-sig', dtype={'co_shutdown': str}))
    # Tệp Dim chỉ ghi cửa hàng TP.HCM cũ. Tệp nguồn đã bỏ cửa hàng tỉnh khác;
    # bước lọc này giữ lại phòng khi lấy lại danh sách từ API.
    trong_hcm = dim['pham_vi'] == 'TP.HCM cũ'
    dim['dong_trong_dim'] = 0
    dim.loc[trong_hcm, 'dong_trong_dim'] = list(range(2, int(trong_hcm.sum()) + 2))  # số dòng trong tệp Dim (dòng 1 là tiêu đề)

    kq = {k: chay(dim, kb) for k, kb in KICH_BAN.items()}
    f = kq['co_so']
    # 6 tháng đầu 2026: chạy cả năm (kịch bản cơ sở) rồi giữ tháng 1–6.
    f26 = chay(dim, KICH_BAN['co_so'], (NAM_MOI,))
    f26 = f26[f26['thang'] < date(NAM_MOI, THANG_CUOI_NAM_MOI + 1, 1).isoformat()].reset_index(drop=True)

    header = pd.read_csv(CLEAN, nrows=0, encoding='utf-8-sig').columns.tolist()
    thieu = [c for c in header if c not in f.columns]
    assert not thieu, thieu
    f[header].to_csv(OUT / 'KFC_HCM_UocTinh_2023_2025.csv', index=False, encoding='utf-8-sig')
    f26[header].to_csv(OUT / TEP_2026, index=False, encoding='utf-8-sig')

    kb0 = KICH_BAN['co_so']
    dim_out = dim[trong_hcm].copy()
    dim_out['ngay_mo_uoc_tinh'] = dim_out['ngay_mo'].map(lambda d: d.isoformat() if d else 'trước 2023')
    dim_out['ngay_dong_gia_dinh'] = dim_out['store_id'].map(
        lambda s: 'trước 2023' if s in DONG_TRUOC_2023 else (
            kb0.ngay_dong_q7.isoformat() if s in DONG_KHONG_RO else ''))
    dim_out['co_trong_bo_uoc_tinh'] = dim_out['store_id'].isin(f['store_id']).map({True: 'có', False: 'không'})
    dim_out['co_trong_bo_2026_T1_T6'] = dim_out['store_id'].isin(f26['store_id']).map({True: 'có', False: 'không'})

    def ghi_chu(s):
        return DONG_TRUOC_2023.get(s) or BAN_GHI_TRUNG.get(s) or (
            'Có cờ shutdown; ngày đóng không rõ, kịch bản cơ sở giả định từ 1/2025' if s in DONG_KHONG_RO else '')

    dim_out['ghi_chu'] = dim_out['store_id'].map(ghi_chu)
    dim_cols = ['store_id', 'ten_cua_hang', 'dia_chi', 'thanh_pho_api', 'vi_do', 'kinh_do', 'pham_vi',
                'khu_vuc_gia_dinh', 'vung_gia', 'loai_vi_tri_gia_dinh', 'truong_gan_nhat', 'km_toi_truong',
                'dat_online_web', 'trang_thai', 'ngay_mo_uoc_tinh', 'ngay_dong_gia_dinh', 'co_trong_bo_uoc_tinh',
                'co_trong_bo_2026_T1_T6', 'ghi_chu']
    dim_out[dim_cols].to_csv(OUT / 'Dim_CuaHang_KFC_HCM_UocTinh.csv', index=False, encoding='utf-8-sig')
    thong_so_nam(kb0).to_csv(OUT / NGUON_TEP, index=False, encoding='utf-8-sig')
    bang_gia_dinh().to_csv(OUT / 'GiaDinh_UocTinh_KFC_HCM.csv', index=False, encoding='utf-8-sig')

    tong = []
    for k, kb in KICH_BAN.items():
        g = tong_nam(kq[k]).reset_index()
        g.insert(0, 'kich_ban', kb.ten)
        tong.append(g)
    tong = pd.concat(tong, ignore_index=True)
    tong.round(4).to_csv(OUT / 'TongHop_KichBan_KFC_HCM.csv', index=False, encoding='utf-8-sig')
    dn = do_nhay(dim, f)
    dn.to_csv(OUT / 'DoNhay_KFC_HCM_2025.csv', index=False, encoding='utf-8-sig')
    menu = chia_menu(f)
    tong_kenh = f[list(KENH_DT.values())].to_numpy().round().sum()
    assert int(menu['doanh_thu_VND'].sum()) == int(tong_kenh), 'Doanh thu menu không khớp doanh thu kênh'
    menu.to_csv(OUT / 'Menu_KFC_HCM_UocTinh_2023_2025.csv', index=False, encoding='utf-8-sig')
    menu26 = chia_menu(f26)
    assert int(menu26['doanh_thu_VND'].sum()) == int(f26[list(KENH_DT.values())].to_numpy().round().sum()), \
        'Doanh thu menu 2026 không khớp doanh thu kênh'
    menu26.to_csv(OUT / MENU_2026, index=False, encoding='utf-8-sig')
    tao_dashboard(f, dim, menu)

    # Tóm tắt cho báo cáo
    hcm = dim[dim['pham_vi'] == 'TP.HCM cũ']
    print('Phạm vi:', dim['pham_vi'].value_counts().to_dict())
    print('Trạng thái TP.HCM cũ:', hcm['trang_thai'].value_counts().to_dict())
    print(tong[['kich_ban', 'nam', 'DT_tong', 'tong_don', 'LN_van_hanh', 'cua_hang_binh_quan', 'cua_hang_cuoi_nam',
                'AOV', 'bien_LN_van_hanh', 'ty_trong_online', 'DT_moi_cua_hang', 'don_moi_cua_hang_ngay']]
          .assign(DT_tong=lambda x: (x.DT_tong / 1e9).round(1), LN_van_hanh=lambda x: (x.LN_van_hanh / 1e9).round(1),
                  DT_moi_cua_hang=lambda x: (x.DT_moi_cua_hang / 1e9).round(2)).round(3).to_string())
    print(dn.to_string())
    h1 = pd.concat([f[(f['nam'] == NAM_MOI - 1) & (f['thang'] < f'{NAM_MOI - 1}-07-01')], f26])
    print('6 tháng đầu năm:')
    print(h1.groupby('nam').agg(DT_ty=('DT_tong', 'sum'), LN_ty=('LN_van_hanh_mo_hinh', 'sum'),
                                don=('tong_don', 'sum'), cua_hang=('store_id', 'nunique'))
          .assign(DT_ty=lambda x: (x.DT_ty / 1e9).round(1), LN_ty=lambda x: (x.LN_ty / 1e9).round(1)).to_string())


if __name__ == '__main__':
    main()
