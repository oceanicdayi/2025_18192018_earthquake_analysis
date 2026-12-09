# -*- coding: utf-8 -*-
# 依使用者的 pfile_afile_new.ipynb 流程改寫：讀 CWA .P25/.A25 地震檔
# 1) Afile 解包為 obspy Stream（各站 3 分量）2) Pfile 取定位/震度/到時
# 3) 選有震度測站、切窗、雙重積分成位移、標 P 波到時、估 Pd
import os, struct, csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
from obspy import UTCDateTime, Stream, Trace

D = r"D:\01_工作進行中\18192018_event"
A = os.path.join(D, "18192018.A25")
P = os.path.join(D, "18192018.P25")

def unpackAfile(infile):
    b = os.path.getsize(infile)
    FH = open(infile, 'rb'); line = FH.read(b); FH.close()
    fileHeader = struct.unpack("<4s3h6bh6s", line[0:24])
    fileLength = fileHeader[3]
    port = fileHeader[10]

    portHeader = []
    for i in range(24, port*32, 32):
        portHeader.append(struct.unpack("<4s4s3sbh2b4s12b", line[i:i+32]))

    dataStartByte = 24 + int(port)*32
    dataPoint = 3*int(port)*int(fileLength)*100
    data = struct.unpack("<%di" % dataPoint, line[dataStartByte:dataStartByte + dataPoint*4])
    data = np.array(data)
    idata = data.reshape((3, port, fileLength*100), order='F')

    sttime = UTCDateTime(fileHeader[1], fileHeader[4], fileHeader[5],
                         fileHeader[6], fileHeader[7], fileHeader[8], fileHeader[2])
    npts = fileHeader[3]*fileHeader[9]
    samp = fileHeader[9]
    afst = Stream()
    print(f"  header: start={sttime} fileLength={fileLength}s sample={samp}Hz ports={port} npts/ch={npts}")

    for stc in range(fileHeader[10]):
        stn = portHeader[stc][0].decode('ASCII').rstrip()
        instrument = portHeader[stc][1].decode('ASCII').rstrip()
        loc = '0' + str(portHeader[stc][6])
        net = str(portHeader[stc][7].decode('ASCII')).rstrip()
        GPS = int(portHeader[stc][3])
        if GPS in (1, 2):
            chc = 1 if instrument == 'FBA' else 4 if instrument == 'SP' else 7 if instrument == 'BB' else 0
            for ch in range(3):
                stats = {'network': net, 'station': stn, 'location': loc,
                         'channel': 'Ch'+str(chc+ch), 'npts': npts,
                         'sampling_rate': samp, 'starttime': sttime}
                afst += Stream([Trace(data=np.array(idata[ch][stc], dtype=float), header=stats)])
    return afst

def unpackPfile(infile):
    with open(infile) as f:
        lines = f.readlines()
    tmp = lines[0]
    dt = datetime(int(tmp[1:5]), int(tmp[5:7]), int(tmp[7:9]),
                  int(tmp[9:11]), int(tmp[11:13]), int(float(tmp[13:19])//1),
                  int(float(tmp[13:19])%1 * 1000000))
    info = {"ori_time": dt, "mag": float(tmp[40:44])}
    intensity, arrival_time, weighting, pga = {}, {}, {}, {}
    for i in lines[1:]:
        if len(i) < 84: continue
        sta = i[:5].strip()
        try:
            weighting[sta] = int(float(i[35:39]))
            intensity[sta] = int(0) if i[76:77] == " " else int(i[76:77])
            pga[sta] = float(i[78:83])
            arrival_time[sta] = info["ori_time"].replace(
                minute=int(i[21:23]), second=0, microsecond=0) + timedelta(seconds=float(i[23:29]))
        except ValueError:
            continue
    info.update(intensity=intensity, arrival_time=arrival_time, weighting=weighting, pga=pga)
    return info

print("== 讀 Pfile ==")
Pfile = unpackPfile(P)
print(f"  orig time={Pfile['ori_time']}  M={Pfile['mag']}  stations={len(Pfile['intensity'])}")

print("== 讀 Afile（268MB，需數十秒）==")
Afile = unpackAfile(A)
print(f"  traces={len(Afile)}")

station_list = [s for s, j in Pfile['intensity'].items() if j > 0]
print("  震度>0 測站:", station_list)

st_list = Stream()
for tr in Afile:
    if tr.stats.channel == "Ch1" and tr.stats.station in station_list:
        st_list += tr
print(f"  配對到的 Afile 分量: {len(st_list)}")

# 切窗：P 到時前 5 秒 ~ 後 40 秒（取第一個有震度站的 P）
ref_sta = station_list[0]
ptime = UTCDateTime(Pfile["arrival_time"][ref_sta])
st_time, ed_time = ptime - 5, ptime + 40
st_cut = Stream()
for tr in st_list:
    st_cut += tr.slice(st_time, ed_time)
print(f"  切窗 {st_time} ~ {ed_time}")

# 位移處理（同 notebook cell 16：count->gal 比例 + 積分兩次 + 高通）
factor = 3.1153 ** (-4)
fig, axes = plt.subplots(len(st_cut), 2, figsize=(13, 2.6*len(st_cut)), squeeze=False)
pds = {}
for k, tr in enumerate(st_cut):
    t = tr.copy()
    t.data = t.data * factor
    t.detrend(); t.integrate(); t.detrend()
    t.filter('highpass', freq=1.0, corners=2, zerophase=True)
    t.integrate(); t.detrend()
    t.filter('highpass', freq=1.0, corners=2, zerophase=True)
    ptr = UTCDateTime(Pfile["arrival_time"][t.stats.station])
    parr = int((ptr - t.stats.starttime) * t.stats.sampling_rate)
    Pd = max(abs(t.data[parr:parr+300])) if parr >= 0 and parr+300 < t.stats.npts else None
    pds[t.stats.station] = Pd
    ax = axes[k][0]; ax.plot(t.times(), t.data, "b-", lw=.7)
    ax.axvline((ptr - t.stats.starttime), color="r", ls="--", lw=1)
    ax.set_ylabel(f"{t.stats.station}\nm"); ax.ticklabel_format(style='sci', scilimits=(-2,2))
    ax = axes[k][1]; ax.set_title(f"{t.stats.station}  Pd(3s)={Pd:.5f} m" if Pd else f"{t.stats.station}")
    ax.plot(t.times()[parr-100:parr+400], t.data[parr-100:parr+400], "b-", lw=.9)
    ax.axvline((ptr - t.stats.starttime), color="r", ls="--", lw=1)
fig.suptitle(f"18192018  origin={Pfile['ori_time']}  M{Pfile['mag']}  displacement (Ch1, highpass 1Hz)", y=1.002, fontsize=11)
fig.tight_layout()
out1 = os.path.join(D, "18192018_displacement.png")
fig.savefig(out1, dpi=110, bbox_inches="tight")
print("  saved", out1)

# 原始加速度圖
fig2, ax2 = plt.subplots(figsize=(13, 3*max(len(st_cut),1)))
for k, tr in enumerate(st_cut):
    ax2.plot(tr.times(), tr.data*k if False else tr.data, lw=.6,
             label=f"{tr.stats.station}.{tr.stats.channel} loc{tr.stats.location}")
ax2.legend(fontsize=8, ncol=3); ax2.set_ylabel("counts")
out2 = os.path.join(D, "18192018_raw_acc.png")
fig2.savefig(out2, dpi=110, bbox_inches="tight")
print("  saved", out2)

with open(os.path.join(D, "18192018_summary.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["station","PGA_gal","intensity","P_time","Pd_3s_m"])
    for s in station_list:
        w.writerow([s, Pfile["pga"].get(s), Pfile["intensity"][s],
                    Pfile["arrival_time"][s].isoformat(), pds.get(s)])
print("  saved summary CSV")
