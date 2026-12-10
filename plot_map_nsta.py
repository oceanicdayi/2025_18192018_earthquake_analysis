# -*- coding: utf-8 -*-
# 震央位置圖（v3）：測站位置改用官方 nsta24.dat 站籍座標
import json, csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["font.family"] = ["Microsoft JhengHei", "sans-serif"]
import matplotlib.pyplot as plt

D = r"D:\01_工作進行中\18192018_event"
epi_lat, epi_lon = 21 + 54.62/60, 119 + 55.21/60
depth_km, mag = 44.13, 5.2
NSTA = r"C:\Users\dayi\AppData\Local\hermes\cache\documents\native-inputs\6bd066962936b1aca60d33c789c5e26a1d0031c470ad017a22fadc7b64caf6f2\doc_35afd5411bd0_nsta24.dat"
EV = "20250620"

rows = list(csv.DictReader(open(f"{D}\\18192018_summary.csv", encoding="utf-8-sig")))
int_map = {r["station"]: int(float(r["intensity"])) for r in rows}

# 官方站籍：取事件日有效之列（偏好 SMT 強震通道）
by = {}
for ln in open(NSTA, encoding="ascii", errors="replace"):
    ln = ln.strip()
    if len(ln) < 50: continue
    f = ln.split()
    sta, lon, lat = f[0], float(f[1]), float(f[2])
    start, end, ev = f[13], f[14], f[6]
    by.setdefault(sta, []).append((start, end, ev, lat, lon))

sc = {}
for sta, rws in by.items():
    cur = [r for r in rws if r[0] <= EV and (r[1] == "99999999" or EV < r[1])]
    pick = None
    for r in cur:
        if r[2] == "SMT": pick = r; break
    if pick is None: pick = cur[0] if cur else rws[-1]
    sc[sta] = (pick[3], pick[4])

# pfile 全 201 站（含無震度站）
stn = []
with open(f"{D}\\18192018.P25", encoding="ascii", errors="replace") as f:
    for i, ln in enumerate(f):
        if i == 0: continue
        ln = ln.rstrip("\r\n")
        if len(ln) < 24: continue
        name = ln[:5].strip()
        if name in sc: stn.append((name, *sc[name]))
w = csv.writer(open(f"{D}\\station_coords.csv", "w", newline="", encoding="utf-8-sig"))
w.writerow(["station", "lat", "lon"])
for k in sorted(sc): w.writerow([k, sc[k][0], sc[k][1]])

gj = json.load(open(f"{D}\\taiwan.geojson", encoding="utf-8"))
polys = []
for feat in gj["features"]:
    g = feat["geometry"]
    geoms = g["geometries"] if g["type"] == "GeometryCollection" else [g]
    for gm in geoms:
        if gm is None: continue
        if gm["type"] == "Polygon": polys.append(gm["coordinates"][0])
        elif gm["type"] == "MultiPolygon":
            for p in gm["coordinates"]: polys.append(p[0])

fig, ax = plt.subplots(figsize=(9, 10.5))
for poly in polys:
    ax.fill([p[0] for p in poly], [p[1] for p in poly],
            color="#f5efe3", ec="#4a6d8c", lw=.8, zorder=1)
for rr in (100, 200):
    th = np.linspace(0, 2*np.pi, 200)
    ax.plot(epi_lon+rr/(111*np.cos(np.radians(epi_lat)))*np.cos(th),
            epi_lat+rr/111*np.sin(th), color="#e02b2b", ls=":", lw=.7, alpha=.5)
seen = set()
for name, la, lo in stn:
    I = int_map.get(name, 0)
    if I >= 3: c, s = "#e0567a", 240
    elif I == 2: c, s = "#f0a04b", 170
    elif I == 1: c, s = "#63b3a4", 110
    else: c, s = "#9aa5b1", 46
    ax.scatter(lo, la, marker="^", s=s, c=c, alpha=.85, edgecolors="#33322e",
               linewidths=.6, zorder=3)
    if name not in seen and I >= 2:
        ax.annotate(f"{name}({I})", (lo, la), fontsize=8, xytext=(4, 3),
                    textcoords="offset points", zorder=6)
        seen.add(name)
ax.scatter(epi_lon, epi_lat, marker="*", s=700, c="#e02b2b", edgecolors="#33322e",
           linewidths=1.2, zorder=7)
ax.annotate(f"M{mag}\n深度 {depth_km:.0f} km", (epi_lon, epi_lat), fontsize=10,
            xytext=(-76, -4), textcoords="offset points", color="#e02b2b", weight="bold")
hs = [plt.Line2D([],[],marker="^",ls="",ms=11,mfc=c,mec="#33322e",
      label=f"震度 {i}") for i, c in ((3,"#e0567a"),(2,"#f0a04b"),(1,"#63b3a4"),(0,"#9aa5b1"))]
hs.append(plt.Line2D([],[],marker="*",ls="",ms=16,mfc="#e02b2b",mec="#33322e",label="震央"))
ax.legend(handles=hs, loc="upper left", fontsize=9, framealpha=.9)
ax.set_xlim(118.6, 122.6); ax.set_ylim(20.8, 25.6)
ax.set_aspect(1/np.cos(np.radians(epi_lat)))
ax.set_xlabel("東經 (°E)"); ax.set_ylabel("北緯 (°N)")
ax.set_title(f"2025-06-19 20:18:39（UTC）M{mag} 地震：震央與測站\n"
             "（測站位置＝官方 nsta24 站籍座標；灰點＝無震度報告站）", fontsize=11)
fig.tight_layout()
fig.savefig(f"{D}\\18192018_map.png", dpi=130)
print("saved, stations plotted:", len(stn))
