# HW2 — SDD 規格驅動開發：Prompt 版本控管 CLI (promptctl)

## 繳交目錄結構（對應課程要求）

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

開發用 **`.github/workflows/`**（Classroom CI）不在上表，與繳交規格並存。課程文件可放本機 `docs/`（本 repo **已** `.gitignore` `docs/`，避免與繳交樹混淆）。

## 專案簡介

**promptctl** 為輕量 CLI，用於儲存、查詢與比對 Prompt 版本，對應 AI 落地時「哪個 prompt 產生哪個結果」的追蹤與 A/B 測試需求。相較代辦／記帳類題目，本題對應評分要的「真實 AI 落地痛點」，避免被歸為 CRUD 玩具。repo 同時包含 **v1.0**（凍結）與 **v2.0**（依 `v2/requirements_v2.md` 擴充）。

- **v1.0**：version / add / list / get / export / delete / diff；JSON 儲存，Storage 抽象預留替換。add 支援 `--body` 或 `--file`；list 支援 `--limit`、`--reverse`、`--format text|json`；get 支援 `--body-only`；export 可將單筆 body 匯出至檔案或 stdout。
- **程式碼規模**：作業要求約 200–500 行以 **`main.py` + `storage.py` + `formatting.py` + `constants.py` 合計**計入（薄 main、模組化）；v1 聲明見 `v1/sdd_v1.md` §1，v2 見 `v2/sdd_v2.md`。
- **v2.0**：在**不變更** v1 已定義之既有指令參數與行為的前提下，新增 **`list --search`**、**`rename`**、**`update`**、資料欄位 **`version`**，並讓 **`diff`** 之 unified diff 標頭帶 **id／version**（`id=N (vK)`）。**完整契約以 `v2/sdd_v2.md` 為準**。

**從 v1.0 到 v2.0 的演化摘要**：v1 以 Storage 抽象、全 option CLI、tags 與 normalize 預留為前提；v2 在 **`v2/`** 擴充 `Storage`（`list_entries` 之 `search`、`rename`、`update`）、延伸 `formatting`（`get`／`list`／JSON 含 `version`、`format_diff_fromfile_tofile` 帶版本標籤），**未**換 SQLite、**未**新增 `migrate.py`（舊 JSON 無 `version` 於讀取時補齊為 1）。演化為「擴充模組與契約」而非重寫 v1。

---

## 應用情境（為何有意義）

- **研究員／工程師**：實驗前 `add` 當次使用的 prompt（長內容可用 `add --file prompt.txt` 從檔案匯入），實驗後用 `diff --id1 X --id2 Y` 比對不同版本，可重現「哪個 prompt 產生哪個結果」。
- **A/B 測試**：同一任務多版 prompt 各 add 一筆、打 tag，用 `list --tag` 篩選後以 `diff` 比較 body 差異，決定上線版本。
- **回滾**：保留歷史版本於同一儲存，需要時 `get --id N` 取回舊版內容，無需另建版本庫。

與 LangSmith／W&B 等雲端方案的取捨：本工具離線、無帳號、可自架，適合內網或規格驅動教學。**工程 trade-off**：離線優先＝捨棄雲端協作、集中式日誌與團隊權限模型，換取無帳號、無外網依賴、可內網部署與規格／資料完全自控；維運上少了託管服務，多了本機檔案與備份責任。

---

## v1.0 設計決策（Design Decisions）

以下說明為 v2.0 **預留**所做的預判與取捨，以及「選 A 不選 B」的具體理由。

### 1. 題目選擇：Prompt 版本控管，而非代辦／記帳

- **選擇**：做「Prompt 版本控管」CLI，而非常見的待辦、記帳、字卡。
- **理由**：評分明確扣分「CRUD 玩具（代辦、記帳本）」；加分項為「解決真實世界高階軟體工程或 AI 落地實務痛點（如 Prompt 版本控管）」。Prompt 版本控管對應真實痛點：實驗可重現、A/B 比較、回滾。
- **若不這樣做**：做代辦／記帳本容易被歸類為玩具題，創新與意義性分數直接受損。

### 2. CLI 介面：零位置參數，全部用 option

- **選擇**：所有指令參數皆為 `--name`、`--body`、`--file`、`--id`、`--id1`/`--id2` 等 option，**不使用** `click.argument()` 或位置參數。
- **理由**：評分扣分地雷為「CLI 使用位置參數，未考慮未來子指令擴充衝突」。例如若 `use [DATE]` 用位置參數，日後要加 `use show`、`use reset` 時，`show` 會被當成 DATE 解析而報錯，勢必 breaking change。
- **若不這樣做**：v2.0 一旦要為某指令加子指令，就必須改介面、改規格、破壞向下相容。

### 3. 儲存層：Storage 抽象 + get_storage() + JSON 實作

- **選擇**：`storage.py` 內定義 `Storage` ABC（add, list_entries, get_by_id, delete）與 `get_storage()`；main 僅經介面存取 prompt 資料，**不直接讀寫 `prompts.json`**。`add --file`／`export -o` 另讀寫使用者指定路徑，屬 CLI 邊界。v1 實作為 `JSONStorage`。
- **理由**：v2 換 SQLite 時僅需讓 `get_storage()` 回傳 `SQLiteStorage()`（或依設定/環境變數選擇），main 與 CLI 契約不變，符合 Open-Closed，擴充點單一明確。
- **若不這樣做**：若 main 直接依賴模組頂層的 add/list_entries，換後端需改 storage 模組內賦值，擴充路徑較不直觀。

### 4. 測試案例：行為特徵，不寫死絕對字串

- **選擇**：§6 通過條件寫成「exit 0 且 stdout 含關鍵字（如 Added、名稱）」「exit 1 且 stderr 含 ID not found」，而非「stdout 完全等於某一句」。
- **理由**：評分扣分為「預期輸出寫死絕對字串，缺乏容錯與彈性」；加分為「測試案例用行為特徵定義（含關鍵字 + 退出碼）」。
- **若不這樣做**：實作微調用字或格式（例如多一個空格、多一行）就會讓測試脆裂，可重現性差，也容易被判為測試設計不良。

### 5. 技術選型：click、JSON、單檔 main

| 選型 | 選擇 | 理由與 Trade-off |
|------|------|------------------|
| CLI 框架 | click | **click vs argparse vs Typer**：argparse 零額外依賴、子指令需手動註冊與 exit code 處理，規格對照成本高；Typer 基於 click、型別提示驅動，但多一層抽象、除錯時堆疊較深。取 click 的折衷：子指令與 option 對應 SDD 表格清楚、錯誤訊息可控制、依賴單一（click 僅一包），可維護性與規格對照成本平衡。 |
| v1 儲存 | JSON | 可讀、可 diff、無 schema migration；配合 Storage 抽象，v2 再換 SQLite。若 v1 就上 SQLite，複雜度與依賴都增加，且不利手動檢視。 |
| 指令組織 | main 單檔 | v1 規模 200–500 行，單檔易與 sdd_v1.md 一次對照，方便助教／Agent 閱讀；v2 指令變多再拆模組不遲，且拆分不影響 Storage 介面。 |

### 6. 錯誤處理：退出碼 1 / 2 分明

- **選擇**：id 不存在 → exit 1、stderr `Error: ID not found`；必填缺失 → exit 2（Click 預設 usage）。
- **理由**：自動化／CI 可依退出碼區分錯誤類型；v2 擴充時不破壞既有錯誤契約，向下相容測試可依 exit code 斷言。

### 7. 資料模型：tags 預留、無多餘 metadata

- **選擇**：PromptEntry 含 id, name, body, tags, created_at；v1 不暴露 metadata 欄位。
- **理由**：tags 供 list 篩選，且為 v2 標籤／分類擴充預留；欄位精簡可減少 v1 複雜度。若 v2 要加欄位，可在儲存層讀取時 normalize 補齊，保舊資料相容。

### 8. diff 輸出：unified diff 格式

- **選擇**：兩筆 body 差異以 `difflib.unified_diff` 輸出，與 git diff 一致。
- **理由**：可被既有工具鏈（patch、審查流程）理解；評分要求「可執行規格」，unified diff 有明確語意。若 v2 要做語意或結構化比較，可另加子指令或 option，不破壞現有 diff 契約。

### 9. tags 為 list、可多個 --tag

- **選擇**：每筆 entry 的 tags 為字串陣列；add 時可多次 `--tag`，list 時 `--tag` 可多次、篩選含任一指定 tag 的項目。
- **理由**：一筆 prompt 可屬多類（如 prod + v2），v2 多維篩選時不需改資料模型；與常見「多標籤」設計一致。

---

## v1 → v2 擴充路徑一覽（前瞻性）

| v2 需求類型 | v1 預留方式 | v2 實際改動（本 repo） |
|-------------|-------------|------------------------|
| 替換儲存（JSON → SQLite） | Storage ABC + `get_storage()` | **未**換後端；仍為 `JSONStorage`，降低作業範圍與驗收複雜度。 |
| 新增指令／選項 | 全 option、無位置參數 | 新增子指令 `rename`、`update`；`list` 新增 `--search`；既有子指令參數名稱不變。 |
| 新增欄位 `version` | list of dict + 讀取 normalize | `_normalize_version`：`version` 預設 1；`add` 寫入 1；`update` 遞增；舊檔無欄位不需手動遷移。 |

v1 設計已預見上述方向；v2 以**擴充 `Storage` 與 `formatting`** 完成 PRD，**無需**改動 v1 已定義之 CLI 契約（僅新增 optional／新指令）。

---

## v2.0 實作說明（對應 `v2/requirements_v2.md` 與 `v2/sdd_v2.md`）

- **閱讀 PRD**：先逐條對 `v2/requirements_v2.md` 的驗收標準，再將可執行行為寫入 `v2/sdd_v2.md`（CLI／資料模型／錯誤／測試），最後才實作 `v2/main.py` 與 `storage`／`formatting`。
- **模糊處**（例如 `update` 是否保留歷史 body）：依 PRD「刻意保留的模糊性」在 SDD 自圓其說並實作。

### 需求如何映射到 SDD／程式

| PRD 需求 | SDD／實作落點 |
|----------|----------------|
| **需求一** `list --search` | `v2/sdd_v2.md` §2 `list`；`Storage.list_entries(..., search=...)`；`storage._entry_matches_search` |
| **需求二** `rename` | §2 `rename`；`Storage.rename`；`validate_name` 與 `get`／`delete` 錯誤一致 |
| **需求三** `update`／`version` | §2 `update`、§3 `version`；`Storage.update`；`get`／`list`／JSON 顯示 `version` |
| **需求四** `diff` 標頭 | §2 `diff`；`formatting.format_diff_fromfile_tofile(id1, id2, entry1, entry2)`；`diff` 仍僅 `--id1`／`--id2` |

### 非顯而易見的實作選擇（Trade-off）

- **`list --search` 大小寫**：採**不分大小寫**之子字串比對（關鍵字與 name／body 皆轉小寫）。理由：符合「grep 直覺」、減少使用者輸入負擔；若要做全文索引或大小寫敏感搜尋，可另加旗標，但 PRD 只要求文件載明策略——**本 README**、`v2/sdd_v2.md`、**`python v2/main.py list --help`** 均已說明。
- **`update` 不保留舊 body 快照**：單一 `body` 欄位就地覆寫；歷史僅以 **`version` 整數**表「改過幾次」。理由：資料結構簡單、與現有 `diff`（兩筆**不同 id** 之當前 body）一致；若需同一 id 多版本內容，需另開欄位或指令（見 `v2/sdd_v2.md` 取捨段）。
- **`diff` 標頭**：標籤在 **`formatting`** 產生，避免 `Storage` 承擔展示；entry 若缺 `version` 鍵或無法轉 int，標籤退回僅 **`id=N`**，不拋錯（PRD 要求 graceful）。

### 向下相容（實務）

- **`v1/` 未修改**；驗證以 `v2/tests/test_sdd_compliance.py` 跑 `v2/main.py`，對應 `v1/sdd_v1.md` §6 #1–#12 行為特徵。
- v2 在 `get`／`list` 增加 **`version`** 相關輸出屬**附加資訊**；§6 通過條件仍以關鍵字／exit code 為主，不因多一行而失效。

---

## 向下相容性實作細節

- **不修改 v1.0 介面**：v2 的 add/list/get/export/delete/diff 之**既有**參數名稱、行為、退出碼（id 不存在→1、必填缺失→2）與 v1 一致；新功能以**新子指令**（`rename`、`update`）或 **list 之新 option**（`--search`）加入，不覆寫既有語意。
- **儲存層替換**：透過 `get_storage()` 回傳新實作（如 `SQLiteStorage`），main 或 v2 的 CLI 仍只依賴 `Storage` ABC，無需改呼叫端。
- **Workaround / Adapter**：若 v2 需同時支援「讀取舊版 JSON」與「寫入新後端」，將在儲存層實作 **Adapter 或遷移腳本**（如 `migrate.py` 一鍵將 `prompts.json` 匯入 SQLite），避免在指令層出現分支邏輯；若無雙寫需求，則僅新後端實作，無需 Adapter。

---

## 架構演化比較

| 面向 | v1.0 | v2.0（本 repo 實作） |
|------|------|------------------------|
| 儲存層 | JSON（`JSONStorage`） | 同左；擴充 `list_entries`／`rename`／`update` 與 `_normalize_version` |
| CLI 框架 | click | click（未換 Typer） |
| 模組 | `v1/main.py` + storage + formatting + constants | `v2/` 同樣四模組；主程式仍薄、邏輯在 storage／formatting |
| 測試 | `v1/tests/test_sdd_compliance.py` | 上述 + `v2/tests/test_req01_search.py` … `test_req04_diff_headers.py` |

**未實作之預留**：SQLite／`migrate.py` 未加入——PRD 未要求換後端，舊資料以讀取時 normalize 即可。

---

## 架構與模組（對應 sdd_v1.md §4）

**設計取捨先行**：模組邊界以「單一職責 + 擴充時不改既有介面」為準；以下列點為職責與「若不這樣做的代價」。

- **main.py**：CLI 路由與委派；**不直接讀寫 prompt 資料檔**（僅經 `Storage`）；`--file`／export 之使用者檔案 I/O 除外。不包含儲存建構邏輯。若把 get_storage 或 path 解析放在 main，v2 換後端時就要改 main，違反 Open-Closed。
- **storage.py**：僅負責 CRUD 與後端建構（Storage ABC、get_storage、set_storage_override）；diff 不放這裡，否則 v2 換後端會讓 diff 介面膨脹，且「比對」屬展示層。
- **formatting.py**：list/get/export/diff 的輸出與 name/body/limit 驗證；集中在此可讓 main 保持薄層，輸出格式變更時只動一處。
- **constants.py**：VERSION、BODY_PREVIEW_LEN、ENCODING 集中；利於測試覆寫與調整，避免魔術數字散落。
- **v1/tests/**：對應 §6 行為特徵；conftest 在 cwd 非 repo root 時僅警告；run_tests.sh 一鍵執行。若測試綁死單一 prompts.json 路徑，v2 多租戶時需改 fixture 與路徑策略。

**細節對照**：**diff 放在 main 而非 Storage**，因為 diff 屬於「展示／輸出」邏輯，不是儲存契約的一環；Storage 只負責 CRUD，保持單一職責。若 diff 放進 Storage，未來要支援「僅比對、不取回完整 body」或「伺服端 diff」時會讓介面膨脹。**展示與儲存分離**可讓 v2 換後端時不必改 diff 行為，僅 main 的輸出格式可依需求調整。**為何不拆 router + use-case**：v1 規模小，每指令僅數行、直接呼叫 storage + 輸出；拆成 router 與 use-case 多一層 indirection 與檔案，收益低；v2 若指令變多或需共用複雜邏輯再抽 use-case 不遲。**為何 get_storage 在 storage 不在 main**：後端實作與建構（路徑、backend、override）屬儲存關注點；main 只依賴「取得一個 Storage 實例」的介面，不應知道 JSON vs SQLite 或環境變數如何解讀，放在 storage 符合「誰負責誰建構」、main 保持薄層。

Mermaid 架構圖見 `v1/sdd_v1.md` §4；v2 完整圖與向下相容章節見 **`v2/sdd_v2.md`**。v2 額外指令／選項：list（`--search`）、`rename`、`update`；`get`／`list` 顯示 `version`；`diff` 標頭經 `format_diff_fromfile_tofile`。

**前瞻（Web）**：若日後加網頁或 REST API，業務應與 CLI 一樣**只呼叫 `Storage`／`get_storage()`**，不直接讀寫資料檔；HTTP 層只做路由與序列化。**測試可重現**：**`v1/cross_version_isolation.py`** 提供 `pytest_collect_file`，由 **`v1/tests/conftest.py`** 與 **`v2/tests/conftest.py`** 匯入；收集測試時切換 `sys.path` 並清掉對方版本的同名模組（`formatting`、`storage` 等），避免同進程混跑時 import 錯版。

---

## 環境需求與執行方式

（以下章節對應課程 README 要求：**1 專案簡介**、**2 v1 設計決策**、**3 v2 實作**、**4 向下相容**、**5 架構演化**、**6 環境與執行**、**7 限制與 v3**；另含「繳交目錄」「應用情境」「架構與模組」等補充。）

以下為**驗證與複製用**最小步驟；架構取捨與 trade-off 見「v1.0 設計決策」等上文章節。

**Python**：課程建議 **3.10+**（與 CI 容器一致）。依賴見各版 `requirements.txt`（click、pytest）。**為何 v1 不引 Typer／rich**：v1 刻意僅用 click，減少堆疊深度與依賴數，方便助教／Agent 一鍵 `pip install` 與對照 SDD；若 v2 需要彩色輸出、進度條或更複雜的型別驅動註冊，再評估 Typer 或 rich 的引入成本。

**GitHub Actions**：`.github/workflows/classroom.yml` 會檢查 `v1/`、`v2/` 必要檔、`README.md` 存在，並執行 `python v1/main.py --help` 與 `python v2/main.py --help`（與 `docs/HW2.md` §CI 對齊；通過不代表功能分全拿）。

**執行環境的取捨**：CLI 與 storage 依 `__file__` 與 `PROMPTCTL_DATA_PATH` 解析資料路徑，**不依賴 process cwd**，故在任意目錄執行 `python main.py` 都會讀寫同一資料檔；測試亦以絕對路徑為準，cwd 不影響結果。建議自 repo root 執行 `run_tests.sh` 是為了與文件、腳本路徑一致，避免誤用相對路徑；若 v2 支援多後端／多租戶，將改為依環境變數或 `--tenant` 選資料源，屆時測試需顯式設定 `PROMPTCTL_DATA_PATH` 以隔離案例。**Trade-off**：v1 不支援並發寫入同一 JSON（無 file lock），多 process 同時 add 可能競態；v2 換 SQLite 可解決。

### v1.0（精簡步驟）

```bash
cd v1/ && pip install -r requirements.txt
python main.py --help
python main.py add --name "my-prompt" --body "You are a helpful assistant."
python main.py list
bash tests/run_tests.sh   # 或自 repo root: pytest v1/tests/test_sdd_compliance.py -v
```

手動覆蓋所有子指令（`add --file`、`list --tag`／`--format json`、`diff`、`export`、`PROMPTCTL_DATA_PATH` 等）時，依 `v1/sdd_v1.md` §2 表格組合即可；**驗收以 `tests/run_tests.sh`／pytest 為準**。

### v2.0（精簡步驟）

課程範例有 `python migrate.py`（若需遷移）；**本 PRD 未要求換後端**，舊 JSON 無 `version` 於讀取時 normalize，**無 `v2/migrate.py`，請略過遷移步驟**。

```bash
cd v2/ && pip install -r requirements.txt
# python migrate.py   # 本專案不需要，略過
python main.py --help
python main.py list --help    # 含 --search：關鍵字搜尋 name／body（不分大小寫）
# 自 repo root 跑 v2 全測試（含 §6 向下相容 + 需求一至四）
pytest v2/tests/ -v
```

**v2 功能速查（契約摘要；細節以 `v2/sdd_v2.md` §2 為準，非操作教學）**

| 能力 | 指令／選項 |
|------|------------|
| 關鍵字搜尋（name 或 body 子字串，**不分大小寫**；與 `--tag` 併用為 AND） | `list --search "關鍵字"` |
| 只改名、保留 id／created_at／body／tags／version | `rename --id N --name "新名稱"` |
| 改 body、`version` 每次 +1 | `update --id N --body "..."` 或 `--file PATH` |
| 兩筆 body 差異；標頭顯示 `id` 與 `(v版號)` | `diff --id1 A --id2 B` |

---

## 已知限制與未來改進

### 目前版本限制（v1）

- **儲存**：單機 JSON，無並發鎖；v2 若換 SQLite 可改善。**Trade-off**：v1 選 JSON 換取零 schema、可讀可 diff、手動檢視友善；代價為無並發鎖與查詢能力，v2 換 SQLite 可換取交易與並發。
- **diff**：僅 body 文字比對，無語意或結構化比較。**Trade-off**：語意／結構化比較留 v2 擴充，避免 v1 範圍膨脹。
- **list 輸出**：body 僅預覽前 80 字元（由 constants.BODY_PREVIEW_LEN 控制）；`--format json` 可輸出完整 JSON 供腳本使用。**Trade-off**：預設 text 避免洗版，完整內容可 `get --id` 或 `list --format json`。
- **add --file**：僅支援 utf-8 編碼；檔案不存在或無法讀取時 exit 2 並輸出錯誤訊息。
- **list --limit**：須為正整數，否則 exit 2。

### 目前版本限制（v2）

- **儲存**：仍為單機 JSON，無並發鎖（與 v1 相同）；大量資料時 `list --search` 為記憶體內篩選，效能非本作主軸。
- **update**：不保留舊 body；僅能 diff **兩筆不同 id** 的當前內容。
- **list --search**：不分大小寫、子字串；非 regex、非全文索引。

### 若有 v3.0 的設計方向

- v1 已預留 `main.AFTER_ADD_HOOKS`（**同步**）：add 成功後依序呼叫、傳入 entry；若為同步副作用（如寫 log、同步 POST）可僅 append 鈎子。
- **非同步／不阻塞**（Webhook 非阻塞、重試佇列）需改鈎子介面或引入佇列／worker，屬架構變更。
- **可插拔 diff 引擎**（例如 side-by-side、JSON Patch 取代 unified diff）v1 **未**預留：目前 diff 邏輯在 `main.py` 綁定 `difflib.unified_diff`；若 v3 要抽換，需抽出 `DiffEngine`／Strategy 並改 `main`（與可能之 `formatting`），非僅擴充 Storage。
- 儲存路徑可經 `PROMPTCTL_DATA_PATH` 覆寫；後端可經 `set_storage_override()` 或 `get_storage(backend=..., path=...)` 注入。
- v3 可考慮：遠端同步、多端點、權限與審計、或與 LangSmith/W&B 等雲端日誌的整合介面，仍以「不破壞既有 CLI 契約」為前提擴充。
