# -*- coding: utf-8 -*-
# 紀錄剖面：32 個震度>=1 測站的 Ch1 垂直加速度，按震央距排列，對齊絕對時間（UTC）
import csv, struct, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["font.family"] = ["Microsoft JhengHei", "sans-serif"]
import matplotlib.pyplot as plt
from obspy import UTCDateTime

D = r"D:\01_工作進行中\18192018_event"
A = f"{D}\\18192018.A25"

def unpackAfile(infile):
    FH = open(infile, 'rb'); line = FH.read(); FH.close()
    fh = struct.unpack("<4s3h6bh6s", line[0:24])
    fileLength, port, samp, yr = fh[3], fh[10], fh[9], fh[1]
    portHeader = [struct.unpack("<4s4s3sbh2b4s12b", line[i:i+32]) for i in range(24, port*32, 32)]
    dsb = 24 + port*32
    dp = 3*port*fileLength*100
    data = np.array(struct.unpack("<%di" % dp, line[dsb:dsb+dp*4]))
    idata = data.reshape((3, port, fileLength*100), order='F')
    sttime = UTCDateTime(fh[1], fh[4], fh[5], fh[6], fh[7], fh[8], fh[2])
    st = {}
    for c in range(port):
        stn = portHeader[c][0].decode('ascii').rstrip()
        GPS = int(portHeader[c][3])
        if GPS in (1, 2):
            st[stn] = (idata[0][c].astype(float), sttime, samp)  # Ch1
    return st

rows = list(csv.DictReader(open(f"{D}\\18192018_summary.csv", encoding="utf-8-sig")))
meta = {r["station"]: (float(r["P_time"][14:19]) if False else r["P_time"], float(r["intensity"]), float(r["PGA_gal"])) for r in rows}
st_map = unpackAfile(A)
print("Afile stations:", len(st_map))

t0 = UTCDateTime("2025-06-19T20:18:39.11")   # origin (UTC)
data = []
for sta, (tr, tstart, samp) in st_map.items():
    if sta not in meta: continue
    p_iso, inten, pga = meta[sta]
    i0 = int((t0 - tstart) * samp)
    i1 = i0 + int(50 * samp)
    if i0 < 0 or i1 > tr.size: continue
    seg = tr[i0:i1]
    data.append((sta, float(csv_dist := [r for r in []] or 0) or 0, seg, samp)) if False else None
    data.append((sta, seg, samp, inten, pga))
# 取距離（從 pfile）
dist_of = {}
with open(f"{D}\\18192018.P25", encoding="ascii", errors="replace") as f:
    for i, ln in enumerate(f):
        if i == 0: continue
        ln = ln.rstrip("\r\n")
        if len(ln) < 12: continue
        try: dist_of[ln[:5].strip()] = float(ln[6:11])
        except ValueError: pass

data = []
for sta in meta:
    if sta not in st_map: continue
    seg, tstart, samp = st_map[sta]
    i0 = int((t0 - tstart) * samp); i1 = i0 + int(50*samp)
    if i0 < 0 or i1 > seg.size: continue
    data.append((sta, dist_of.get(sta, 0), seg[i0:i1], samp, meta[sta][1]))
data.sort(key=lambda r: -r[1])
print("plotted:", len(data))

taxis = np.arange(0, 50, 1/100)
fig, ax = plt.subplots(figsize=(11, 9))
for sta, dist, seg, samp, inten in data:
    n = max(abs(seg)) or 1
    a = seg / n
    ax.plot(taxis, dist + a * 18, lw=.55, color="#2f4d66")
    ax.text(50.5, dist, f"{sta}(I{inten})", fontsize=7, va="center")
ax.axvline(0, color="#e02b2b", ls="--", lw=1, label="發震時間 t=0")
ax.set_xlim(0, 56); ax.set_ylim(min(d for _, d, *_ in data)-20, max(d for _, d, *_ in data)+25)
ax.set_xlabel("發震後時間（秒，UTC 基準 2025-06-19 20:18:39.1）")
ax.set_ylabel("震央距（km，由 pfile）")
ax.set_title(f"18192018 M{5.2} 紀錄剖面：垂直向加速度 Ch1（依震央距排列、振幅正規化）", fontsize=11)
ax.legend(fontsize=9)
fig.tight_layout()
out = f"{D}\\18192018_record_section.png"
fig.savefig(out, dpi=130)
print("saved", out)
