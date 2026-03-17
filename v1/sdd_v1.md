# 飲食紀錄 CLI — SDD v1.0

## 1. 專案概覽（Project Overview）

- **程式名稱**：DietLog
- **版本**：v1.0
- **一句話描述（Elevator Pitch）**：輕量 CLI 飲食紀錄工具，支援早午晚餐／宵夜／飲料分類，記錄每餐熱量與三大營養素（蛋白質、碳水、油脂）。
- **目標使用者**：關注飲食與熱量攝取的一般使用者、健身／減脂者。
- **核心價值**：用最簡流程紀錄飲食，為後續分析與目標追蹤建立資料基礎。

---

## 2. CLI 介面規格（Interface Specification）

### `dietlog <command> [options]`

> **實際執行**：於 `v1/` 目錄下執行 `python main.py <command> [options]`

| 指令 | 參數 | 說明 | 範例 |
|------|------|------|------|
| `add` | `[-d DATE]` `[-m MEAL]` `[-n NAME]` `[-c CAL]` `[-p PROTEIN]` `[--carbs C]` `[-f FAT]` | 新增紀錄。無參數則互動模式；支援短參數 -d -m -n -c -p -f | `add -d 2026-03-17 -m lunch -n "雞胸肉" -c 300 -p 45 --carbs 10 -f 8` |
| `list` | `[-d DATE]` `[--meal TYPE]` `[--all]` | 列出紀錄。未指定日期則用工作日期或今日 | `list`、`list -d 2026-03-17`、`list --all` |
| `delete` | `--id INT` | 依 ID 刪除 | `delete --id 3` |
| `update` | `--id INT` `[-d DATE]` `[-m MEAL]` `[-n NAME]` `[-c CAL]` `[-p P]` `[--carbs C]` `[-f FAT]` | 更新指定紀錄，僅提供要變更的欄位 | `update --id 1 -n "新名稱"` |
| `summary` | `[-d DATE]` | 顯示指定日期的熱量與營養彙總 | `summary`、`summary -d 2026-03-17` |
| `use` | `[DATE]` | 切換工作日期。不帶參數時顯示目前工作日期 | `use 2026-03-17`、`use` |

### 參數說明

| 參數 | 短參數 | 型別 | 必填 | 說明 |
|------|--------|------|------|------|
| `--date` | `-d` | str | add 必填（或互動）；list/summary/update 選填 | 日期 `YYYY-MM-DD` |
| `--meal` | `-m` | str | add 必填；list 篩選；update 選填 | 餐別：breakfast, lunch, dinner, snack, drink |
| `--name` | `-n` | str | add 必填；update 選填 | 飲食項目名稱 |
| `--calories` | `-c` | float | add 必填；update 選填 | 熱量 kcal |
| `--protein` | `-p` | float | add 必填；update 選填 | 蛋白質 g |
| `--carbs` | — | float | add 必填；update 選填 | 碳水 g |
| `--fat` | `-f` | float | add 必填；update 選填 | 脂肪 g |
| `--id` | — | int | delete/update 必填 | 紀錄 ID |
| `--all` | — | flag | list 選填 | 列出全部紀錄 |

### 工作日期

- 執行 `use 2026-03-17` 可將工作日期設為該日。
- `list`、`summary`、`add`（互動模式）在未指定 `--date` 時，會使用工作日期；若未設定則使用今日。

---

## 3. 資料模型（Data Model）

### MealEntry

| 欄位 | 型別 | 說明 | 必填 |
|------|------|------|------|
| id | int | 唯一識別碼，自動遞增 | ✅ |
| date | str | 日期，格式 YYYY-MM-DD | ✅ |
| meal_type | str | 餐別：breakfast, lunch, dinner, snack, drink | ✅ |
| name | str | 飲食項目名稱 | ✅ |
| calories | float | 熱量（kcal） | ✅ |
| protein | float | 蛋白質（g） | ✅ |
| carbs | float | 碳水化合物（g） | ✅ |
| fat | float | 脂肪（g） | ✅ |
| created_at | str | 建立時間，ISO 8601 格式 | ✅ |

---

## 4. 模組架構（Module Design）

```mermaid
graph TD
    A[main.py / CLI Entry] --> B[commands]
    B --> C[storage.py]
    C --> D[data.json]
```

- **main.py**：CLI 入口，使用 click 解析參數並呼叫對應命令邏輯。
- **storage.py**：資料存取層，負責 JSON 檔案的讀寫與 CRUD，與 CLI 解耦，便於 v2.0 替換為 SQLite。
- **data.json**：預設儲存檔，存放所有 MealEntry。
- **config.json**：存放工作日期等設定。

---

## 5. 錯誤處理規格（Error Handling）

| 情境 | 預期行為 | 退出碼 |
|------|----------|--------|
| 找不到指定 ID（delete/update） | stderr 輸出 `Error: ID not found` | 1 |
| add 必填欄位缺失 / update 未提供任何欄位 | 輸出 usage hint 與錯誤提示 | 2 |
| delete --id 缺失 | 輸出 usage hint | 2 |
| --date 格式錯誤（非 YYYY-MM-DD） | stderr 輸出 `Error: Invalid date format. Use YYYY-MM-DD` | 3 |
| --meal 值不在允許清單 | stderr 輸出 `Error: Invalid meal type. Allowed: breakfast, lunch, dinner, snack, drink` | 4 |
| 營養數值為負數 | stderr 輸出 `Error: Calories, protein, carbs, fat must be non-negative` | 5 |
| 正常執行 | 無錯誤輸出至 stderr | 0 |

---

## 6. 測試案例（Test Cases）

| # | 輸入指令 | 預期輸出 | 通過條件 |
|---|----------|----------|----------|
| 1 | `python main.py add --date 2026-03-17 --meal breakfast --name "燕麥" --calories 200 --protein 8 --carbs 35 --fat 3` | stdout 含 `Added:` 與 `[1]` 及 `燕麥` | exit 0，stdout 含 "Added" 和 "燕麥" |
| 2 | `python main.py list` | 顯示今日/工作日期紀錄表格，含 id、date、meal_type、name、calories 等欄位 | exit 0 |
| 3 | `python main.py list --all` | 顯示所有紀錄 | exit 0 |
| 4 | `python main.py summary --date 2026-03-17` | 顯示該日總 calories、protein、carbs、fat | exit 0，stdout 含 "Total" 或 "Summary" |
| 5 | `python main.py delete --id 1` | stdout 含 `Deleted:` 與 `[1]` | exit 0，stdout 含 "Deleted" |
| 6 | `python main.py delete --id 999`（不存在的 ID） | stderr 含 `Error: ID not found` | exit 1 |
| 7 | `python main.py add --date 2026-03-17 --meal lunch --name "雞胸肉" --calories 0 --protein 0 --carbs 0 --fat 0` | 成功新增（允許 0 值） | exit 0 |
| 8 | `python main.py add -d 2026-03-17 -m dinner -n "鮭魚" -c 400 -p 35 --carbs 0 -f 25` | stdout 含 `Added:` | exit 0 |
| 9 | `python main.py use 2026-03-17` | stdout 含 `Working date: 2026-03-17` | exit 0 |
| 10 | `python main.py update --id 1 -n "燕麥粥"` | stdout 含 `Updated:` 與 `[1]` | exit 0 |

> 測試 1–5 為 v2.0 向下相容驗證基準；測試 6–7 為邊界情境；8–10 為新增功能驗證。
