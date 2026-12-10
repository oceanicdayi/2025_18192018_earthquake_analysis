# 18192018 地震事件 pfile/afile 分析

CWA 地震定位報告（.P25）與波形檔（.A25）之讀取、波形分析、震央位置圖與紀錄剖面。

- 事件：2025-06-19 20:18:39（UTC）/ 2025-06-20 04:18:39（UTC+8）
- 震央：21.910°N, 119.920°E（台灣西南方海域），深度 44.13 km，M5.2
- 原始檔來源：`\\gdms-file1\s13\events\2025\felt\06\18192018.{P25,A25}`
- 方法：依 `pfile_afile_new.ipynb`（Colab 讀檔流程）改寫為本機腳本（obspy 1.5.2）

## 檔案

| 檔案 | 說明 |
|---|---|
| `18192018.P25` | 定位報告（ASCII，201 測站走時） |
| `read_p_a_25.py` | 核心：unpackAfile/unpackPfile → Stream、切窗、位移、Pd |
| `plot_map_nsta.py` | 震央位置圖（測站＝官方 nsta24 站籍座標，三角形） |
| `station_coords.csv` | nsta24 對應各站經緯度（含生效日過濾） |
| `plot_record.py` | 紀錄剖面（49 站按震央距排列） |
| `make_report.py` | 整合 PDF（參數/地圖/剖面/測站表，4 頁） |
| `18192018_map.png` | 震央位置圖 |
| `18192018_record_section.png` | 紀錄剖面 |
| `18192018_displacement.png` | 位移波形（雙積分＋1 Hz 高通、P 到時線、Pd） |
| `18192018_raw_acc.png` | 原始加速度 |
| `18192018_summary.csv` | 各站 PGA／震度／P 到時／Pd 3s |
| `stations_*.csv` | 兩種方位約定之測站反推位置（v1 為採用者） |
| `18192018_event_report.pdf` | 完整報告 PDF |
| `pfile_afile_new.ipynb` | 原始 notebook（drive_file.bin 之正名） |
| `taiwan.geojson` | 台灣海岸線（codeforgermany/click_that_hood） |

> `18192018.A25`（268 MB）原始檔超過 GitHub 單檔 100 MB 限制，已切成 5 個 60 MB 分段存於 `afile_parts/`——下載後合併還原：

```
# Windows（PowerShell）
Get-Content afile_parts\18192018.A25.part-0{0..4} -Raw -Encoding Byte | Set-Content 18192018.A25 -Encoding Byte
# 或 Git Bash / Linux
cat afile_parts/18192018.A25.part-0* > 18192018.A25
```
還原後 SHA-256：`bde49fd314d52cc6e87ba61c918d550e6912aae1c7ee2027b6a28a7b60a6b327`

## 關鍵格式筆記

- P25 時間為 **UTC**；台灣當地時間 +8。
- 經緯度為**度分格式**：`2154.62` = 21°54.62′ = 21.910°N。
- 測站行：`dist=[6:11]` km、`azimuth=[11:15]`＝**震央→測站**（201/201 站落陸地驗證）。
- A25 header `'<4s3h6bh6s'`＋port header `'<4s4s3sbh2b4s12b'`；GPS 旗標 1/2 才有效；FBA→Ch1、SP→Ch4、BB→Ch7。
- notebook `loc` 欄之 `.decode()` 會 crash（該欄為整數）。
