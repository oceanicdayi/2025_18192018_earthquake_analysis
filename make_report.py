# -*- coding: utf-8 -*-
# 將震源參數＋兩張圖整合成單一 PDF（matplotlib PdfPages；中文字型 JhengHei）
import csv
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["font.family"] = ["Microsoft JhengHei", "sans-serif"]
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from PIL import Image

D = r"D:\01_工作進行中\18192018_event"
OUT = f"{D}\\18192018_event_report.pdf"

def pfile_header():
    txt = open(f"{D}\\18192018.P25", encoding="ascii", errors="replace").readline().rstrip()
    return txt

rows = list(csv.DictReader(open(f"{D}\\18192018_summary.csv", encoding="utf-8-sig")))
st_3 = [r for r in rows if float(r["intensity"]) >= 3]
st_2 = [r for r in rows if float(r["intensity"]) == 2]
n_all = len(rows)

pdf = PdfPages(OUT)

# ---- 第 1 頁：地震基本參數 ----
fig = plt.figure(figsize=(8.27, 11.69))  # A4
ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")   # 移除預設座標軸框與刻度
fig.text(.08, .93, "2025-06-19 M5.2 地震 — Pfile/Afile 分析報告", fontsize=20, weight="bold", color="#2f4d66")
fig.text(.08, .905, "事件檔 18192018（P25 / A25）", fontsize=11, color="#5c574d")
plt.hlines(.895, .08, .92, color="#5d8f8a", lw=2, transform=fig.transFigure)

param = [
    ("發震時間（UTC）", "2025-06-19 20:18:39.1"),
    ("臺灣當地時間（UTC+8）", "2025-06-20 04:18:39.1"),
    ("震央位置", "21°54.62′N, 119°55.21′E\n(21.910°N, 119.920°E)"),
    ("震央描述", "臺灣西南方海域\n（美國地質調查所同秒事件：21.96N/119.79E, mb 4.9）"),
    ("震源深度", "44.13 km"),
    ("芮氏規模", "5.2 (ML，pfile)"),
    ("記錄測站數", "201 站（震度 ≥1 共 49 站）"),
    ("最大震度", "震度 3 × 1 站：EOSA（PGA 8.5 gal）"),
    ("震度 2 測站", "HEN, D106, SMS, SCL, WCHH"),
    ("資料檔", "18192018.P25（定位報告，18 KB）\n18192018.A25（波形，446 站 × 3 分量 × 500 s @ 100 Hz）"),
    ("分析方法", "obspy 讀檔 → 震度≥1 站 Ch1 切窗（P 前 5 s ∼ 後 40 s）\n"
                 "→ count→gal（×3.1153⁻⁴）→ 兩次積分＋1 Hz 高通＝位移\n"
                 "→ P 檢核與 Pd(3s)"),
]
y = .86
for k, v in param:
    n = v.count("\n") + 1
    fig.text(.08, y, k, fontsize=11.5, weight="bold", color="#4a6d8c", va="top")
    fig.text(.36, y, v, fontsize=10.5, va="top", linespacing=1.5)
    y -= .042 + .026*(n-1)
fig.text(.08, y-.01, "報告同時發佈：github.com/oceanicdayi/2025_18192018_earthquake_analysis", fontsize=9, color="#5c574d")

# ---- 第 2 頁：震央位置圖 ----
fig2 = plt.figure(figsize=(8.27, 11.02))
im = Image.open(f"{D}\\18192018_map.png")
ax = fig2.add_axes([0, .04, 1, .92]); ax.axis("off")
ax.imshow(im)
fig2.text(.5, .015, "測站位置由 pfile 之距離與方位角反推（方位＝震央→測站）；灰點＝無震度報告站", ha="center", fontsize=9, color="#5c574d")

# ---- 第 3 頁：紀錄剖面 ----
fig3 = plt.figure(figsize=(8.27, 11.02))
im3 = Image.open(f"{D}\\18192018_record_section.png")
ax = fig3.add_axes([0, .03, 1, .95]); ax.axis("off")
ax.imshow(im3)
fig3.text(.5, .005, "垂直向加速度（Ch1）、振幅正規化；P 波走時曲線由近至遠清晰可辨", ha="center", fontsize=9, color="#5c574d")

# ---- 第 4 頁：測站表（震度 ≥1，Pd 含）----
fig4 = plt.figure(figsize=(8.27, 11.69))
ax = fig4.add_axes([.06, .04, .88, .87]); ax.axis("off")
ax.set_title("震度 ≥1 測站一覽表（pfile + Pd 估計）", fontsize=14, weight="bold", pad=18)
cols = ["測站", "PGA (gal)", "震度", "P 到時 (UTC)", "Pd 3s (m)"]
cell = [[r["station"], r["PGA_gal"], r["intensity"], r["P_time"][11:19],
         f'{float(r["Pd_3s_m"]):.4f}' if r["Pd_3s_m"] else "-"] for r in rows]
tb = ax.table(cellText=cell, colLabels=cols, loc="upper center", cellLoc="center")
tb.auto_set_font_size(False); tb.set_fontsize(7.5)
tb.scale(1, 1.15)
for (ri, ci), c in tb.get_celld().items():
    if ri == 0:
        c.set_facecolor("#dce7f2"); c.set_text_props(weight="bold", color="#2f4d66")
pdf.savefig(fig); pdf.savefig(fig2); pdf.savefig(fig3); pdf.savefig(fig4)
inf = pdf.infodict()
inf["Title"] = "2025-06-19 M5.2 18192018 Pfile/Afile Report"
inf["Author"] = "Da-Yi Chen"
pdf.close()
import os
print(OUT, os.path.getsize(OUT))
