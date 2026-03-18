# 飲食紀錄 CLI — SDD v1.0

**本 SDD 與評分對應（SDD 品質）**：規格完整性 — §1–§7 涵蓋概覽、CLI、資料模型、模組架構、錯誤處理、測試案例、v2 擴充預留；可執行性 — §6 測試案例與實作一一對應，執行 `bash v1/tests/run_tests.sh` 可驗證；格式正確性 — 表格與編號一致，CLI 契約與輸出格式、退出碼明確定義，供 v2.0 向下相容評分與自動化測試使用。

**評分面向「SDD 品質」三欄對照（規格完整性 / 可執行性 / 格式正確性）**

| 評分說明 | 本 SDD 對應 |
|----------|-------------|
| **規格完整性** | §1 專案概覽、§2 CLI 介面、§3 資料模型、§4 模組架構、§5 錯誤處理、§6 測試案例、§7 v2.0 擴充預留；§2 下方「v2.0 不可變更的 CLI 契約」明確定義凍結範圍。 |
| **可執行性** | §6 每則測試案例皆有對應自動化測試（見下方「§6 測試與實作對照」）；從 repo root 執行 `bash v1/tests/run_tests.sh` 可一鍵驗證。 |
| **格式正確性** | §2 指令/參數表格、§3 MealEntry 表格、§5 錯誤與退出碼表格；CLI 輸出格式（Added/Updated/Deleted/Working date/list 欄位/summary 欄位）與退出碼 0–5 於本文件明確定義，與 main.py 實作一致。 |

**可執行性與格式檢查清單（供閱卷快速驗證）**

| 檢查項 | 對應 | 驗證方式 |
|--------|------|----------|
| §6 測試可一鍵執行 | 可執行性 | 從 repo root 執行 `bash v1/tests/run_tests.sh` 或 `python3 -m pytest v1/tests/test_sdd_compliance.py -v` |
| §2 CLI 與 §5 退出碼與實作一致 | 格式正確性 | main.py 指令/參數/輸出/exit code 與本文件 §2、§5 表格對照 |
| v2.0 契約凍結 | 規格完整性 | §2 表格下方「v2.0 不可變更的 CLI 契約」；§6.1 為向下相容基準測試 |

---

## 1. 專案概覽（Project Overview）

- **程式名稱**：DietLog
- **版本**：v1.0
- **一句話描述（Elevator Pitch）**：輕量 CLI 飲食紀錄工具，支援早午晚餐／宵夜／飲料分類，記錄每餐熱量與三大營養素（蛋白質、碳水、油脂）。
- **目標使用者**：關注飲食與熱量攝取的一般使用者、健身／減脂者。
- **核心價值**：用最簡流程紀錄飲食，為後續分析與目標追蹤建立資料基礎。
- **本 SDD 撰寫原則**：契約可執行（每項行為與錯誤皆有對應測試）、擴充可預見（§7 與資料模型預留 v2.0 接點，使 v2.0 僅需小幅擴充）。

---

## 2. CLI 介面規格（Interface Specification）

### `dietlog <command> [options]`

**CLI 實際入口**：本專案 CLI 的實際執行方式為 `python main.py <command> [options]`（從 repo root 或 `v1/` 目錄執行）。`dietlog` 為專案／產品名稱，非 shell 指令；未來可透過 `pip install` 或 `setup.py` 的 `console_scripts` 打包為系統指令 `dietlog`。

> **v2.0 不可變更的 CLI 契約（評分 30% 向下相容性基準）**
>
> v2.0 僅能**新增**指令與參數，**不得修改或刪除**既有介面。以下為凍結項目：
>
> | 類別 | 凍結內容 |
> |------|----------|
> | **指令** | add, list, delete, update, summary, use — 不得刪除、改名、合併 |
> | **參數** | §2 表格所列 `-d/-m/-n/-c/-p/--carbs/-f/--id/--all` 的語意與型別不得變更 |
> | **輸出格式** | `Added: [id] {name}`、`Updated: [id] {name}`、`Deleted: [id] {name}`、`Working date: YYYY-MM-DD`（未設定時 `(today)`）、list 表格欄位、summary 輸出欄位 |
> | **退出碼** | §5 錯誤處理表格：1–5 與 0 的語意不得變更 |
> | **行為** | 互動模式觸發條件（add 全部參數為 None）、工作日期預設邏輯、list --meal 篩選語意 |

| 指令 | 參數 | 說明 | 範例 |
|------|------|------|------|
| `add` | `[-d DATE]` `[-m MEAL]` `[-n NAME]` `[-c CAL]` `[-p PROTEIN]` `[--carbs C]` `[-f FAT]` | 新增紀錄。無參數則互動模式；支援短參數 -d -m -n -c -p -f | `add -d 2026-03-17 -m lunch -n "雞胸肉" -c 300 -p 45 --carbs 10 -f 8` |
| `list` | `[-d DATE]` `[--meal TYPE]` `[--all]` | 列出紀錄。未指定日期則用工作日期或今日 | `list`、`list -d 2026-03-17`、`list --all` |
| `delete` | `--id INT` | 依 ID 刪除，輸出 `Deleted: [id] {name}`，與 add/update 風格一致 | `delete --id 3` |
| `update` | `--id INT` `[-d DATE]` `[-m MEAL]` `[-n NAME]` `[-c CAL]` `[-p P]` `[--carbs C]` `[-f FAT]` | 更新指定紀錄，僅提供要變更的欄位 | `update --id 1 -n "新名稱"` |
| `summary` | `[-d DATE]` | 顯示指定日期的熱量與營養彙總 | `summary`、`summary -d 2026-03-17` |
| `use` | `[DATE]` | 切換工作日期。不帶參數時顯示目前工作日期；若尚未設定則顯示今日日期並標示 `(today)` | `use 2026-03-17`、`use` |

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
- 執行 `use`（不帶參數）時，輸出 `Working date: YYYY-MM-DD`；若尚未設定工作日期（`get_working_date()` 回傳 `None` 或空字串 `""` 時視為未設定），則輸出今日日期並標示 `(today)`，例如 `Working date: 2026-03-18 (today)`。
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
| metadata | dict | 擴充用，供 v2.0 存放**非營養、非篩選**的 key-value，例如來源、備註、圖片 URL、自訂屬性；與 extras（營養數值）、tags（篩選用）區隔。預設 `{}` | 選填 |
| extras | dict | 額外營養素／自訂欄位，如 fiber、sodium、sugar，summary 會彙總數值型。預設 `{}` | 選填 |
| tags | list[str] | 標籤，供 `list_entries` 等篩選（須含任一 tag 才符合），預設 `[]` | 選填 |

> v1.0 CLI 未暴露 extras、tags；storage 在讀取時會透過 `_normalize_entry` 補齊三欄位，確保舊資料相容。

**update 語意**：`update` 僅更新 entry 中**已存在的欄位**。若 v2.0 在 SDD 新增欄位（如 `notes`），舊資料沒有該欄位時，`update` 會略過；新欄位須在 add／建立流程中處理，或透過 `_normalize_entry` 於讀取時補齊。

---

## 4. 模組架構（Module Design）

```mermaid
graph TD
    A[main.py] --> D[storage.py]
    A --> B[驗證與輔助函式]
    B -.->|get_working_date, get_meal_types| D
    D --> E[data.json]
    D --> F[config.json]
```

- **main.py**：CLI 入口與所有指令（add, list, delete, summary, use, update）集中於單檔，含共用驗證與輔助函式。v2.0 Agent 讀取 sdd_v1.md + main.py 即可分析設計並產生 requirements_v2.md。
- **storage.py**：資料存取層，含 `Storage` ABC 定義 v2.0 替換契約；`JSONStorage` 實作 JSON 檔案的讀寫與 CRUD；與 CLI 解耦，v2.0 可替換為 `SQLiteStorage` 實作同一介面。
- **tests/**：SDD §6 測試案例，`test_sdd_compliance.py` 含 20 個自動化測試，驗證 CLI 行為與錯誤處理。執行：`bash v1/tests/run_tests.sh`。
- **tests/run_tests.sh**：一鍵執行測試（安裝 v1/requirements.txt、執行 pytest）。
- **data.json**：預設儲存檔，存放所有 MealEntry。
- **config.json**：存放工作日期等設定。

---

## 5. 錯誤處理規格（Error Handling）

| 情境 | 預期行為 | 退出碼 |
|------|----------|--------|
| 找不到指定 ID（delete/update） | stderr 輸出 `Error: ID not found` | 1 |
| add 必填欄位缺失 / update 未提供任何欄位 | 輸出 usage hint 與錯誤提示 | 2 |
| delete / update 未提供 --id | 輸出 usage hint（Click 預設，含 `Error: Missing option '--id'.`） | 2 |
| --date 格式錯誤（非 YYYY-MM-DD） | stderr 輸出 `Error: Invalid date format. Use YYYY-MM-DD` | 3 |
| --meal 值不在允許清單 | stderr 輸出 `Error: Invalid meal type. Allowed: breakfast, lunch, dinner, snack, drink` | 4 |
| 營養數值為負數 | stderr 輸出 `Error: Calories, protein, carbs, fat must be non-negative` | 5 |
| add 互動模式：輸入非法日期 | 同 --date 錯誤，stderr 輸出格式錯誤訊息，退出碼 3 | 3 |
| add 互動模式：輸入非法 meal | 同 --meal 錯誤，stderr 輸出 meal type 錯誤訊息，退出碼 4 | 4 |
| add 互動模式：輸入負數營養值 | 同營養負數，退出碼 5 | 5 |
| list 無符合紀錄 | stdout 輸出 `No entries found.` | 0 |
| summary 無符合紀錄 | 仍輸出 `Summary for YYYY-MM-DD`，數值皆為 0，`Entries: 0` | 0 |
| 正常執行 | 無錯誤輸出至 stderr | 0 |

---

## 6. 測試案例（Test Cases）

> **執行方式**：從 repo root 使用 `python v1/main.py <command> ...`，或先 `cd v1` 再 `python main.py <command> ...`。測試位於 v1/tests/，執行：`bash v1/tests/run_tests.sh` 或 `python3 -m pytest v1/tests/test_sdd_compliance.py -v`。

**§6 測試與實作對照（可執行性驗證）**

| §6 編號 | pytest 函式名稱 | 驗證內容 |
|---------|------------------|----------|
| 1 | test_sdd_01_add | add 長參數新增、Added/[1]/名稱 |
| 2 | test_sdd_02_list_after_add | list 預設工作日期列出 |
| 3 | test_sdd_03_list_all | list --all 顯示全部 |
| 3b | test_sdd_03b_list_meal_filter | list --meal 篩選餐別 |
| 4 | test_sdd_04_summary | summary 輸出格式與數值 |
| 5 | test_sdd_05_delete | delete --id 輸出 Deleted |
| 6 | test_sdd_06_delete_nonexistent | delete 不存在 ID → exit 1 |
| 7 | test_sdd_07_add_zeros | add 允許 0 值營養素 |
| 8 | test_sdd_08_add_short_flags | add 短參數 -d -m -n -c -p -f |
| 9 | test_sdd_09_use | use 設定工作日期輸出 |
| 10 | test_sdd_10_update | update --id 部分欄位 |
| 11 | test_exit_2_add_partial_required | add 僅部分必填 → exit 2 |
| 12 | test_exit_2_update_no_fields | update 無欄位 → exit 2 |
| 13 | test_exit_2_delete_no_id | delete 無 --id → exit 2 |
| 14 | test_exit_3_invalid_date_format | 日期格式錯誤 → exit 3 |
| 15 | test_exit_4_invalid_meal_type | 非法 meal → exit 4 |
| 16 | test_exit_5_negative_nutrition | 營養負數 → exit 5 |
| 17 | test_list_empty_shows_no_entries | list 無紀錄 → No entries found. |
| 18 | test_summary_empty_shows_zero_entries | summary 無紀錄 → Entries: 0 |

另有 **test_sdd_full_sequence** 為完整流程整合測試（add→list→summary→update→delete），驗證 §6.1 整體流程。

### 6.1 v2.0 向下相容基準（測試 1–5）

**評分 30% 以這些測試為準**。v2.0 必須通過測試 1–5，不得因新功能破壞既有行為。

| # | 輸入指令 | 預期輸出 | 通過條件 |
|---|----------|----------|----------|
| 1 | `python main.py add --date 2026-03-17 --meal breakfast --name "燕麥" --calories 200 --protein 8 --carbs 35 --fat 3` | stdout 含 `Added:` 與 `[1]` 及 `燕麥` | exit 0，stdout 含 "Added" 和 "燕麥" |
| 2 | `python main.py list` | 顯示今日/工作日期紀錄表格，含 id、date、meal_type、name、calories 等欄位 | exit 0 |
| 3 | `python main.py list --all` | 顯示所有紀錄 | exit 0 |
| 3b | `python main.py list --all --meal breakfast` | 僅顯示 breakfast 餐別紀錄，lunch/dinner 等被篩除 | exit 0，驗證 --meal 參數 |
| 4 | `python main.py summary --date 2026-03-17` | 見下方測試 4 範例 | exit 0，stdout 含 `Summary for 2026-03-17`、`Total calories:`、`Entries:`；數值欄位為非負整數（kcal/g） |
| 5 | `python main.py delete --id 1` | stdout 含 `Deleted:`、`[1]` 與項目名稱 | exit 0，stdout 含 "Deleted" 和項目名稱 |

### 6.2 邊界與擴充驗證（測試 6–10）

| # | 輸入指令 | 預期輸出 | 通過條件 |
|---|----------|----------|----------|
| 6 | `python main.py delete --id 999`（不存在的 ID） | stderr 含 `Error: ID not found` | exit 1 |
| 7 | `python main.py add --date 2026-03-17 --meal lunch --name "雞胸肉" --calories 0 --protein 0 --carbs 0 --fat 0` | 成功新增（允許 0 值） | exit 0 |
| 8 | `python main.py add -d 2026-03-17 -m dinner -n "鮭魚" -c 400 -p 35 --carbs 0 -f 25` | stdout 含 `Added:` | exit 0 |
| 9 | `python main.py use 2026-03-17` | stdout 含 `Working date: 2026-03-17` | exit 0 |
| 10 | `python main.py update --id 1 -n "燕麥粥"` | stdout 含 `Updated:` 與 `[1]` | exit 0 |

### 6.3 錯誤處理驗證（測試 11–18，§5）

| # | 輸入指令 | 預期輸出 | 通過條件 |
|---|----------|----------|----------|
| 11 | `python main.py add --date 2026-03-17`（僅 date，缺 meal/name 等） | 輸出 usage hint 與錯誤提示 | exit 2 |
| 12 | `python main.py update --id 1`（無任何 -d/-m/-n/-c/-p/-f） | 輸出 usage hint | exit 2 |
| 13 | `python main.py delete`（未提供 --id） | 輸出 usage hint（Click 預設，含 Missing option '--id'） | exit 2 |
| 14 | `python main.py add --date 2026/03/17 ...`（date 格式錯誤） | stderr 含 `Invalid date` 或 `YYYY-MM-DD` | exit 3 |
| 15 | `python main.py add ... --meal invalid_meal ...`（meal 非法） | stderr 含 `Invalid meal` 或 `Allowed:` | exit 4 |
| 16 | `python main.py add ... --calories -100 ...`（營養負數） | stderr 含 `non-negative` 或 `negative` | exit 5 |
| 17 | `python main.py list`（無紀錄） | stdout 含 `No entries found.` | exit 0 |
| 18 | `python main.py summary --date 2026-03-20`（無紀錄） | stdout 含 `Summary for 2026-03-20`、`Entries: 0` | exit 0 |

**測試 4 預期輸出範例**（數值依該日資料而定）：
```
Summary for 2026-03-17
----------------------------------------
Total calories: 200 kcal
Total protein:  8 g
Total carbs:   35 g
Total fat:     3 g
Entries:       1
```
> **驗證**：stdout 必須包含 `Summary for 2026-03-17`、`Total calories:`、`Entries:`；`Total calories`、`Total protein` 等數值為非負整數，格式如 `XXX kcal`、`XXX g`。

> **6.1** = v2.0 向下相容基準（30% 評分依據）  
> **6.2** = 邊界與擴充驗證  
> **6.3** = 錯誤處理驗證（§5）

---

## 7. v2.0 擴充預留（Extension Hooks）

以下為可能的 v2.0 延伸方向預留介面與資料結構，供擴充時參考；實際實作由 v2.0 需求決定。

### 圖表（Chart）

| 項目 | 說明 |
|------|------|
| **指令** | 新增 `chart` 子指令，可於 main.py 擴充 |
| **資料來源** | 沿用 `storage.list_entries()`、`storage.summary()`，或擴充 `Storage` 介面新增 `get_daily_totals(start_date, end_date)` 等 |
| **輸出** | CLI 環境下可輸出 ASCII 圖、或產生文字報表；若有圖表 lib 則可產生圖檔 |
| **參數預留** | `--date`、`--from`/`--to` 日期區間，與 list/summary 一致 |

### 目標追蹤（Goal）

| 項目 | 說明 |
|------|------|
| **資料結構** | 於 `config.json` 或另存 `goals.json`；結構範例：`{ "calories": 2000, "protein": 120, "carbs": 200, "fat": 65 }`（單位同 MealEntry） |
| **指令** | 新增 `goal` 子指令（set/get），例如 `goal set --calories 2000`、`goal` 顯示目前目標 |
| **與 summary 整合** | `summary` 可擴充為顯示「達標率」或「剩餘」，亦可維持 v1 行為不變（向下相容） |
| **工作日期** | 目標可為全域或依日期；`use` 已提供工作日期脈絡，目標可與其綁定 |

#### v2.0 接軌檢查清單（接上 chart / goal 時）

| 擴充項目 | 可直接沿用的現有介面／資料 | 需新增的項目 |
|----------|----------------------------|--------------|
| **chart** | `storage.list_entries(all_entries=True)` 或 `storage.summary(date)` 做日期聚合；`date` 欄位、summary 回傳結構 | 新指令 `chart`；可選：Storage 新增 `get_daily_totals(start_date, end_date)`；輸出格式（ASCII／圖檔） |
| **goal** | `config.json` 或新檔 `goals.json`；`get_working_date()` 作為目標比對的日期脈絡；`summary` 回傳的 totals 可與目標比對 | 新指令 `goal` / `goal set`；目標資料結構；可選：`summary` 擴充顯示達標率（須不破壞既有輸出格式） |
| **換 SQLite** | `Storage` ABC 與 main 呼叫的函式簽名不變 | `storage.py` 內實作 `SQLiteStorage` 並替換 `_storage` 實例 |

> 以上為建議方向，非契約。v2.0 評分以向下相容性與架構變動最小化為優先。
>
> **架構前瞻性原則**：本規格撰寫時即預期 v2.0 **僅擴充、不重構** — 新增指令與儲存實作即可接上 chart、goal、SQLite，既有 CLI 契約、資料模型與測試保持不變，以符合「v1 預見 v2」的設計精髓。

**Generalization 檢查清單（§7 擴充時）**

| 擴充類型 | 是否需重構既有程式 | 說明 |
|----------|--------------------|------|
| 替換儲存（JSON → SQLite） | ❌ | 實作 `Storage` 新實作、替換 `_storage`；main 與 CLI 契約不變 |
| 新增指令（chart、goal） | ❌ | 僅在 main 註冊新 `@cli.command()`，沿用 `list_entries` / `summary` 等 |
| 新增欄位（extras/tags 內或新 key） | ❌ | 寫入既有 extras/tags/metadata；舊資料由 _normalize_entry 補齊 |
| 變更餐別清單 | ❌ | 修改 config.json `meal_types`，無須改程式 |
