# -*- coding: utf-8 -*-
# 震央位置圖 + 各站位置（pfile dist/azimuth 反推）+ 震度著色
# 與紀錄剖面圖（波形按距離排列、P 對齊）
import json, csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from obspy import UTCDateTime

D = r"D:\01_工作進行中\18192018_event"

# ---- 震央（pfile 首行）：度分格式 ----
lat_d, lat_m = 21, 54.62
lon_d, lon_m = 119, 55.21
epi_lat = lat_d + lat_m/60
epi_lon = -(lon_d + lon_m/60)   # 台灣以東才用正；此事件在 119.9E 直接用正值
epi_lat, epi_lon = 21 + 54.62/60, 119 + 55.21/60
depth_km = 44.13
mag = 5.2

# ---- 測站：dist(6:11) az(11:15) 震度/PGA 取自已產 CSV ----
rows = list(csv.DictReader(open(f"{D}\\18192018_summary.csv", encoding="utf-8-sig")))
try:
    int_map = {r["station"]: int(float(r["intensity"])) for r in rows}
    pga_map = {r["station"]: float(r["PGA_gal"]) for r in rows}
    p_map   = {r["station"]: r["P_time"] for r in rows}
except FileNotFoundError:
    int_map, pga_map, p_map = {}, {}, {}

stn = []
with open(f"{D}\\18192018.P25", encoding="ascii", errors="replace") as f:
    for i, ln in enumerate(f):
        if i == 0: continue
        ln = ln.rstrip("\r\n")
        if len(ln) < 24: continue
        name = ln[:5].strip()
        try:
            dist = float(ln[6:11]); az = float(ln[11:15])
        except ValueError:
            continue
        stn.append((name, dist, az))
print(f"stations with dist/az: {len(stn)}")

R = 6371.0
def dest(lat, lon, brg_deg, dist_km):
    brg, d = np.radians(brg_deg), dist_km/R
    la, lo = np.radians(lat), np.radians(lon)
    la2 = np.arcsin(np.sin(la)*np.cos(d)+np.cos(la)*np.sin(d)*np.cos(brg))
    lo2 = lo + np.arctan2(np.sin(brg)*np.sin(d)*np.cos(la), np.cos(d)-np.sin(la)*np.sin(la2))
    return np.degrees(la2), np.degrees(lo2)

# 兩種方位約定都算，存檔後目視選正確者
for conv in ("epi_to_sta", "sta_to_epi"):
    pts = []
    for name, dist, az in stn:
        brg = az if conv == "epi_to_sta" else az + 180
        la, lo = dest(epi_lat, epi_lon, brg, dist)
        pts.append((name, la, lo))
    with open(f"{D}\\stations_{conv}.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["station","lat","lon","dist_km","az","intensity","PGA_gal"])
        for (n, la, lo), (name, dist, az) in zip(pts, stn):
            w.writerow([n, round(la,4), round(lo,4), dist, az, int_map.get(name,""), pga_map.get(name,"")])
    print("saved", conv)

# ---- 台灣海岸線 ----
gj = json.load(open(f"{D}\\taiwan.geojson", encoding="utf-8"))
polys = []
for feat in gj["features"]:
    g = feat["geometry"]
    geoms = g["geometries"] if g["type"]=="GeometryCollection" else [g]
    for gm in geoms:
        if gm is None: continue
        if gm["type"] == "Polygon": polys.append(gm["coordinates"][0])
        elif gm["type"] == "MultiPolygon":
            for p in gm["coordinates"]: polys.append(p[0])

def draw_map(pts, title, out):
    fig, ax = plt.subplots(figsize=(9, 10.5))
    for poly in polys:
        xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
        ax.fill(xs, ys, color="#f5efe3", ec="#4a6d8c", lw=.8, zorder=1)
    # 測站
    for name, la, lo in pts:
        I = int_map.get(name, 0); pga = pga_map.get(name, 0)
        if I >= 3: c, s, z = "#e0567a", 210, 5
        elif I == 2: c, s, z = "#f0a04b", 150, 4
        elif I == 1: c, s, z = "#63b3a4", 90, 3
        else: c, s, z = "#9aa5b1", 42, 2
        ax.scatter(lo, la, s=s, c=c, alpha=.85, edgecolors="#33322e", linewidths=.6, zorder=z)
        if I >= 2:
            ax.annotate(name, (lo, la), fontsize=6.5, xytext=(3,3), textcoords="offset points", zorder=6)
    # 震央
    ax.scatter(epi_lon, epi_lat, marker="*", s=650, c="#e02b2b", edgecolors="#33322e",
               linewidths=1.2, zorder=7)
    ax.annotate(f"M{mag}\ndepth {depth_km:.0f} km", (epi_lon, epi_lat), fontsize=9,
                xytext=(-64,-6), textcoords="offset points", color="#e02b2b", weight="bold")
    # 深度示意（同心圈：100/200 km）
    for rr in (100, 200):
        th = np.linspace(0, 2*np.pi, 200)
        dlat = rr/111
        dlon = rr/(111*np.cos(np.radians(epi_lat)))
        ax.plot(epi_lon+dlon*np.cos(th), epi_lat+dlat*np.sin(th), color="#e02b2b",
                ls=":", lw=.7, alpha=.5)
    ax.set_xlim(118.6, 122.6); ax.set_ylim(20.8, 25.6)
    ax.set_xlabel("東經 (°E)"); ax.set_ylabel("北緯 (°N)")
    ax.set_title(title, fontsize=11)
    ax.set_aspect(1/np.cos(np.radians(epi_lat)))
    fig.tight_layout()
    fig.savefig(out, dpi=120)
    print("saved", out)

pts_plus = [(n, la, lo) for (n, dist, az), (n2, la, lo) in zip(stn, stn)]
pts_epi = [ (n, *dest(epi_lat, epi_lon, az, dist)) for n, dist, az in stn ]
pts_sta = [ (n, *dest(epi_lat, epi_lon, az+180, dist)) for n, dist, az in stn ]
draw_map(pts_epi, f"2025-06-19 20:18:39 UTC  M5.2  震央與測站（方位：震央→測站）", f"{D}\\18192018_map_v1.png")
draw_map(pts_sta, f"2025-06-19 20:18:39 UTC  M5.2  震央與測站（方位：測站→震央）", f"{D}\\18192018_map_v2.png")
