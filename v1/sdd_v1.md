# Prompt 版本控管 CLI — SDD v1.0

## 1. 專案概覽（Project Overview）

- **程式名稱**：promptctl
- **版本**：v1.0
- **一句話描述（Elevator Pitch）**：輕量 CLI 工具，用於儲存、查詢與比對 Prompt 版本，便於 AI 落地時追蹤「哪個 prompt 產生哪個結果」、A/B 測試與回滾。
- **目標使用者**：需管理多版 Prompt 的工程師、研究員與產品團隊。
- **核心價值**：以最少操作完成 prompt 版本紀錄與檢索，對應「實驗可重現、A/B 比較、回滾」等 AI 落地痛點；為後續 v2.0（匯出、標籤篩選、與實驗紀錄綁定）預留介面與資料結構。與業界方案（如 LangSmith、W&B prompt 管理）的差異：本工具為輕量、離線、規格驅動、易擴充，適合教學與二次開發。

---

## 2. CLI 介面規格（Interface Specification）

### `python main.py <command> [options]`

**契約說明**：所有參數均以 **option** 傳入，不使用位置參數（positional arguments），以利 v2.0 擴充子指令時不產生解析衝突。

| 指令 | 參數 | 說明 | 範例 |
|------|------|------|------|
| `add` | `--name TEXT` `--body TEXT` `[--tag TEXT]` | 新增一筆 prompt，name 為唯一識別用名稱，body 為內容；可選多個 `--tag` | `python main.py add --name "v1-sentiment" --body "你是一個..." --tag prod` |
| `list` | `[--tag TEXT]` `[--all]` | 列出 prompt。未給 `--tag` 時列出全部；`--tag` 可多次指定，篩選含任一 tag 的項目；`--all` 與未指定時行為同「列出全部」 | `python main.py list`、`python main.py list --tag prod` |
| `get` | `--id INT` | 依 id 輸出單筆 prompt 的 name、body、tags、created_at | `python main.py get --id 1` |
| `delete` | `--id INT` | 依 id 刪除一筆，輸出 `Deleted: [id] {name}` | `python main.py delete --id 1` |
| `diff` | `--id1 INT` `--id2 INT` | 輸出兩筆 prompt body 的差異（以逐行比對或統一 diff 格式）；若相同則輸出 `No differences.` | `python main.py diff --id1 1 --id2 2` |

### 參數說明

| 參數 | 型別 | 必填 | 說明 |
|------|------|------|------|
| `--name` | str | add 必填 | Prompt 顯示名稱，不強制唯一但建議唯一以便辨識 |
| `--body` | str | add 必填 | Prompt 本文 |
| `--tag` | str | 選填 | 標籤，可多次使用；list 時篩選含任一指定 tag 的項目 |
| `--all` | flag | 選填 | list 時列出全部（預設即全部，保留供 v2 語意擴充） |
| `--id` | int | get/delete 必填 | 紀錄 id（自動遞增） |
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
    A[main.py CLI 入口與輸出] --> C[storage 模組]
    C --> D[Storage ABC]
    D --> E[JSONStorage 實作]
    E --> F[prompts.json]
```
（main 透過 `get_storage()` 取得 Storage 實例，圖中未另繪「驗證與輸出」為獨立模組，因其邏輯內含於 main。）

- **main.py**：Click 群組註冊 add / list / get / delete / diff；每指令內呼叫 `get_storage()` 取得 Storage 實例（不在 import 時固定），不直接碰檔案。add 成功後會依序呼叫 `AFTER_ADD_HOOKS` 內之鈎子（v1 為空；v3 Webhook 等可註冊而不改既有程式碼）。驗證與輸出格式皆在 main 內。
- **storage.py**：定義 `Storage` ABC 與 `get_storage(backend=..., path=...)`；支援 `set_storage_override(storage)` 供測試／v2 注入。儲存路徑可由環境變數 `PROMPTCTL_DATA_PATH` 覆寫；v1 預設為 `prompts.json`（與 main 同目錄）。v2 替換後端時改 `get_storage()` 邏輯或注入即可，main 不需改動。
- **prompts.json**：預設儲存檔，陣列 of PromptEntry；路徑可經環境變數變更。

---

## 5. 錯誤處理規格（Error Handling）

| 情境 | 預期行為 | 退出碼 |
|------|----------|--------|
| get/delete/diff 指定之 id 不存在 | stderr 輸出 `Error: ID not found` | 1 |
| add 缺少 --name 或 --body；get 缺 --id；delete 缺 --id；diff 缺 --id1 或 --id2 | 輸出 usage hint（Click 預設） | 2 |
| 正常執行 | 無錯誤輸出至 stderr | 0 |

---

## 6. 測試案例（Test Cases）

**執行環境**：建議自 repo root 執行（`cd <repo_root>` 後再跑 pytest 或 run_tests.sh）。CLI/storage 使用絕對路徑，故 cwd 非 repo root 時測試仍可通過；conftest 僅會警告。案例 #11 驗證 process cwd 非 repo root 時 `list` 行為不變。

執行方式：自 repo root 執行 `python v1/main.py ...` 或先 `cd v1` 再 `python main.py ...`。測試：`bash v1/tests/run_tests.sh` 或 `pytest v1/tests/test_sdd_compliance.py -v`。

**通過條件**均以「退出碼 + 輸出是否含關鍵字／結構特徵」等行為描述，避免寫死絕對字串。**list 最低契約**：輸出每筆至少包含 `[id]` 與該筆的 name（例如 `[1] p1`）。

| # | 輸入指令 | 預期輸出 | 通過條件 |
|---|----------|----------|----------|
| 1 | `python main.py add --name "p1" --body "Hello"` | stdout 含 `Added:`、id 與名稱 | exit 0，stdout 含 "Added" 且含 "p1" |
| 2 | `python main.py list` | 列出至少一筆，含 [id] 與 name | exit 0，stdout 含 "[1]" 且含 "p1"（結構化特徵） |
| 3 | `python main.py get --id 1` | 輸出該筆 name、body、created_at | exit 0，stdout 含 "p1" 且含 "Hello" |
| 4 | `python main.py delete --id 1` | stdout 含 `Deleted:`、id 與名稱 | exit 0，stdout 含 "Deleted" 且含 "p1" |
| 5 | `python main.py get --id 999` | stderr 含 `Error: ID not found` | exit 1，stderr 含 "ID not found" |
| 6 | 先 add 一筆 --tag t1、再 add 一筆無 tag；`list --tag t1` | 僅列出含 tag t1 的項目 | exit 0，list 輸出筆數=1，且含該筆 name，且不含無 tag 那筆的名稱（不綁 body，利於 v2 list 格式變更） |
| 7 | 新增兩筆後 `python main.py diff --id1 1 --id2 2` | 輸出兩筆 body 差異或 `No differences.` | exit 0，stdout 含 "No differences" 或（含 `---`/`+++` 或 `id=1`/`id=2` 之 unified diff） |
| 8 | `python main.py add`（未給 --name/--body） | usage hint（stdout 或 stderr 其一出現即可） | exit 2，stdout+stderr 合併輸出含選項說明或錯誤提示（依實作框架可能為 "Usage"／"Options"／"usage" 等） |
| 9 | `python main.py list` 且尚無任何資料 | 空 list（無 `[id]` 條目行）或明確空狀態訊息 | exit 0，且 list 輸出筆數=0 或含空狀態關鍵字（如 no/prompt、無資料） |
| 10 | `python main.py delete --id 999` | stderr 含 `Error: ID not found` | exit 1 |
| 11 | 以 **process cwd = 非 repo root**（如暫存目錄）執行 `python main.py list`（無資料）；或先 add 一筆再於非 repo root cwd 下 list | 與 repo root 時一致：exit 0，空 list 或含剛 add 之筆 | exit 0，且（list 輸出筆數=0 或含空狀態關鍵字）；或先 add 一筆、再以 process cwd= 非 repo root 執行 list，輸出含該筆 name（驗證讀寫路徑皆為絕對、不依賴 cwd） |

**測試案例與程式對應**：表 #1–#10 ↔ test_01–test_10（§6.1–§6.10）；表 #10（delete 不存在）↔ test_11；表 #11（cwd 無關性）↔ test_12。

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
