"""Tạo bộ menu mô phỏng theo tháng–cửa hàng–kênh–món từ doanh thu theo kênh.

Cách dùng (chạy từ thư mục gốc dự án):
    python Script/tao_menu_mo_phong.py CSV_KhongDocTuDong/DataTest/Data_2019_2022.csv CSV_KhongDocTuDong/DataTest/Menu_2019_2022.csv

Tệp nguồn cần các cột: thang, store_id, DT_tai_quan, DT_nen_tang, DT_online_rieng.
Danh mục món đọc từ CSV_DangSuDung/DataMenuMoPhong/Dim_Menu_MoPhong.csv.

Phương pháp (giống README của DataMenuMoPhong):
- Doanh thu từng kênh được chia cho 26 món theo trọng số cơ sở của kênh.
- Trọng số nhân thêm hệ số mùa vụ theo nhóm món và tháng, cộng nhiễu ngẫu nhiên (seed cố định).
- Doanh thu món làm tròn đến đồng; phần dư dồn cho món có phần lẻ lớn nhất,
  nên tổng doanh thu menu khớp chính xác doanh thu nguồn theo từng tháng, cửa hàng, kênh.
- Số lượng = doanh thu món / giá niêm yết, làm tròn; giá bán bình quân = doanh thu món / số lượng.
Trọng số cơ sở và hệ số mùa vụ lấy từ bộ menu 2023–2025 (Fact_Menu_Thang_MoPhong.csv).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT = Path(__file__).resolve().parents[1]
DIM_MENU = PROJECT / "CSV_DangSuDung" / "DataMenuMoPhong" / "Dim_Menu_MoPhong.csv"
SEED = 20261215
NOISE_SD = 0.09

CHANNELS = {"tai_quan": "DT_tai_quan", "nen_tang": "DT_nen_tang", "online_rieng": "DT_online_rieng"}

# Tỷ trọng doanh thu bình quân của từng món trong mỗi kênh (bộ menu 2023–2025).
BASE = {
    "tai_quan": {"M001": 0.0741, "M002": 0.0372, "M003": 0.0212, "M004": 0.0370, "M005": 0.0424, "M006": 0.0264, "M007": 0.0467, "M008": 0.0365, "M009": 0.0312, "M010": 0.0574, "M011": 0.0313, "M012": 0.0260, "M013": 0.0365, "M014": 0.0260, "M015": 0.0259, "M016": 0.0408, "M017": 0.0525, "M018": 0.0233, "M019": 0.0232, "M020": 0.0234, "M021": 0.0680, "M022": 0.0511, "M023": 0.0384, "M024": 0.0384, "M025": 0.0382, "M026": 0.0467},
    "nen_tang": {"M001": 0.0595, "M002": 0.0299, "M003": 0.0171, "M004": 0.0299, "M005": 0.0342, "M006": 0.0213, "M007": 0.0393, "M008": 0.0304, "M009": 0.0262, "M010": 0.0479, "M011": 0.0261, "M012": 0.0218, "M013": 0.0305, "M014": 0.0219, "M015": 0.0217, "M016": 0.0257, "M017": 0.0329, "M018": 0.0146, "M019": 0.0147, "M020": 0.0147, "M021": 0.1067, "M022": 0.0800, "M023": 0.0600, "M024": 0.0601, "M025": 0.0598, "M026": 0.0734},
    "online_rieng": {"M001": 0.0583, "M002": 0.0292, "M003": 0.0166, "M004": 0.0292, "M005": 0.0335, "M006": 0.0208, "M007": 0.0422, "M008": 0.0328, "M009": 0.0282, "M010": 0.0517, "M011": 0.0281, "M012": 0.0234, "M013": 0.0328, "M014": 0.0234, "M015": 0.0235, "M016": 0.0274, "M017": 0.0353, "M018": 0.0157, "M019": 0.0156, "M020": 0.0157, "M021": 0.1009, "M022": 0.0759, "M023": 0.0568, "M024": 0.0568, "M025": 0.0565, "M026": 0.0696},
}

# Hệ số mùa vụ theo tháng và nhóm món (bộ menu 2023–2025): Combo cao dịp Tết (11–2), món phụ cao mùa hè (6–8).
GROUPS = ["Burger - cơm - mì Ý", "Combo", "Gà rán - gà quay", "Món phụ"]
SEASON = {
    1: (0.971, 1.067, 0.971, 0.942), 2: (0.971, 1.067, 0.971, 0.944), 3: (1.018, 0.974, 1.021, 0.993),
    4: (1.020, 0.973, 1.019, 0.993), 5: (1.017, 0.978, 1.016, 0.994), 6: (1.005, 0.962, 1.005, 1.074),
    7: (1.002, 0.962, 1.006, 1.077), 8: (1.007, 0.961, 1.004, 1.073), 9: (1.016, 0.975, 1.019, 0.996),
    10: (1.021, 0.973, 1.018, 0.992), 11: (0.970, 1.067, 0.970, 0.947), 12: (0.972, 1.067, 0.970, 0.943),
}


def allocate(total, weights):
    """Chia một số tiền nguyên theo trọng số, tổng các phần bằng đúng tổng ban đầu."""
    raw = total * weights
    parts = np.floor(raw).astype(np.int64)
    remainder = int(round(total)) - int(parts.sum())
    if remainder > 0:
        parts[np.argsort(-(raw - parts))[:remainder]] += 1
    return parts


def build(source: Path) -> pd.DataFrame:
    src = pd.read_csv(source, encoding="utf-8-sig")
    missing = [c for c in ["thang", "store_id", *CHANNELS.values()] if c not in src.columns]
    if missing:
        raise SystemExit(f"Tệp nguồn thiếu cột: {', '.join(missing)}")
    dim = pd.read_csv(DIM_MENU, encoding="utf-8-sig")
    menu_ids = dim["menu_id"].tolist()
    prices = dim["gia_niem_yet_VND"].to_numpy(dtype=float)
    group_idx = dim["nhom_mon"].map({g: i for i, g in enumerate(GROUPS)}).to_numpy()
    if np.isnan(group_idx.astype(float)).any():
        raise SystemExit("Dim_Menu_MoPhong.csv có nhóm món chưa có hệ số mùa vụ.")
    group_idx = group_idx.astype(int)

    rng = np.random.default_rng(SEED)
    src = src.sort_values(["thang", "store_id"]).reset_index(drop=True)
    rows = []
    for rec in src.itertuples(index=False):
        month = pd.Timestamp(rec.thang)
        season = np.array(SEASON[month.month])[group_idx]
        for kenh, col in CHANNELS.items():
            revenue = float(getattr(rec, col))
            base = np.array([BASE[kenh][m] for m in menu_ids])
            w = base * season * np.exp(rng.normal(0, NOISE_SD, len(menu_ids)))
            w = w / w.sum()
            item_rev = allocate(revenue, w)
            qty = np.where(item_rev > 0, np.maximum(1, np.round(item_rev / prices)), 0).astype(np.int64)
            avg_price = np.where(qty > 0, item_rev / np.maximum(qty, 1), prices)
            share = item_rev / revenue if revenue else np.zeros(len(menu_ids))
            for i, menu_id in enumerate(menu_ids):
                rows.append((month.strftime("%Y-%m-%d"), month.year, (month.month - 1) // 3 + 1, rec.store_id, kenh,
                             menu_id, int(qty[i]), int(prices[i]), round(float(avg_price[i]), 2),
                             int(item_rev[i]), round(float(share[i]), 8)))
    return pd.DataFrame(rows, columns=[
        "thang", "nam", "quy", "store_id", "kenh", "menu_id", "so_luong_mo_phong", "gia_niem_yet_VND",
        "gia_ban_binh_quan_mo_phong_VND", "doanh_thu_mo_phong_VND", "ty_trong_doanh_thu_kenh_mo_phong"])


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    menu = build(source)
    menu.to_csv(out, index=False, encoding="utf-8-sig", lineterminator="\r\n")
    print(f"Đã tạo {out} · {len(menu):,} dòng · {menu['doanh_thu_mo_phong_VND'].sum() / 1e9:,.2f} tỷ VND")


if __name__ == "__main__":
    main()
