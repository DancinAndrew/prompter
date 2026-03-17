[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/5PhkpLhw)

# HW2 — SDD 規格優化實作：飲食紀錄 CLI (DietLog)

## 專案簡介

**DietLog** 為輕量 CLI 飲食紀錄工具，支援早午晚餐／宵夜／飲料分類，記錄每餐熱量與三大營養素（蛋白質、碳水、油脂）。

- **v1.0**：CRUD 操作、工作日期切換、互動模式、短參數
- **v2.0**：待助教 Agent 產生需求後擴充（圖表、目標追蹤等）

---

## 快速開始

```bash
cd v1
pip install -r requirements.txt
python main.py --help
```

### 基本用法

```bash
# 設定工作日期
python main.py use 2026-03-17

# 新增紀錄（短參數）
python main.py add -d 2026-03-17 -m lunch -n "雞胸肉" -c 300 -p 45 --carbs 10 -f 8

# 互動模式（無參數時逐步輸入）
python main.py add

# 列出、彙總、更新、刪除
python main.py list
python main.py summary
python main.py update --id 1 -n "新名稱"
python main.py delete --id 1
```

---

## 指令一覽

| 指令 | 說明 |
|------|------|
| `add` | 新增飲食紀錄。無參數→互動模式；支援 `-d -m -n -c -p -f` 短參數 |
| `list` | 列出紀錄。`-d DATE` 篩選日期；`--all` 顯示全部 |
| `update` | 更新指定紀錄，僅提供要變更的欄位 |
| `delete` | 依 ID 刪除 |
| `summary` | 顯示指定日期的熱量與營養彙總 |
| `use` | 切換工作日期。不帶參數時顯示目前日期 |

### 餐別與參數

- **餐別**：`breakfast`, `lunch`, `dinner`, `snack`, `drink`
- **短參數**：`-d` 日期、`-m` 餐別、`-n` 名稱、`-c` 熱量、`-p` 蛋白質、`-f` 脂肪、`--carbs` 碳水

---

## 檔案結構

```
├── v1/
│   ├── sdd_v1.md         # v1.0 規格文件
│   ├── main.py           # CLI 入口
│   ├── storage.py        # 資料存取層
│   ├── requirements.txt
│   ├── data.json         # 飲食紀錄（執行時產生）
│   └── config.json       # 工作日期（執行時產生）
├── README.md
└── HW2_v1.0.md          # v1.0 要求整理
```

---

## v1.0 設計決策（為 v2.0 預留）

| 決策 | 理由 |
|------|------|
| **storage.py 與 main 解耦** | v2.0 可替換為 SQLite，不改 CLI 介面 |
| **工作日期 (use)** | 為按日目標、圖表、進度追蹤預留脈絡 |
| **date 欄位** | 支援跨日查詢與未來統計 |
| **meal_type 枚舉** | 可依餐別篩選、統計 |
| **summary 指令** | 為每日目標達成檢核打基礎 |
| **click 群組式指令** | 可新增 `chart`、`goal` 等子指令而不破壞既有介面 |

---

## 環境需求

- Python 3.10+
- click >= 8.0.0
