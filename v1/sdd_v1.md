# Prompt 版本控管 CLI — SDD v1.0

## 1. 專案概覽（Project Overview）

- **程式名稱**：promptctl
- **版本**：v1.0
- **一句話描述（Elevator Pitch）**：輕量 CLI 工具，用於儲存、查詢與比對 Prompt 版本，便於 AI 落地時追蹤「哪個 prompt 產生哪個結果」、A/B 測試與回滾。
- **目標使用者**：需管理多版 Prompt 的工程師、研究員與產品團隊。
- **核心價值**：以最少操作完成 prompt 版本紀錄與檢索，對應「實驗可重現、A/B 比較、回滾」等 AI 落地痛點；為後續 v2.0（匯出、標籤篩選、與實驗紀錄綁定）預留介面與資料結構。與業界方案（如 LangSmith、W&B prompt 管理）的差異：本工具為輕量、離線、規格驅動、易擴充，適合教學與二次開發。
- **程式碼規模（對應作業「約 200–500 行」）**：以 **`main.py` + `storage.py` + `formatting.py` + `constants.py`** 合計計入（不含測試、不含空白行與純註解行）。`main.py` 刻意維持薄層（CLI 路由與委派），將儲存與輸出／驗證拆至模組，故**單檔** `main.py` 可能低於 200 行，**合計**仍落在作業規模內。

---

## 2. CLI 介面規格（Interface Specification）

### `python main.py <command> [options]`

**契約說明**：所有參數均以 **option** 傳入，不使用位置參數（positional arguments），以利 v2.0 擴充子指令時不產生解析衝突。

| 指令 | 參數 | 說明 | 範例 |
|------|------|------|------|
| `version` | 無 | 顯示 promptctl 版本 | `python main.py version` |
| `add` | `--name TEXT` `--body TEXT` 或 `--file PATH` `[--tag TEXT]` | 新增一筆 prompt；body 由 `--body` 或 `--file`（從檔案讀取）二擇一；可選多個 `--tag` | `python main.py add --name "v1-sentiment" --body "你是一個..."`、`python main.py add --name "v2" --file prompt.txt` |
| `list` | `[--tag TEXT]` `[--all]` `[--limit N]` `[--reverse]` `[--format text\|json]` | 列出 prompt。`--tag` 可多次指定；`--limit N` 最多 N 筆；`--reverse` 新到舊；`--format json` 輸出 JSON | `python main.py list`、`python main.py list --tag prod --limit 5 --format json` |
| `get` | `--id INT` `[--body-only]` | 依 id 輸出單筆；`--body-only` 僅輸出 body（便於 pipe） | `python main.py get --id 1`、`python main.py get --id 1 --body-only` |
| `export` | `--id INT` `[--output PATH]` | 將該 id 的 body 匯出至檔案或 stdout；未給 `--output` 則輸出 body 至 stdout | `python main.py export --id 1 -o out.txt` |
| `delete` | `--id INT` | 依 id 刪除一筆，輸出 `Deleted: [id] {name}` | `python main.py delete --id 1` |
| `diff` | `--id1 INT` `--id2 INT` | 輸出兩筆 prompt body 的差異（unified diff）；若相同則輸出 `No differences.` | `python main.py diff --id1 1 --id2 2` |

### 參數說明

| 參數 | 型別 | 必填 | 說明 |
|------|------|------|------|
| `--name` | str | add 必填 | Prompt 顯示名稱，不強制唯一但建議唯一以便辨識 |
| `--body` | str | add 與 --file 二擇一 | Prompt 本文（直接字串） |
| `--file` | path | add 與 --body 二擇一 | 從檔案讀取 body（utf-8） |
| `--tag` | str | 選填 | 標籤，可多次使用；list 時篩選含任一指定 tag 的項目 |
| `--all` | flag | 選填 | list 時列出全部（預設即全部，保留供 v2 語意擴充） |
| `--limit` | int | 選填 | list 時最多列出 N 筆；須為正整數 |
| `--reverse` | flag | 選填 | list 時依 id 新到舊排序 |
| `--format` | text \| json | 選填 | list 輸出格式，預設 text |
| `--body-only` | flag | 選填 | get 時僅輸出 body |
| `--output` / `-o` | path | 選填 | export 時寫入檔案；未指定則輸出至 stdout |
| `--id` | int | get/delete/export 必填 | 紀錄 id（自動遞增） |
| `--id1` / `--id2` | int | diff 必填 | 要比對的兩筆 id |

---

## 3. 資料模型（Data Model）

### PromptEntry

| 欄位 | 型別 | 說明 | 必填 |
|------|------|------|------|
| id | int | 唯一識別碼，自動遞增 | ✅ |
| name | str | 顯示名稱 | ✅ |
| body | str | Prompt 本文 | ✅ |
| tags | list[str] | 標籤列表，預設 [] | 選填 |
| created_at | str | 建立時間，ISO 8601 | ✅ |

v1.0 不暴露額外 metadata 欄位；若 v2.0 新增欄位，儲存層讀取時可透過 normalize 補齊，以保舊資料相容。

---

## 4. 模組架構（Module Design）

```mermaid
graph TD
    A[main.py CLI 入口與輸出] --> B[constants / formatting]
    A --> C[storage 模組]
    C --> D[Storage ABC]
    D --> E[JSONStorage 實作]
    E --> F[prompts.json]
```
（main 透過 `get_storage()` 取得 Storage 實例；輸出與驗證委由 formatting、常數委由 constants。）

**Repository／Port 與 Adapter**：`Storage` ABC 為 **persistence port**（亦可稱 **Repository 介面**）：定義 prompt 紀錄的讀寫契約，與 CLI／展示層無關。`JSONStorage` 為 v1 之具體 **Repository 實作**。v2 若需「讀舊 JSON、寫新後端」或雙寫，可於儲存層新增 **Adapter**（或遷移腳本）包裝／轉接，而不改 CLI 對 `Storage` 方法之呼叫。

**持久化邊界**：prompt 紀錄（`prompts.json` 或日後其他後端）**僅**經由 `Storage` 實作讀寫；main 不直接 `open`／`json.load` 資料檔。`add --file` 從**使用者指定路徑**讀入 body、`export --output` 將 body 寫入**使用者指定路徑**，屬 CLI 與使用者的檔案契約，與儲存層分離。**`JSONStorage`** 為 `Storage` 抽象之 v1 具體實作；v2 可新增例如 `SQLiteStorage` 或 Adapter（雙寫／遷移）而不改 CLI 對 `Storage` 的呼叫方式。

**未來 Web／HTTP 介面（前瞻）**：若新增網頁或 REST API，業務邏輯應與 CLI 相同，**僅透過 `Storage`（或 `get_storage()`）** 存取 prompt 資料，**不**繞過 Repository 直接讀寫 `prompts.json`；HTTP 層只處理路由、認證、請求／回應格式，與持久化細節隔離。

- **main.py**：Click 群組註冊 version / add / list / get / export / delete / diff。add 支援 `--body` 或 `--file`；list 支援 `--limit`、`--reverse`、`--format text|json`；get 支援 `--body-only`；export 支援 `--id` 與 `--output`。每指令內呼叫 `get_storage()` 取得 Storage；驗證與輸出委由 `formatting`、常數取自 `constants`。add 成功後依序呼叫 `AFTER_ADD_HOOKS`（v1 為空）。
- **constants.py**：集中 VERSION、BODY_PREVIEW_LEN、ENCODING 等常數，利於測試與調整。
- **formatting.py**：list/get/export/diff 之輸出格式化與 name/body/limit 驗證，保持 main 可讀性。
- **storage.py**：定義 `Storage` ABC 與 `get_storage(backend=..., path=...)`；`list_entries` 支援 `limit`、`reverse`。支援 `set_storage_override(storage)`。v1 預設 `prompts.json`，路徑可由 `PROMPTCTL_DATA_PATH` 覆寫。
- **prompts.json**：預設儲存檔，陣列 of PromptEntry。

---

## 5. 錯誤處理規格（Error Handling）

| 情境 | 預期行為 | 退出碼 |
|------|----------|--------|
| get/delete/diff 指定之 id 不存在 | stderr 輸出 `Error: ID not found` | 1 |
| add 缺少 --name、或同時缺 --body 與 --file；get 缺 --id；delete 缺 --id；diff 缺 --id1 或 --id2 | 輸出 usage hint 或 `Error: Must provide --body or --file.` | 2 |
| add --file 指定之檔案不存在或無法讀取 | stderr 輸出 `Error: File not found: <path>` 或 `Error: Cannot read file <path>: <reason>`（與實作 ClickException 一致） | 2 |
| list --limit 非正整數 | stderr 輸出 `Error: --limit must be a positive integer` | 2 |
| 正常執行 | 無錯誤輸出至 stderr | 0 |

---

## 6. 測試案例（Test Cases）

**執行環境**：建議自 repo root 執行（`cd <repo_root>` 後再跑 pytest 或 run_tests.sh）。CLI/storage 使用絕對路徑，故 cwd 非 repo root 時測試仍可通過；`v1/tests/conftest.py` 在非 repo root 時僅會警告。案例 #11 驗證 process cwd 非 repo root 時 `list` 行為不變。**可重現性**：若於同一次 pytest 進程內混跑 `v1/tests` 與 `v2/tests`，**`v1/cross_version_isolation.py`**（由兩側 `tests/conftest.py` 匯入）會在收集測試時切換 `sys.path` 並清除對方版本之頂層模組（如 `formatting`、`storage`），避免誤 import 錯版導致結果不穩。

執行方式：自 repo root 執行 `python v1/main.py ...` 或先 `cd v1` 再 `python main.py ...`。測試：`bash v1/tests/run_tests.sh` 或 `pytest v1/tests/test_sdd_compliance.py -v`。

**通過條件**均以「退出碼 + 輸出是否含關鍵字／結構特徵」等行為描述，避免寫死絕對字串。**list 最低契約**：輸出每筆至少包含 `[id]` 與該筆的 name（例如 `[1] p1`）。

| # | 輸入指令 | 預期輸出 | 通過條件 |
|---|----------|----------|----------|
| 1 | `python main.py add --name "p1" --body "Hello"` | stdout 含 `Added:`、id 與名稱 | exit 0，stdout 含 "Added" 且含 "p1" |
| 2 | `python main.py list` | 列出至少一筆，含 [id] 與 name | exit 0，stdout 含 "[1]" 且含 "p1"（結構化特徵） |
| 3 | `python main.py get --id 1` | 輸出該筆 name、body、created_at | exit 0，stdout 含 "p1" 且含 "Hello" |
| 3b | `add --name "x" --file PATH`（PATH 為含內容之檔案） | 新增成功，get --id 1 輸出含該檔案內容 | exit 0，Added 含名稱；get 輸出含檔案 body 內容（對應 test_03b） |
| 4 | `python main.py delete --id 1` | stdout 含 `Deleted:`、id 與名稱 | exit 0，stdout 含 "Deleted" 且含 "p1" |
| 5 | `python main.py get --id 999` | stderr 含 `Error: ID not found` | exit 1，stderr 含 "ID not found" |
| 6 | 先 add 一筆 --tag t1、再 add 一筆無 tag；`list --tag t1` | 僅列出含 tag t1 的項目 | exit 0，list 輸出筆數=1；**自動化測試**以每筆條目第一行 `[id] name` 擷取之 name 列表比對（與「全文不含另一 name」等價且較不易受 body 子字串干擾） |
| 7a | 新增兩筆 body 相同後 `python main.py diff --id1 1 --id2 2` | 輸出 `No differences.` | exit 0，stdout 含 "No differences" |
| 7b | 新增兩筆 body 不同後 `python main.py diff --id1 1 --id2 2` | 輸出兩筆 body 差異 | exit 0，stdout 非空且**不含** "No differences"；**v1 實作**為 `difflib.unified_diff`，通過條件另須滿足下列**任一**：stdout 含 unified diff 慣用標記 `---` 或 `+++`，**或** stdout 同時含 `id=1` 與 `id=2`（fromfile/tofile 標籤，見 `formatting.format_diff_fromfile_tofile`）。若未來 v2+ 改為其他 diff 格式，須在 SDD 另列該格式之可驗證特徵，不得與自動化測試脫鉤。 |
| 8 | `python main.py add`（未給 --name/--body） | usage hint 或錯誤訊息 | exit 2，且（stderr 含 "Error" 或 "Must provide" 或 "required"）**或**（stdout+stderr 合併含 "Usage"／"Options"／"usage"），二擇一即通過，避免綁死框架文案 |
| 9 | `python main.py list` 且尚無任何資料 | 空 list（無 `[id]` 條目行）或明確空狀態訊息 | exit 0，且（list 結構化條數=0，即無符合 `[id] name` 之條目行）**或** stdout 含 `formatting.empty_list_message()` 所回傳之全文（v1 預設 `No prompts found.`），與程式單一來源一致，避免僅用「no」+「prompt」等鬆散關鍵字導致 i18n 或改文案後測試與規格不同步 |
| 10 | `python main.py delete --id 999` | stderr 含 `Error: ID not found` | exit 1 |
| 11 | 以 **process cwd = 非 repo root**（如暫存目錄）執行 `python main.py list`（無資料）；或先 add 一筆再於非 repo root cwd 下 list | 與 repo root 時一致：exit 0，空 list 或含剛 add 之筆 | **自動化驗證時應顯式設定環境變數 `PROMPTCTL_DATA_PATH`** 指向同一資料檔（絕對路徑），以隔離「process cwd」與「實際讀寫檔案路徑」，避免未設變數時誤判為 cwd 無關性失效。通過條件：exit 0，且（list 結構化條數=0 或 stdout 含 `empty_list_message()` 全文）；或先於任一路徑 add 一筆後，再以 cwd≠repo root 執行 list，stdout 含該筆 name |

**測試案例與程式對應**：表 #1–#10 ↔ test_01–test_10（§6.1–§6.10）；表 #3b（add --file）↔ test_03b；表 #7a/#7b 對應 test_07／test_08；表 #10（delete 不存在）↔ test_11；表 #11（cwd 無關性）↔ test_12。案例 #11 建議在測試中顯式設定 `PROMPTCTL_DATA_PATH` 指向同一資料檔，避免環境覆寫導致 cwd 與路徑分離的誤判。

測試案例 1–12 與上表對應（#7 涵蓋 body 相同與相異兩種情境；#10 為 delete 不存在的 id；#11 為 cwd 無關性）。以上為 v2.0 向下相容性驗證基準；v2.0 不得變更既有指令之參數名稱與輸出行為，僅可新增指令或參數。

---

## 7. v2.0 擴充預留（Extension Hooks）

以下為 v2.0 可能延伸方向之預留說明，實際以 `v2/requirements_v2.md` 為準。

| 擴充類型 | v1 預留方式 |
|----------|-------------|
| 替換儲存（JSON → SQLite／遠端 API） | Storage ABC + `get_storage(backend=..., path=...)` 與 `set_storage_override()`；路徑可由 `PROMPTCTL_DATA_PATH` 指定。 |
| 新增指令（如 export、search） | 全 option 設計，無位置參數，子指令擴充不衝突。 |
| 新增欄位（如 metadata、version） | 儲存為 list of dict，讀取時可 normalize 補齊，舊資料相容。 |
| add 後**同步**副作用（如 logging、同步 HTTP） | `main.AFTER_ADD_HOOKS`：add 成功後依序呼叫，傳入 entry；v3 僅需 append 鈎子。**非同步／不阻塞**（Webhook 非阻塞、重試佇列）則需改鈎子介面或另建模組，非本版預留。 |

v1 設計已預見上述延伸方向；v2.0 僅需「實作新後端／註冊新指令／擴充欄位」。v3 同步副作用可僅註冊鈎子；非同步／不阻塞情境屬架構變更。
