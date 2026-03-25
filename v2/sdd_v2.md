# Prompt 版本控管 CLI — SDD v2.0

## 1. 專案概覽（Project Overview）

- **程式名稱**：promptctl
- **版本**：v2.0
- **一句話描述（Elevator Pitch）**：輕量 CLI 工具，用於儲存、查詢與比對 Prompt 版本，便於 AI 落地時追蹤「哪個 prompt 產生哪個結果」、A/B 測試與回滾；v2.0 在**不破壞 v1.0 CLI 契約**前提下，擴充 **`list --search`**、**`rename`**、**`update`／`version`**、**`diff` 標頭含版本** 等，其餘見 `v2/requirements_v2.md`。
- **目標使用者**：需管理多版 Prompt 的工程師、研究員與產品團隊。
- **核心價值**：以最少操作完成 prompt 版本紀錄與檢索；v2.0 支援關鍵字搜尋、**不改 id／時間戳**之改名，以及 **body 修訂時遞增 `version`**，無需刪除重加。
- **程式碼規模**：以 **`main.py` + `storage.py` + `formatting.py` + `constants.py`** 合計計入（不含測試、不含空白行與純註解行）。`main.py` 刻意維持薄層，儲存與輸出／驗證拆至模組。

---

## 2. CLI 介面規格（Interface Specification）

### `python main.py <command> [options]`

**契約說明**：所有參數均以 **option** 傳入，不使用位置參數。v1.0 已定義之指令、參數名稱與行為**不可刪除或修改**，僅可**新增**；本版新增之選項以「可選」方式加入，未帶入時行為與 v1.0 一致。

| 指令 | 參數 | 說明 | 範例 |
|------|------|------|------|
| `version` | 無 | 顯示 promptctl 版本 | `python main.py version` |
| `add` | `--name TEXT` `--body TEXT` 或 `--file PATH` `[--tag TEXT]` | 同 v1.0 | `python main.py add --name "v1-sentiment" --body "你是一個..."` |
| `list` | `[--tag TEXT]` `[--search TEXT]` `[--all]` `[--limit N]` `[--reverse]` `[--format text\|json]` | 列出 prompt；**v2.0 新增 `--search`**（見下「### `list` 指令」） | `python main.py list --search "sentiment" --tag prod --format json` |
| `get` | `--id INT` `[--body-only]` | 同 v1.0 | `python main.py get --id 1` |
| `export` | `--id INT` `[--output PATH]` | 同 v1.0 | `python main.py export --id 1 -o out.txt` |
| `delete` | `--id INT` | 同 v1.0 | `python main.py delete --id 1` |
| `rename` | `--id INT` `--name TEXT` | **v2.0 新增**：僅更新顯示名稱；`id`、`body`、`tags`、`created_at`、`version` 不變 | `python main.py rename --id 1 --name "new-title"` |
| `update` | `--id INT` `--body TEXT` 或 `--file PATH` | **v2.0 新增**：更新 body，`version` 遞增 1；見下「### `update` 指令」 | `python main.py update --id 1 --body "新內文"` |
| `diff` | `--id1 INT` `--id2 INT` | 同 v1.0 **參數**；**v2.0** unified diff 之 **fromfile／tofile** 可含 `id=X (vN)`（見「### `diff` 指令」） | `python main.py diff --id1 1 --id2 2` |

### `list` 指令（v2.0 擴充 — 可執行規格）

**目的**：在既有 `--tag` 篩選之外，支援以關鍵字**搜尋** `name` 與 `body`，符合 `v2/requirements_v2.md` 需求一。

| 項目 | 規格 |
|------|------|
| **參數** | `--search TEXT`，選填。 |
| **比對欄位** | 針對每一筆 `PromptEntry`，若 **`name`** 或 **`body`** 任一欄位之字串**包含**搜尋關鍵字即為命中（兩欄位為 **OR**）。 |
| **大小寫** | **不分大小寫**（實作：比對前將關鍵字與 name、body 做為小寫後做子字串比對）。 |
| **與 `--tag` 的關係** | 若同時指定 `--tag`（可多次）與 `--search`，結果為 **AND**：僅列出**同時**滿足「tag 篩選規則（v1 語意：含任一指定 tag）」與「搜尋命中」的項目。 |
| **篩選順序（語意）** | 先套用 **tag 篩選**（與 v1 相同），再於結果上套用 **search**；最後對結果集做 **依 id 排序**（`--reverse` 時新到舊）、再 **truncate**（`--limit N`）。實作可單次合併條件，但結果須與上述語意一致。 |
| **空關鍵字** | 若 `--search` 未指定，或指定為空字串／僅空白，**不套用**搜尋條件，行為與 v1.0 `list` 完全相同。 |
| **與 `--limit` / `--reverse` / `--format`** | 與 v1.0 相同，**作用於篩選後**的列表；不得因加入 `--search` 而改變既有旗標語意。 |
| **無符合項目** | exit **0**；輸出與 v1 空列表一致（`formatting.empty_list_message()`，預設 `No prompts found.`）。 |

**儲存層契約**：`Storage.list_entries(tags=..., limit=..., reverse=..., search=...)`，其中 `search` 型別為 `Optional[str]`；為 `None` 或空白時不套用搜尋。JSON 實作見 `v2/storage.py` 之 `_entry_matches_search`。

### `rename` 指令（v2.0 新增 — 可執行規格）

**目的**：在不刪除／不重新增筆的前提下變更 **顯示名稱**，保留 **`created_at`** 與 **`id`**，符合 `v2/requirements_v2.md` 需求二。

| 項目 | 規格 |
|------|------|
| **參數** | `--id INT`（必填）、`--name TEXT`（必填） |
| **名稱驗證** | 使用 `formatting.validate_name`（與 `add` 相同；空白／空字串 → **exit 2**，stderr 含錯誤說明） |
| **成功時** | 僅更新該筆之 **`name`**；**`id`、`body`、`tags`、`created_at`、`version`** 不變 |
| **儲存層** | `Storage.rename(entry_id, name) -> Optional[dict]`；成功回傳更新後之 entry，`None` 表示 id 不存在 |
| **id 不存在** | 與 `get`／`delete` 相同：stderr `Error: ID not found`、**exit 1** |
| **成功訊息** | stdout：`Renamed: [id] {name}`（`name` 為新名稱） |

### `update` 指令（v2.0 新增 — 可執行規格）

**目的**：在單一 id 上修訂 **body**，並以 **`version`** 整數記錄「第幾版」，符合 `v2/requirements_v2.md` 需求三。

| 項目 | 規格 |
|------|------|
| **參數** | `--id INT`（必填）；`--body TEXT` 或 `--file PATH`（二擇一，語意與 `add` 相同） |
| **body 驗證** | `formatting.validate_body`；未提供 body／檔案或內容空白 → **exit 2**（文案與 `add` 一致） |
| **成功時** | 該筆 **`body`** 替換為新內容；**`version ← 原 version + 1`**；**`id`、`name`、`tags`、`created_at` 不變** |
| **新筆（`add`）** | 建立之 Prompt 之 **`version` 初始為 1**（使用者不可於 CLI 指定） |
| **舊資料** | 無 `version` 欄位之 JSON 於**讀取時**視為 **1**（`storage._normalize_version`／`setdefault`），無需手動遷移檔案 |
| **儲存層** | `Storage.update(entry_id, body) -> Optional[dict]` |
| **id 不存在** | 與 `get`／`delete`：stderr `Error: ID not found`、**exit 1** |
| **成功訊息** | stdout 必含 **id、name、新 version**，格式：`Updated: [id] {name} (version {n})` |

**`get`／`list --format json` 輸出**：`get` 之文字輸出含一行 **`version: {n}`**；`list` 之 text 每筆含縮排行 **`version: {n}`**；JSON 物件含 **`version`** 鍵（見 `formatting.entry_to_plain_dict`）。

**設計取捨（歷史 body）**：**不**於儲存層保留舊版 body 快照；`update` 覆寫單一 `body` 欄位。理由：實作單純、與現有 `diff`（比對兩筆**不同 id** 之當前 body）一致；若需同一 id 之歷史比對，可於未來另增欄位或指令，非本版範圍。

### `diff` 指令（v2.0 擴充 — 可執行規格）

**目的**：在 **`difflib.unified_diff`** 的 **fromfile／tofile** 標籤（即輸出中 `---`／`+++` 相關列所附檔名位置）標示 **id** 與（若可得）**version**，符合 `v2/requirements_v2.md` 需求四。

| 項目 | 規格 |
|------|------|
| **CLI** | 僅 **`--id1`**、**`--id2`**，與 v1.0 相同；**不新增**參數 |
| **實作位置** | `formatting.format_diff_fromfile_tofile(id1, id2, entry1=None, entry2=None)`；`main.py` 之 `diff` 於取得兩筆 entry 後傳入 |
| **標籤格式** | 若 entry **含有** `version` 鍵且可轉為 `int`：**`id={id} (v{N})`**；若無 `version` 鍵、值為 `None`、或無法轉 int：**`id={id}`**（graceful，不拋錯、不輸出錯誤訊息） |
| **向後呼叫** | 僅傳兩個 id（`entry1`/`entry2` 預設 `None`）時，行為與舊版相同：`id=id1`、`id=id2` |

### 參數說明（補充 v2.0）

| 參數 | 型別 | 必填 | 說明 |
|------|------|------|------|
| `--search` | str | 選填 | **v2.0**。關鍵字；對 **name** 與 **body** 做**不分大小寫**之**子字串**比對；與 `--tag` 並用為 **AND**。 |
| `rename` 之 `--name` | str | rename 必填 | **v2.0**。新顯示名稱；驗證同 `add` 之 `validate_name` |
| `update` 之 `--body` / `--file` | str / path | 與 `add` 二擇一 | **v2.0**。新 body；驗證同 `add` |

（其餘參數與 v1.0 SDD 相同，此處不重複；實作以 `v1/sdd_v1.md` §2 為準，並以上表為 v2 增量。）

### PRD 背景與驗收範圍對照（避免口語需求與凍結規格混淆）

`requirements_v2.md` 之**背景說明**為客戶痛點敘事；**驗收標準**（該檔 §「驗收標準」）為可測行為。以下為常見**挑毛病點**之工程回覆，並凍結為本版契約：

| 議題 | 說明 |
|------|------|
| **背景§第一（grep 式搜尋）** | 對應 **`list --search`**：`name`／`body` **子字串**、**不分大小寫**；**非** regex、**非**全文索引。與 `requirements_v2.md` **驗收標準 #1** 一致；細節見 §2 參數表與 `list` 小節。 |
| **背景§第二（同名多版本演進線）** | 驗收清單**未**要求「依名稱聚合多 id」或「時間軸檢視」。本版以 **`version` 整數**（單一 id 上修改次數）、**`rename`**（保留 id／時間戳）、**`diff --id1/--id2`**（兩筆當前 body）回應「追蹤／改名／比對」；**未**實作「同一 logical prompt 跨多筆紀錄之家族檢視」——列為可能之 v3 範圍。 |
| **背景§第三（修改與紀錄有關聯、不必重貼整段）** | 以 **`update`** 就地改 body，並以 **`version`** 遞增表「修訂次數」；**不**保留歷史 body 快照（PRD 允許之取捨，見 §2 `update` 設計取捨段）。 |
| **`update` 新 body 與舊 body 完全相同** | 每次成功執行 **`update` 仍遞增 `version`**（視為一次修訂動作）。若日後需求為「內容未變則不遞增」，需另列規格與測試。 |
| **`name` 是否全域唯一** | PRD 未要求；**允許**多筆同名，與 v1 一致。 |
| **`--search` 語意** | **純子字串**、**不分大小寫**；**非** regex、**非**全文索引；避免客戶誤以為支援 `.*` 或效能保證。 |
| **舊 JSON 結構異常** | 檔案非陣列或解析失敗時，實作以**空列表**處理可啟動；**生產環境**應備份資料檔（本工具不另做自動備份）。 |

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
| version | int | 版本號，**自 1 起**；`add` 建立為 1，每次 **`update` 成功後遞增 1**；**`rename` 不改** | ✅（讀取時若缺欄則視為 1 並 normalize） |

**Normalize**：自 JSON 載入時若缺 `version` 或無法轉為 int，視為 **1**（見 `v2/storage.py` 之 `_normalize_version`）。寫入檔案之新資料皆含 `version`。

---

## 4. 模組架構（Module Design）

**import 關係（與下圖一致）**：`main.py` 匯入 `constants`、`formatting`、`storage.get_storage`；`storage.py` 內含 `Storage`／`JSONStorage` 並讀寫 `prompts.json`；`diff` 於 `main.py` 使用標準庫 `difflib.unified_diff`，`fromfile`／`tofile` 字串由 `formatting.format_diff_fromfile_tofile` 產生。

```mermaid
graph TD
    M[main.py] --> C[constants.py]
    M --> F[formatting.py]
    M --> SM[storage.py]
    SM --> A[Storage ABC]
    A --> J[JSONStorage]
    J --> P[(prompts.json)]
```

**list 資料流（v2.0）**：`list` 指令解析 `--tag`、`--search`、`--limit`、`--reverse`、`--format` → 呼叫 `get_storage().list_entries(...)`（執行時為 `JSONStorage`）→ 回傳之 `List[dict]` 以 `formatting` 輸出為 text 或 json。

**核心流程（list 含 search）**：

```mermaid
sequenceDiagram
    participant User
    participant CLI as main.py list
    participant S as get_storage / JSONStorage
    participant FM as formatting

    User->>CLI: list --search KEY [--tag T ...]
    CLI->>S: list_entries(tags, search, limit, reverse)
    S-->>CLI: filtered entries
    alt format json
        CLI->>FM: format_list_as_json(entries)
    else format text
        CLI->>FM: format_entry_for_list per entry
    end
    CLI-->>User: stdout
```

**與實作對齊說明**：上圖為 list **主路徑**；實際 `list_cmd` 在呼叫 `get_storage()` 前尚經 **`formatting.validate_limit`**；若篩選結果為空則只 **`empty_list_message()`** 早退、不呼叫 `format_list_as_json`／`format_entry_for_list`。架構圖未畫 **`click`**／**`difflib`**（標準庫／第三方），僅畫本專案模組。

**update 指令流程（v2.0 最複雜功能）**：

```mermaid
flowchart TD
    A["User: update --id N --body TEXT / --file PATH"] --> B{body 與 file 皆未提供？}
    B -- 是 --> C["validate_body 拋 ValueError → exit 2"]
    B -- 否 --> D{使用 --file？}
    D -- 是 --> E["_read_body_from_file(path)"]
    D -- 否 --> F["body = TEXT"]
    E --> G["validate_body(body)"]
    F --> G
    G -- 不合法 --> C
    G -- 合法 --> H["storage.update(entry_id, body)"]
    H --> I{entry 存在？}
    I -- 否 --> J["exit_id_not_found() → exit 1"]
    I -- 是 --> K["body 覆寫 · version += 1 · _save()"]
    K --> L["stdout: Updated: [id] name (version N)"]
```

**Repository**：`Storage` ABC；`list_entries` 含 `search`；**`rename(entry_id, name)`**；**`update(entry_id, body)`** 遞增 `version`。v2 目前僅 `JSONStorage` 實作；持久化邊界與 v1 相同（prompt 資料僅經 `Storage`）。

**未來 Web／HTTP 介面（前瞻）**：與 `v1/sdd_v1.md` §4 相同——新介面應**只依賴 `Storage`／`get_storage()`** 存取資料，不直接讀寫 `prompts.json`，以維持與 CLI 同一契約。**測試可重現性**：自 repo root 跑 `pytest v2/tests` 時，**`v1/cross_version_isolation.py`**（由 **`v2/tests/conftest.py`** 動態載入）會在收集階段隔離 v1／v2 同名頂層模組（`formatting`、`storage` 等），避免與 `v1/tests` 混跑時誤載入錯版模組。

---

## 5. 錯誤處理規格（Error Handling）

與 v1.0 相同；`list` 之非法 `--limit` 仍為 exit 2。**`rename`** 若 `--name` 未通過 `validate_name`，**exit 2**。**`update`** 若缺 `--body`／`--file` 或 body 不合法，與 **`add`** 相同（**exit 2**）。見 `v1/sdd_v1.md` §5。

---

## 6. 測試案例（Test Cases）

**向下相容**：`v1/sdd_v1.md` §6 案例 **#1–#12** 以 **`python v2/main.py`** 執行時，通過條件與 v1.0 相同（驗證基準）。

**v2.0 增量（list --search）** — 建議自動化：`v2/tests/test_req01_search.py`。

| # | 輸入指令 | 預期行為 | 通過條件 |
|---|----------|----------|----------|
| S1 | 兩筆資料後 `list --search "關鍵字"` | 僅列出 name 或 body 含該子字串之項目（不分大小寫） | exit 0；stdout 不含未命中之 name |
| S2 | `list --tag t1 --search "needle"` | 同時滿足 tag 與搜尋 | exit 0；列出筆數與內容符合 AND |
| S3 | `list --search "不存在子字串xyz"` | 空結果 | exit 0；stdout 為 `empty_list_message()` 或無 `[id]` 條目行 |
| S4 | `list --search "kw" --reverse --limit 1 --format json` | 與既有旗標協作 | exit 0；json 含預期 id／name |

**v2.0 增量（rename）** — 建議自動化：`v2/tests/test_req02_rename.py`。

| # | 輸入指令 | 預期行為 | 通過條件 |
|---|----------|----------|----------|
| R1 | `add` 後 `rename --id 1 --name "新"` 再 `get --id 1` | name 更新；body 不變 | exit 0；get 含新 name 與原 body |
| R2 | rename 前後 `get` 之 `created_at` 行相同 | 時間戳不變 | 兩次 stdout 中 `created_at:` 行一致 |
| R3 | `rename --id 999 --name "x"`（不存在） | 與 get 不存在一致 | exit 1；stderr 含 `ID not found` |

**v2.0 增量（`version` / `update`）** — 建議自動化：`v2/tests/test_req03_versioning.py`。

| # | 輸入指令 | 預期行為 | 通過條件 |
|---|----------|----------|----------|
| U1 | `add` 後 `get --id 1` | 顯示 version | stdout 含 `version: 1` |
| U2 | `update --id 1 --body "新"` 後 `get` | body 更新且 version 為 2 | stdout 含 `body: 新`（或新內文）與 `version: 2` |
| U3 | 同一筆連續 `update` 兩次後 `get` | version 為 3 | stdout 含 `version: 3` |
| U4 | 手寫無 `version` 欄位之 `prompts.json` 再 `get` | 不崩潰 | exit 0；`version: 1` |
| U5 | `list --format json` | 每筆含 version | JSON 物件含 `version` 鍵 |

**v2.0 增量（`diff` 標頭）** — 建議自動化：`v2/tests/test_req04_diff_headers.py`。

| # | 輸入指令 | 預期行為 | 通過條件 |
|---|----------|----------|----------|
| D1 | 兩筆不同 body 後 `diff --id1 1 --id2 2` | unified diff 標籤含 version | stdout 含 `id=1 (v1)` 與 `id=2 (v1)`（或當下 version） |
| D2 | 其中一筆經 `update` 後再 diff | 兩側 version 可不同 | stdout 同時含預期之 `(v…)` |
| D3 | `format_diff` 單元測試：無 `version` 鍵之 dict | 僅 `id=` | 不拋錯；標籤無 `(vN)` |

執行方式：自 repo root 執行 `pytest v2/tests/ -v`。

---

## 7. 向下相容性設計（Backward Compatibility）

### 保留的 v1.0 介面

| v1.0 指令／參數 | v2.0 行為 | 是否相容 |
|-----------------|-----------|----------|
| `add` / `export` / `delete` / `version` | 與 `sdd_v1.md` 一致（參數與行為） | ✅ |
| `diff` | **`--id1`／`--id2` 參數與 v1 相同**；stdout 之 unified diff **標籤列**可多出 `(vN)`，**不**改變比對邏輯與退出碼 | ✅ |
| `get`（未帶 `--body-only`） | 在 v1 約定之欄位外**新增**一行 `version:`（**附加資訊**）；仍含 `name`、`body` 等 v1 §6 驗證所需關鍵字 | ✅ |
| `list`（text／json） | 可新增 **version** 相關輸出；**不**改變 `--tag`／`--search`／排序／limit 語意 | ✅ |
| `list` 未帶 `--search` | 與 v1.0 完全相同 | ✅ |
| `list` 之 `--tag`、`--limit`、`--reverse`、`--format` | 語意不變；`--search` 為新增可選參數 | ✅ |

### 破壞性變更（Breaking Changes）— Optional

本版本**無** Breaking Changes。

### 遷移策略（Migration Strategy）— Optional

- 本 PRD **未**要求將 JSON 換成 SQLite 或引入 `migrate.py`。
- 舊版 `prompts.json` 若無 `version` 欄位，於 **`JSONStorage` 讀取時**經 `_normalize_version` 視為 `1` 並寫回一致資料，**無需**離線遷移腳本。
- 若未來改為 SQLite，可另增 `SQLiteStorage` 與選擇性 `migrate.py`，仍應經 `Storage` 埠、不繞過 CLI 契約。

### 與 v1/sdd_v1.md §7（擴充預留）之對照

| v1 §7 預留 | v2.0 狀態 |
|------------|-----------|
| Storage ABC／`get_storage`／換後端 | 仍為 `JSONStorage`；介面已擴充 `search`／`rename`／`update` |
| 全 option、子指令擴充 | 新增 `rename`、`update`；`list` 新增 `--search` |
| 新欄位 normalize | **`version`** 於讀取時補齊 |
| `AFTER_ADD_HOOKS`（同步） | 行為保留；v2 未新增非同步需求 |

### 與 v1 程式碼目錄

- **`v1/`** 目錄凍結，不予修改；v2 實作於 **`v2/`**。

---

## 8. 與 `v2/requirements_v2.md` 之對應（實作進度）

| 需求 | 狀態 |
|------|------|
| 需求一：`list --search` | **已實作**（本文件 §2「`list` 指令」） |
| 需求二：`rename` | **已實作**（本文件 §2「`rename` 指令」） |
| 需求三：`update`／`version` | **已實作**（本文件 §2「`update` 指令」、§3 `version`） |
| 需求四：`diff` 標頭顯示 version | **已實作**（本文件 §2「`diff` 指令」、`format_diff_fromfile_tofile`） |

---

*本文件為 v2.0 規格；圖表與程式 import／呼叫鏈應保持一致，變更實作時請同步修訂本節。*
