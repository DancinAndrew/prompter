# HW2 — SDD 規格驅動開發：Prompt 版本控管 CLI (promptctl)

```
<repo>/
├── v1/
│   ├── sdd_v1.md
│   ├── main.py
│   ├── requirements.txt
│   └── …（storage.py、formatting.py、constants.py、tests/ 等）
├── v2/
│   ├── requirements_v2.md   ← 助教 Agent 產生
│   ├── sdd_v2.md
│   ├── main.py
│   ├── requirements.txt
│   └── …（同上模組與 tests/）
└── README.md
```

---

## §1 專案簡介

### 設計動機與應用情境

**promptctl** 為輕量 CLI，用於儲存、查詢與比對 Prompt 版本。選擇此題目的核心考量：在 AI 落地實務中，「哪個 prompt 產生哪個結果」是工程師與研究員每天面臨的追蹤難題——需要可重現的版本紀錄、A/B 比較與快速回滾。相較代辦清單或記帳本等 CRUD 應用，Prompt 版本控管直接對應真實工程痛點，且在架構設計上有更多延伸空間（搜尋、版本疊加、diff 標頭等）。

與 LangSmith／W&B 等雲端方案的取捨：本工具離線、無帳號、可自架，適合內網或規格驅動教學。離線優先意味著捨棄雲端協作與團隊權限模型，換取無外網依賴、資料完全自控；維運上少了託管服務，多了本機檔案與備份責任。

**典型使用流程**：

- **實驗追蹤**：實驗前 `add` 當次使用的 prompt（長內容可用 `add --file prompt.txt`），實驗後 `diff --id1 X --id2 Y` 比對。
- **A/B 測試**：同一任務多版 prompt 各 add 一筆、打 tag，用 `list --tag` 篩選後以 `diff` 比較 body 差異。
- **回滾**：保留歷史版本於同一儲存，需要時 `get --id N` 取回舊版內容。

### v1.0 功能

version / add / list / get / export / delete / diff；JSON 儲存，Storage 抽象預留後端替換。add 支援 `--body` 或 `--file`；list 支援 `--tag`、`--limit`、`--reverse`、`--format text|json`；get 支援 `--body-only`；export 可將單筆 body 匯出至檔案或 stdout。程式碼以 `main.py` + `storage.py` + `formatting.py` + `constants.py` 四模組組成（v1 約 350 行）。

### v1.0 → v2.0 演化摘要

v1 以 Storage 抽象、全 option CLI、tags 與讀取時 normalize 為前提；v2 在 `v2/` 擴充 `Storage`（`list_entries` 之 `search`、`rename`、`update`）、延伸 `formatting`（`get`／`list`／JSON 含 `version`、`format_diff_fromfile_tofile` 帶版本標籤），**未**換 SQLite、**未**新增 `migrate.py`（舊 JSON 無 `version` 於讀取時補齊為 1）。演化為「擴充模組與契約」而非重寫 v1。完整契約以 `v2/sdd_v2.md` 為準。

---

## §2 v1.0 設計決策（Design Decisions）

以下說明 v1.0 在設計時為 v2.0 未知延伸**預留**所做的預判與取捨，以及「選 A 不選 B」的具體理由。

### 1. 題目選擇：Prompt 版本控管，而非代辦／記帳

- **選擇**：做「Prompt 版本控管」CLI，而非常見的待辦、記帳、字卡。
- **理由**：Prompt 版本控管對應真實 AI 落地痛點——實驗可重現、A/B 比較、回滾，而代辦或記帳本在架構延伸上空間有限，容易停留在 CRUD 層面。選擇有意義的題目，才能在 v2 擴充時展現架構演化的深度。
- **若不這樣做**：選擇代辦／記帳類題目，v2 擴充大概率仍停留在「加欄位、加排序」，難以展現向下相容與架構前瞻性。

### 2. CLI 介面：零位置參數，全部用 option

- **選擇**：所有指令參數皆為 `--name`、`--body`、`--file`、`--id`、`--id1`/`--id2` 等 option，**不使用** `click.argument()` 或位置參數。
- **理由**：位置參數與未來子指令擴充天生衝突。例如若 `use [DATE]` 用位置參數，日後要加 `use show`、`use reset` 時，`show` 會被當成 DATE 解析而報錯，成為 breaking change。全 option 設計讓新增子指令或新參數時不影響既有解析。
- **若不這樣做**：v2 一旦要為某指令加子指令或新選項，就必須改介面、改規格、破壞向下相容。

### 3. 儲存層：Storage 抽象 + get_storage() + JSON 實作

- **選擇**：`storage.py` 內定義 `Storage` ABC（add, list_entries, get_by_id, delete）與 `get_storage()` 工廠；main 僅經介面存取 prompt 資料，**不直接讀寫 `prompts.json`**。v1 實作為 `JSONStorage`。
- **理由**：v2 若要換 SQLite，僅需讓 `get_storage()` 回傳 `SQLiteStorage()`（或依設定/環境變數選擇），main 與 CLI 契約不變，符合 Open-Closed 原則，擴充點單一明確。`add --file`／`export -o` 另讀寫使用者指定路徑，屬 CLI 邊界而非 Storage 職責。
- **若不這樣做**：若 main 直接依賴模組頂層的 add/list_entries 函式，換後端需改 storage 模組內賦值，擴充路徑較不直觀，測試 mock 也更困難。

### 4. 測試案例：行為特徵，不寫死絕對字串

- **選擇**：SDD §6 通過條件寫成「exit 0 且 stdout 含關鍵字（如 Added、名稱）」「exit 1 且 stderr 含 ID not found」，而非「stdout 完全等於某一句」。
- **理由**：實作微調用字或格式（例如多一個空格、多一行 `version:`）不應讓測試脆裂；行為特徵定義讓 v2 在輸出中**新增**欄位時，既有測試仍可通過。
- **若不這樣做**：v2 的 `get` 多輸出一行 `version: 1` 就會讓 v1 的字串精確比對測試全部失敗，向下相容驗證形同虛設。

### 5. 技術選型：click、JSON、單檔 main

| 選型 | 選擇 | 理由與 Trade-off |
|------|------|------------------|
| CLI 框架 | click | **click vs argparse vs Typer**：argparse 零額外依賴，但子指令需手動註冊與 exit code 處理，規格對照成本高；Typer 基於 click、型別提示驅動，但多一層抽象、除錯時堆疊較深。取 click 的折衷：子指令與 option 直接對應 SDD 表格、錯誤訊息可控制、依賴單一。 |
| v1 儲存 | JSON | 可讀、可 diff、無 schema migration；配合 Storage 抽象，v2 再換 SQLite 不遲。若 v1 就上 SQLite，複雜度與依賴都增加，且不利手動檢視測試資料。 |
| 指令組織 | main 單檔 | v1 規模 200–500 行，單檔易與 sdd_v1.md 一次對照；v2 指令變多再拆模組不遲，且拆分不影響 Storage 介面。 |

### 6. 錯誤處理：退出碼 1 / 2 分明

- **選擇**：id 不存在 → exit 1、stderr `Error: ID not found`；必填缺失 → exit 2（Click 預設 usage 或明確錯誤訊息）。
- **理由**：自動化腳本與 CI 可依退出碼區分錯誤類型；v2 擴充新指令時沿用同一退出碼語意（rename/update 不存在也 exit 1），不破壞既有錯誤契約。

### 7. 資料模型：tags 預留、無多餘 metadata

- **選擇**：PromptEntry 含 id, name, body, tags, created_at；v1 不暴露 metadata 或 version 欄位。
- **理由**：tags 供 list 篩選，且為 v2 標籤／分類擴充預留；欄位精簡可減少 v1 複雜度。v2 若加新欄位（如 `version`），可在儲存層讀取時 normalize 補齊，保舊資料相容——這正是 v2 實際走的路徑。

### 8. diff 輸出：unified diff 格式

- **選擇**：兩筆 body 差異以 `difflib.unified_diff` 輸出，與 git diff 一致。
- **理由**：可被既有工具鏈（patch、程式碼審查流程）理解，且 unified diff 有明確語意（`---`/`+++`/`@@` 標頭）。v2 要在標頭加版本資訊只需擴充 `fromfile`/`tofile` 字串，不破壞 diff 本體。若 v2 要做語意或結構化比較，可另加子指令或 option。

### 9. tags 為 list、可多個 --tag

- **選擇**：每筆 entry 的 tags 為字串陣列；add 時可多次 `--tag`，list 時 `--tag` 可多次、篩選含任一指定 tag 的項目（OR 語意）。
- **理由**：一筆 prompt 可屬多類（如 prod + v2），v2 再加 `--search` 做 AND 組合時不需改資料模型；與常見「多標籤」設計一致。

### 10. 模組職責劃分：薄 main、厚 storage/formatting

- **選擇**：main.py 僅做 CLI 路由與委派；storage.py 負責 CRUD 與後端建構；formatting.py 負責輸出格式與輸入驗證；constants.py 集中常數。
- **理由**：
  - **diff 放在 main 而非 Storage**：diff 屬於「展示／輸出」邏輯，不是儲存契約的一環。若 diff 放進 Storage，未來要支援「僅比對、不取回完整 body」或「伺服端 diff」時會讓介面膨脹。
  - **get_storage 在 storage 不在 main**：後端實作與建構（路徑、backend、override）屬儲存關注點；main 只依賴「取得一個 Storage 實例」的介面，不應知道 JSON vs SQLite。
  - **為何不拆 router + use-case**：v1 規模小，每指令僅數行、直接呼叫 storage + 輸出；多一層 indirection 收益低，v2 若指令變多再抽不遲。
- **若不這樣做**：把 get_storage 或路徑解析放在 main，v2 換後端時就要改 main，違反 Open-Closed。

### v1 → v2 擴充路徑一覽（前瞻性驗證）

| v2 需求類型 | v1 預留方式 | v2 實際改動 |
|-------------|-------------|-------------|
| 替換儲存（JSON → SQLite） | Storage ABC + `get_storage()` | **未**換後端；仍為 `JSONStorage`，PRD 未要求換後端。 |
| 新增指令／選項 | 全 option、無位置參數 | 新增 `rename`、`update`；`list` 新增 `--search`；既有參數名稱不變。 |
| 新增欄位 `version` | list of dict + 讀取 normalize | `_normalize_version`：缺欄視為 1；`add` 寫入 1；`update` 遞增。 |

---

## §3 v2.0 實作說明

### PRD 閱讀方法

先逐條對照 `v2/requirements_v2.md` 的驗收標準，區分「背景敘事」與「可測行為」，再將可執行行為寫入 `v2/sdd_v2.md`（CLI 規格／資料模型／錯誤處理／測試案例），最後才實作 `v2/main.py` 與 `storage`／`formatting`。

對於 PRD 中「刻意保留的模糊性」（例如 `update` 是否保留歷史 body），在 SDD 中明確記載取捨與理由，確保能自圓其說。

### 需求如何映射到 SDD／程式

| PRD 需求 | SDD 落點 | 實作模組 |
|----------|----------|----------|
| **需求一**：`list --search` 關鍵字搜尋 | `v2/sdd_v2.md` §2「`list` 指令」 | `Storage.list_entries(..., search=...)`；`storage._entry_matches_search` |
| **需求二**：`rename` 改名不失時間戳 | §2「`rename` 指令」 | `Storage.rename`；沿用 `validate_name`、與 `get`/`delete` 錯誤一致 |
| **需求三**：`update`／`version` 版本疊加 | §2「`update` 指令」、§3 `version` 欄位 | `Storage.update`；`get`/`list`/JSON 輸出含 `version` |
| **需求四**：`diff` 標頭含版本 | §2「`diff` 指令」 | `formatting.format_diff_fromfile_tofile(id1, id2, entry1, entry2)` |

### 非顯而易見的實作選擇（Trade-off）

- **`list --search` 大小寫策略**：採**不分大小寫**之子字串比對（關鍵字與 name／body 皆轉小寫後比對）。理由：符合「grep 直覺」、減少使用者輸入負擔。PRD 要求「由實作者決定，但需在文件中明確告知」——本 README、`v2/sdd_v2.md` §2、`python v2/main.py list --help` 均已說明此策略。若未來需大小寫敏感或全文索引搜尋，可另加旗標，不影響既有 `--search` 語意。

- **`update` 不保留舊 body 快照**：單一 `body` 欄位就地覆寫；歷史僅以 `version` 整數表「改過幾次」。理由：資料結構簡單、與現有 `diff`（比對兩筆**不同 id** 之當前 body）一致；若需同一 id 多版本內容回溯，需另增欄位或指令（詳見 `v2/sdd_v2.md` §2「update 設計取捨」段）。PRD 明確允許此取捨：「兩種選擇都可接受，但必須能自圓其說。」

- **`diff` 標頭展示分離**：版本標籤在 `formatting.format_diff_fromfile_tofile` 產生，而非 Storage 或 main 內拼接。理由：避免 Storage 承擔展示責任。entry 若缺 `version` 鍵或無法轉 int，標籤 graceful 退回僅 `id=N`，不拋錯不崩潰（PRD 明確要求 graceful）。

- **`update` 語意：即使新舊 body 相同仍遞增 version**：每次成功執行 `update` 視為一次修訂動作。理由：語意單純、不需比對新舊內容；若日後需求為「內容未變則不遞增」，可另列規格與測試。

---

## §4 向下相容性實作細節

### 核心原則：不修改 v1.0 介面

v2 的 add/list/get/export/delete/diff 之**既有**參數名稱、行為、退出碼（id 不存在 → exit 1、必填缺失 → exit 2）與 v1 完全一致。新功能以**新子指令**（`rename`、`update`）或**既有指令之新 optional 參數**（`list --search`）加入，不覆寫既有語意。

### 具體做法

1. **v1 測試全數通過**：`v2/tests/test_sdd_compliance.py` 以 `v2/main.py` 執行 `v1/sdd_v1.md` §6 定義的全部 12 個測試案例，通過條件不變。
2. **附加資訊策略**：v2 在 `get`／`list` 輸出中**新增** `version:` 行，屬附加資訊而非修改既有輸出。v1 的行為特徵測試（關鍵字 + exit code）不因多一行而失效——這正是 v1 §2「設計決策 #4」預見的情境。
3. **舊資料相容**：無 `version` 欄位之 `prompts.json` 於 `JSONStorage` 讀取時經 `_normalize_version` 自動補齊為 1，無需離線遷移腳本。

### Workaround / Adapter 說明

本 PRD **未**要求將 JSON 換成 SQLite，因此無需雙寫 Adapter。若未來換後端，設計上可在儲存層實作 Adapter（如 `migrate.py` 一鍵將 `prompts.json` 匯入 SQLite），避免在指令層出現分支邏輯——main 仍只依賴 `Storage` ABC，不感知底層實作。

### `v1/` 目錄凍結

`v1/` 在 v1.0 截止後未修改任何檔案；所有 v2 實作均在 `v2/` 目錄進行。

---

## §5 架構演化比較

### v1 vs v2 對比

| 面向 | v1.0 | v2.0 |
|------|------|------|
| 儲存層 | `JSONStorage`（CRUD） | 同左；擴充 `list_entries(search=...)`、`rename`、`update` + `_normalize_version` |
| CLI 框架 | click | click（未換 Typer） |
| 模組結構 | `main.py` + `storage.py` + `formatting.py` + `constants.py` | 同樣四模組；主程式仍薄、新邏輯在 storage／formatting |
| 資料欄位 | id, name, body, tags, created_at | 同左 + `version`（新增） |
| 指令數 | 7（version/add/list/get/export/delete/diff） | 9（+ rename, update） |
| 程式碼規模 | ~350 行（非空非註解） | ~442 行（+26%） |
| 測試 | 14 tests（SDD §6 #1-#12 + full sequence） | 37 tests（上述 + search/rename/versioning/diff headers） |
| 外部依賴 | click, pytest | 同左（未新增） |

### 模組職責對照

| 模組 | v1 職責 | v2 新增職責 |
|------|---------|-------------|
| `main.py` | CLI 路由（7 指令） | + `rename`、`update` 指令；`list` 加 `--search` 參數 |
| `storage.py` | Storage ABC + JSONStorage (CRUD) | + `rename()`、`update()`；`list_entries()` 加 `search`；`_normalize_version`、`_entry_matches_search` |
| `formatting.py` | 輸出格式 + 驗證 | + `get`/`list` 含 `version`；`format_diff_fromfile_tofile` 支援 `entry1`/`entry2` 帶版本標籤 |
| `constants.py` | VERSION, BODY_PREVIEW_LEN, ENCODING + 其他 | 精簡至 VERSION="2.0", BODY_PREVIEW_LEN, ENCODING |

### 未實作之預留

SQLite／`migrate.py` 未加入——PRD 未要求換後端，舊資料以讀取時 normalize 即可。v1 的 Storage ABC、`get_storage()` 與 `set_storage_override()` 已為未來換後端做好準備。

**前瞻（Web）**：若日後加網頁或 REST API，業務層應與 CLI 一樣只呼叫 `Storage`／`get_storage()`，不直接讀寫資料檔；HTTP 層只做路由與序列化。

---

## §6 環境需求與執行方式

**Python**：建議 **3.10+**（與 CI 一致）。依賴見各版 `requirements.txt`（click >= 8.0、pytest >= 7.0）。v1 刻意僅用 click，減少堆疊深度與依賴數；若 v2 需要彩色輸出或進度條，再評估 rich 的引入成本。

**GitHub Actions**：`.github/workflows/classroom.yml` 會檢查 `v1/`、`v2/` 必要檔與 `README.md` 存在，並執行 `python v1/main.py --help` 與 `python v2/main.py --help`。

**路徑策略**：CLI 與 storage 依 `__file__` 與 `PROMPTCTL_DATA_PATH` 環境變數解析資料路徑，不依賴 process cwd，故在任意目錄執行 `python main.py` 都會讀寫同一資料檔。

### v1.0

```bash
cd v1/ && pip install -r requirements.txt
python main.py --help
python main.py add --name "my-prompt" --body "You are a helpful assistant."
python main.py list
# 測試
bash tests/run_tests.sh   # 或自 repo root: pytest v1/tests/test_sdd_compliance.py -v
```

### v2.0

本 PRD 未要求換後端，舊 JSON 無 `version` 於讀取時 normalize，**無需遷移腳本**。

```bash
cd v2/ && pip install -r requirements.txt
python main.py --help
python main.py list --help    # 含 --search 說明
# 測試（自 repo root）
pytest v2/tests/ -v           # 37 tests：向下相容 + 需求一至四
```

**v2 功能速查**（契約摘要；細節以 `v2/sdd_v2.md` §2 為準）

| 能力 | 指令／選項 |
|------|------------|
| 關鍵字搜尋（name 或 body 子字串，不分大小寫；與 `--tag` 併用為 AND） | `list --search "關鍵字"` |
| 只改名、保留 id／created_at／body／tags／version | `rename --id N --name "新名稱"` |
| 改 body、`version` 每次 +1 | `update --id N --body "..."` 或 `--file PATH` |
| 兩筆 body 差異；標頭顯示 `id` 與 `(v版號)` | `diff --id1 A --id2 B` |

**測試可重現性**：`v1/cross_version_isolation.py` 由兩側 `tests/conftest.py` 匯入，在收集測試時切換 `sys.path` 並清掉對方版本之同名模組（`formatting`、`storage` 等），避免同進程混跑 `v1/tests` 與 `v2/tests` 時 import 錯版。

---

## §7 已知限制與未來改進方向

### v1.0 已知限制

- **儲存**：單機 JSON，無並發鎖（無 file lock），多 process 同時 add 可能競態。Trade-off：v1 選 JSON 換取零 schema、可讀可 diff、手動檢視友善；代價為無交易與並發保證。
- **diff**：僅 body 文字比對（`difflib.unified_diff`），無語意或結構化比較。語意比較留後續版本擴充，避免 v1 範圍膨脹。
- **list 輸出**：body 僅預覽前 80 字元（`constants.BODY_PREVIEW_LEN`）；`--format json` 可輸出完整 JSON 供腳本使用。
- **add --file**：僅支援 utf-8 編碼；檔案不存在或無法讀取時 exit 2。

### v2.0 已知限制

- **儲存**：仍為單機 JSON，無並發鎖（與 v1 相同）；大量資料時 `list --search` 為記憶體內線性篩選，效能非本作主軸。
- **update**：不保留舊 body 快照；僅能 diff 兩筆不同 id 的當前內容，無法回溯同一 id 的歷史版本。
- **list --search**：不分大小寫、純子字串比對；非 regex、非全文索引。

### 若有 v3.0 的設計方向

- **同步副作用鈎子**：v1 已預留 `main.AFTER_ADD_HOOKS`（add 成功後依序呼叫、傳入 entry）；若為同步場景（寫 log、同步 POST）可僅 append 鈎子即可。
- **非同步／不阻塞**（Webhook 非阻塞、重試佇列）需改鈎子介面或引入佇列／worker，屬架構變更。
- **可插拔 diff 引擎**（side-by-side、JSON Patch 取代 unified diff）：v1 **未**預留，目前 diff 綁定 `difflib.unified_diff`；v3 需抽出 `DiffEngine`／Strategy Pattern，非僅擴充 Storage。這是 v1 的已知設計限制——刻意接受，因 v1 規模下抽象 diff 引擎收益極低。
- **SQLite 後端**：儲存路徑已可經 `PROMPTCTL_DATA_PATH` 覆寫；後端可經 `set_storage_override()` 或 `get_storage(backend=..., path=...)` 注入。遷移方案：`migrate.py` 一鍵將 `prompts.json` 匯入 SQLite。
- **進階方向**：遠端同步、多端點、權限與審計、或與 LangSmith/W&B 等雲端日誌的整合介面，仍以「不破壞既有 CLI 契約」為前提擴充。
