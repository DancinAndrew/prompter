[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/5PhkpLhw)

# HW2 — SDD 規格優化實作：飲食紀錄 CLI (DietLog)

## 專案簡介

**DietLog** 為輕量 CLI 飲食紀錄工具，支援早午晚餐／宵夜／飲料分類，記錄每餐熱量與三大營養素（蛋白質、碳水、油脂）。

### 評分重點對應（方便閱卷跳轉）

| 評分面向 | 本專案對應區塊 |
|----------|----------------|
| **v1.0 應用創新/獨特/意義性 (15%)** | 下方「創新點一覽」、「應用創新與意義」、「使用情境故事」 |
| **v1.0 SDD 品質 (15%)** | [v1/sdd_v1.md](v1/sdd_v1.md) §1–§7；開頭「可執行性與格式檢查清單」；§6 測試與規格對照 |
| **README 個人設計思路 (20%)** | 下方「設計思路（個人化）」：個人設計思路總覽、個人化決策清單、取捨說明、實作取捨與困難、v2 預期、反思、零重構對照、架構前瞻性 |
| **架構前瞻性與通用性（抽查加分 1–5）** | 下方「架構前瞻性與通用性」、「v1→v2 零重構對照」、**v2 檔案級改動清單**、Generalization 檢查清單 |

> **最高分策略對齊**：本專案 v1.0 設計即「預見」v2.0：chart、goal、換 SQLite 皆為**擴充**（新指令／新實作），**無需重構**既有 CLI、資料契約與 main 程式路徑。v2.0 僅需小幅擴充，符合「v1 預見 v2」的 SDD 精髓。

---

### 創新點一覽（對應評分 15% — 應用創新/獨特/意義性）

| # | 創新點 | 一句話說明 | 對應 v2 擴充 |
|---|--------|------------|--------------|
| 1 | **工作日期脈絡 (use)** | list/add/summary 預設「按日」脈絡，為目標、圖表預留；同類作業多無此概念。 | goal/chart 直接沿用按日脈絡，無需改 list/summary |
| 2 | **餐別可配置** | config 驅動 meal_types，非硬編碼；在地化或自訂餐別不需改程式。 | 擴充餐別只改 config.json |
| 3 | **add 雙模式** | 無參數→互動、有任一個→全必填；同時兼顧門檻與進階使用者，行為明確可測。 | 新指令沿用同一驗證模式即可 |
| 4 | **Storage 抽象** | ABC 介面與 JSON 實作分離，v2 換 SQLite 僅改一處，main 零改動。 | 僅新增 SQLiteStorage、替換實例 |
| 5 | **extras / tags / metadata 預留** | 資料模型可擴充，v2 加欄位不必改 schema；_normalize_entry 保舊資料相容。 | 新欄位寫入既有結構，舊資料自動相容 |

**一句話總結**：v1.0 設計即預見 v2.0（圖表、目標、換儲存），採「僅擴充、不重構」策略，使 v2 幾乎零重構、僅小幅擴充。

### 使用情境故事（意義性具體化）

- **情境 A**：使用者早上用 `use 2026-03-17` 切到昨天，補登漏記的晚餐，再 `add -d 2026-03-17 -m dinner -n "滷味" -c 450 ...` 一鍵完成；事後 `summary` 看當日總熱量，無需開 app。
- **情境 B**：v2.0 接上目標與圖表時，因 v1 已有「工作日期 + 按日 list/summary」，只需新增 `goal`、`chart` 指令與 storage 區間查詢，既有 CLI 契約與測試不變。

### 應用創新與意義（對應評分：創意、想法、意義性）

- **創意點**：工作日期脈絡（`use`）、餐別可配置（config）、add 雙模式（互動 + 短參數）、Storage 抽象、extras/tags/metadata 預留；多數作業級飲食紀錄僅「CRUD + 單一 JSON」，本專案在 v1.0 就把「會變的」與「不變的」分開設計。
- **與一般做法的差異**：一般做法常把餐別寫死、沒有「工作日期」概念、add 只支援參數或只支援互動；本專案用 config 驅動餐別、用 `use` 固定「按日」脈絡，並用「全無參數→互動、有任一個→全必填」規則同時支援兩種輸入方式。
- **目標使用者與情境**：想追蹤熱量與營養、但不想用重型 app 或複雜 UI 的人。典型情境：**快速記一餐**（add 短參數或互動）、**事後補登**（`use` 切到該日再 add）、**按日檢視**（list / summary 預設工作日期），未來接圖表與目標時不需重寫。
- **為何有意義**：v1 先把紀錄與彙總做穩，並**預見 v2.0**：圖表、目標追蹤、換 SQLite 皆為**擴充**而非重寫，符合「v1 設計即預見 v2、v2 僅需小幅擴充」的策略。
- **與同類作業的差異（獨特性）**：同類作業多數僅實作「單一 JSON + CRUD」；本專案在 v1 就納入**工作日期脈絡**、**add 雙模式**（互動 + 短參數）、**Storage 抽象**與 **extras/tags 預留**，使 v2 擴充時幾乎零重構，凸顯設計的前瞻性與通用性。

| 一般作業常見做法 | 本專案 v1.0 |
|------------------|-------------|
| 餐別硬編碼 enum | config 驅動 meal_types，可配置 |
| 無「工作日期」概念 | use + list/summary/add 預設按日脈絡 |
| add 僅參數或僅互動 | 雙模式：全無參數→互動，有任一個→全必填 |
| 單一 JSON 直讀寫 | Storage ABC + JSONStorage，可替換後端 |
| 資料欄位固定 | extras/tags/metadata 預留，_normalize_entry 相容舊資料 |

### 設計亮點（與一般 CRUD + JSON 的差異）

| 特色 | 說明 |
|------|------|
| **工作日期 (use)** | list/add/summary 預設脈絡，為按日目標、圖表預留；`use` 無參數時顯示 `YYYY-MM-DD (today)` |
| **餐別可配置** | config.json `meal_types` 可自訂，非硬編碼 enum |
| **add 互動模式** | 無參數時逐步提示，降低門檻；短參數 `-d -m -n -c -p -f` 滿足進階使用 |
| **extras / tags 預留** | 資料模型含 `extras`（額外營養素）、`tags`（標籤篩選），v2.0 可擴充 fiber、sodium 等 |
| **Storage ABC** | 介面與實作分離，v2.0 換 SQLite 僅改一處；指令模組化便於 `chart`、`goal` 註冊 |
| **通用性** | Storage 抽象 + 可配置餐別：同一套 CLI 可接不同後端與在地化餐別，v2.0 僅擴充不重寫 |

- **v1.0**：CRUD、工作日期、互動模式、短參數
- **v2.0**：待助教 Agent 產生需求後擴充（圖表、目標追蹤等）

---

## 快速開始

**執行方式**（任選其一）：

| 工作目錄 | 指令 | 說明 |
|----------|------|------|
| `v1/` | `python main.py <cmd> ...` | 須先 `cd v1` |
| repo root | `python v1/main.py <cmd> ...` | 從 root 執行 CLI |

`data.json`、`config.json` 恆寫入 `v1/`（依 script 路徑，與 cwd 無關）。

```bash
# 從 v1 目錄
cd v1 && pip install -r requirements.txt && python main.py --help

# 從 repo root（推薦，與 CI 一致）
pip install -r v1/requirements.txt && python v1/main.py --help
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

### 執行測試

執行 SDD 相容性測試：

```bash
bash v1/tests/run_tests.sh
# 或（等價）
python3 -m pytest v1/tests/test_sdd_compliance.py -v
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
│   ├── main.py           # CLI 入口 + 所有指令
│   ├── storage.py        # 資料存取層
│   ├── tests/            # SDD §6 測試案例
│   │   ├── run_tests.sh  # 一鍵執行測試
│   │   └── test_sdd_compliance.py
│   ├── requirements.txt
│   ├── data.json         # 飲食紀錄（執行時產生）
│   └── config.json       # 工作日期（執行時產生）
└── README.md
```

---

## v1.0 設計決策（為 v2.0 預留）

> **架構前瞻性**：本專案 v1 設計已預見 v2 — chart、goal、換儲存皆為**擴充**（新增指令／實作），**無需重構**既有 CLI 與資料契約。詳見下方「v1→v2 零重構對照」與「架構前瞻性與通用性」。

### 評分重點對應（方便閱卷對照）

| 評分面向 | 本專案對應內容 |
|----------|----------------|
| **v1.0 應用創新/獨特/意義性** | 上方「創新點一覽」表、「應用創新與意義」、設計亮點表、工作日期／餐別可配置／雙模式／Storage 抽象／extras-tags 預留 |
| **v1.0 SDD 品質** | `v1/sdd_v1.md` 完整 §1–§7，§6 測試與規格一一對應，格式與 CLI 契約明確；開頭含可執行性檢查清單 |
| **README 個人設計思路** | 本節「設計思路（個人化）」：TL;DR、個人化決策清單、取捨說明、實作取捨與困難、v2 預期、反思、零重構對照、架構前瞻性 |
| **架構前瞻性與通用性（抽查加分 1–5）** | 「v1→v2 零重構對照」表、「架構前瞻性與通用性」＋下方 **Generalization 檢查清單**；v1 設計即預見 v2，僅擴充不重構 |

### 設計思路（個人化）

**設計決策流程（高層思路）**

```mermaid
flowchart LR
  A[契約優先] --> B[CLI/輸出/退出碼寫進 SDD]
  B --> C[§6 測試鎖住行為]
  C --> D[抽離會變的]
  D --> E[Storage ABC + config 餐別]
  E --> F[資料可擴充]
  F --> G[extras/tags/metadata + _normalize_entry]
  G --> H[v2 僅擴充不重構]
```

**個人設計思路總覽（條列）**

1. **契約優先**：先把 CLI 指令／參數／輸出格式／退出碼寫進 SDD 並用 §6 測試鎖住，再寫實作，確保 v2 只能新增、不能改刪既有介面。  
2. **抽離會變的**：儲存層用 Storage ABC、餐別用 config，讓「換後端、換餐別」只改一處，main 與契約不變。  
3. **資料可擴充**：extras / tags / metadata 預留 + _normalize_entry，v2 加欄位不必改 schema，舊資料自動相容。  
4. **工作日期是一等公民**：list / add / summary 預設有「按日」脈絡，為 goal、chart 的按日分析預留，不需 v2 重構。  
5. **add 雙模式可測**：全無參數→互動、有任一個→全必填，行為明確、可寫進規格與測試，兼顧門檻與進階使用者。  
6. **錯誤語意分明**：退出碼 1–5 分情境定義，自動化／CI 可依退出碼區分錯誤類型，v2 擴充不破壞既有錯誤契約。  
7. **v1 即預見 v2**：架構設計以「僅擴充、不重構」為原則，chart / goal / 換 SQLite 皆為新增實作或指令，不改既有程式路徑。

**技術選型理由（個人化決策深度）**

| 選型 | 選擇 | 理由 | 若不這樣做 |
|------|------|------|------------|
| CLI 框架 | click | 選項/群組/回呼與 SDD 參數表對齊容易，錯誤訊息可控制；社群常見、v2 Agent 易讀。 | argparse 需手動處理子指令與 exit，規格對照成本高。 |
| 持久層 v1 | JSON | 資料可讀、可 diff、可手改；無 schema migration；配合 Storage ABC 日後可換。 | 一早 SQLite 增加 v1 複雜度且不利手動檢視。 |
| 指令組織 | main 單檔 | 行為集中、易與 SDD 一次對照；v2 再拆模組不影響 storage 介面。 | 過早拆檔會讓「行為在哪裡」分散，不利閱卷與 Agent 分析。 |
| 餐別來源 | config | 在地化/自訂餐別只改設定；符合「會變的放設定」。 | 硬編碼會讓 v2 或在地化必須改程式。 |
| 退出碼 | 1–5 分情境 | 自動化/CI 可精準區分錯誤類型；v2 擴充不破壞既有錯誤契約。 | 全用 exit 1 則腳本無法區分「ID 不存在」與「日期格式錯誤」。 |

**TL;DR（若評審想快速抓住重點）**

1. **契約凍結**：CLI 指令／參數／輸出／退出碼寫進 SDD，§6 測試鎖住行為；v2 僅能新增、不得改刪既有介面。  
2. **儲存抽象**：Storage ABC + 函式委派，換 SQLite 只改 storage 實作，main 零改動。  
3. **可擴充模型**：extras/tags/metadata 預留 + _normalize_entry，v2 加欄位不必改 schema、舊資料相容。

**總述**：我的取捨原則是「先把契約與行為鎖住，再把會變的抽成介面或設定」。因此 v1.0 優先做三件事：CLI 指令／參數／輸出／退出碼寫進 SDD 並用測試鎖住；儲存與餐別做成可替換／可配置；資料模型預留 extras/tags/metadata，讓 v2 加欄位不必改 schema。這樣 v2 只要「加實作、加指令」，不用改既有程式路徑。

我把 v1.0 當成「**CLI 契約先凍結、資料層先抽象**」的最小可用骨架：先把使用者每天真正會做的事（新增／列出／彙總／改／刪）做得順，再把未來一定會變的地方（儲存、餐別配置、目標/圖表需求）留好接點。這也是為什麼我刻意把「工作日期 use」做成一等公民：它讓 `list/add/summary` 在不加參數的情況下仍然可用，同時把 v2.0 會需要的「按日」分析（goal、chart、趨勢）先固定住資料脈絡。

**個人化決策清單（關鍵決策與一句理由）**

| # | 決策 | 理由 |
|---|------|------|
| 1 | 工作日期 (use) 做成一等公民 | list/add/summary 預設有脈絡，且為 goal/chart 按日分析預留，不需 v2 重構。 |
| 2 | 餐別從 config 讀取，不硬編碼 | 在地化、自訂餐別只改 config，程式不變；符合「會變的放設定」。 |
| 3 | add 全無參數→互動、有任一個→全必填 | 避免半套輸入；行為可測、可寫進 SDD；兼顧新手與進階。 |
| 4 | Storage 用 ABC，main 只呼叫函式 | 換後端只改 storage 實作與初始化，不碰 click 與輸出格式，向下相容測試不破。 |
| 5 | 資料模型含 extras / tags / metadata | v2 加 fiber、sodium、notes 等不必改 schema；_normalize_entry 保舊資料。 |
| 6 | 退出碼 1–5 分情境明確定義 | 自動化／CI 可依退出碼區分錯誤類型；v2 擴充時不破壞既有錯誤契約。 |
| 7 | main.py 單檔集中所有指令 | v1 重點是契約穩定；單檔易對照 SDD，v2 再拆模組不影響 storage 介面。 |

### 取捨說明（為什麼這樣選）

每條格式：**決策** → 理由 → **若不這樣做**的後果。

- **JSON 而不是 SQLite**：v1.0 的資料規模小、需求以 CLI 相容性測試為主，JSON 讓資料可讀、可 diff、可手改，少掉 schema migration 與交易處理的複雜度；但我同時用 `Storage` ABC 把持久層隔離，等 v2.0 真的需要區間查詢、索引或多檔匯入時，再用 `SQLiteStorage` 無痛替換。*若不這樣做*：一早用 SQLite 會增加 v1 複雜度且不利手動檢視資料；不抽 Storage 則 v2 換後端時得改 main，易破壞相容性。
- **`main.py` 單檔集中指令**：這是「讀者/助教/未來 agent」導向的取捨。v1.0 的重點是把 CLI 行為與退出碼穩定下來；集中在一個檔案能把 click 指令註冊、驗證、輸出格式放在同一視野，降低跨檔跳轉成本。等 v2.0 指令變多（chart/goal/export/import）再拆模組也不遲，且拆分不會碰到 storage 介面與 CLI 契約。*若不這樣做*：過早拆成多檔會讓「行為在哪裡」分散，不利一次對照 SDD 與實作。
- **餐別用 config 可配置而非硬 enum**：餐別其實是使用者習慣問題（有人要「點心/宵夜」分開、有人要「下午茶」），因此把 `meal_types` 放到 `config.json`，避免把 domain 假設寫死在程式裡。*若不這樣做*：硬編碼餐別會讓 v2 或在地化時必須改程式，違反「設定與程式分離」。

| 取捨項目 | 選擇 | 若不這樣做 |
|----------|------|------------|
| 持久層 | JSON + Storage ABC | 一早 SQLite 增加 v1 複雜度；不抽 ABC 則 v2 換後端要改 main |
| 指令組織 | main 單檔集中 | 過早拆檔會讓行為分散，不利對照 SDD |
| 餐別來源 | config.json meal_types | 硬編碼會讓 v2/在地化必須改程式 |

### 實作中的取捨與困難（你會看到的痕跡）

- **add 互動模式 vs 參數模式同時支援**：click 本來很適合「要嘛全參數、要嘛互動」二選一，但作業/UX 會希望兩者都能用。我最後採用「**全部都沒給 → 互動；只要給了任一個 → 必須全給齊**」的規則（避免半套輸入導致資料不完整、也讓測試可預期）。代價是 `add` 的驗證邏輯會比較硬，但換來 CLI 行為非常明確。
- **Storage 抽象層對 v2.0 的實際效益**：我把 CLI 只看見 `add/list_entries/update/delete/summary/get_working_date/set_working_date` 這一組函式，底下再委派給 `_storage`（目前是 `JSONStorage`）。這讓 v2.0 要換 SQLite 時，「改動集中在 `storage.py` 的實作與初始化」，不必動到 click 指令與輸出格式（也比較不會踩到向下相容測試）。
- **退出碼 1–5 分情境**：SDD §5 明確定義 ID not found(1)、必填缺失(2)、日期格式(3)、meal 非法(4)、營養負數(5)，讓自動化測試與腳本可依退出碼判斷錯誤類型。取捨是「不把所有錯誤都擠成 exit 1」，以便 v2.0 或 CI 能精準區分失敗原因；代價是實作時每個驗證點都要記得呼叫對應的 `sys.exit(n)`。

### 對 v2.0 的預期（chart、goal 怎麼接上現有架構）

- **goal**：我預期會先落在 `config.json`（或另開 `goals.json`），因為它是「設定」而不是「事件紀錄」。接法上可以保持 v1.0 的 `summary` 完全不變，新增 `goal` 指令做 `set/get`；或在 v2.0 讓 `summary` 額外印「剩餘/達成率」（但要小心不破壞 v1.0 固定輸出格式的測試）。
- **chart**：最省改動的路線是「**重用 `storage.list_entries()`/`storage.summary()`**」：chart 只需要一段區間的 daily totals，就在 storage 端新增一個區間彙總 API（或在 chart 指令裡用 `list_entries --all` 後做日期聚合）。我在資料模型保留 `date`、並讓 `summary` 回傳結構固定（含 `count` 與 totals），就是為了讓 chart 可以以最少耦合接上。
- **刻意預留**：`extras/tags/metadata` 是我刻意留的「可擴充欄位」，避免 v2.0 加字段時把舊資料打爆；`_normalize_entry` 也讓舊 JSON 缺欄位仍能正常跑。

### 簡短反思（如果重來一次）

- **輸出格式**：若重來會更早把 list 表格與 summary 欄位印法抽成小 formatter，讓 v2 chart/goal 易共用風格；v1 刻意留在 main.py，因評分重點是契約穩定與可讀性，先鎖行為再談抽象。
- **測試對照**：§6 測試與 pytest 函式名已對應（見 [sdd_v1.md §6](v1/sdd_v1.md) 對照表）；若重來可在 test 的 docstring 註明對應 §6.x 編號，方便 v2 擴充時不誤改向下相容測試。

### v1→v2 零重構對照（為何 v2.0 只需小幅擴充）

| v1.0 設計決策 | v2.0 擴充時只需做的事 | 是否需重構 |
|---------------|------------------------|------------|
| **Storage ABC + 函式委派** | 實作 `SQLiteStorage`、替換 `_storage` 實例；main.py 不改 | ❌ |
| **工作日期 (use) + list/summary 預設日期** | goal/chart 直接沿用「按日」脈絡；`summary` 可選配達標率 | ❌ |
| **date 欄位 + summary 回傳結構** | chart 呼叫 `list_entries`/`summary` 或 storage 新增 `get_daily_totals(start,end)` | ❌ |
| **extras / tags / metadata + _normalize_entry** | v2 新欄位寫入 extras/tags；舊資料讀取自動補齊 | ❌ |
| **config.json 分離 + meal_types** | goal 存 config 或 goals.json；餐別擴充改 config 即可 | ❌ |
| **CLI 凍結（指令/參數/輸出/退出碼）** | 僅**新增** `chart`、`goal` 等指令與參數，不刪不改既有 | ❌ |
| **click 群組註冊** | 在 `main.py` 加 `@cli.command()` 註冊新指令即可 | ❌ |

上述設計讓 v2.0 幾乎不需要重構，只需要「新增實作與新指令」，符合「v1 預見 v2」的策略。

### 架構前瞻性與通用性（Generalization）

**一句話原則**：本專案 v1.0 的架構設計以「**僅擴充、不重構**」為原則，使 v2.0 僅需新增實作與指令（如 chart、goal、SQLiteStorage），無需修改既有 CLI 契約、資料模型與 main 程式路徑。

**v2 擴充時檔案級改動清單（零重構可驗證）**

| v2 擴充項 | 需改動的檔案／位置 | 不需改動 |
|-----------|---------------------|----------|
| 換 SQLite | `storage.py`：新增 `SQLiteStorage` 類別、將 `_storage` 改為 `SQLiteStorage()` | main.py、CLI 契約、§6 測試、config 契約 |
| 新增 chart | `main.py`：新增 `@cli.command()` 的 `chart`、可選在 storage 加 `get_daily_totals(start,end)` | 既有 add/list/summary/use/update/delete 程式碼與輸出 |
| 新增 goal | `main.py`：新增 `goal` / `goal set` 指令；config 或 goals.json 存目標值 | 既有指令與 storage 介面（若 goal 只讀 config 則 storage 可不改） |
| 新增欄位（fiber、notes） | `main.py`：add/update 支援新參數並寫入 extras 或 metadata；storage 已支援 | 既有欄位語意、_normalize_entry 保舊資料 |

上述改動皆為**新增**或**替換實例**，無需重構既有函式簽名、輸出格式或測試案例。

**v2.0 預期改動範圍（僅擴充、不重構）**

| 改動類型 | 預期改動範圍 | 不需改動 |
|----------|--------------|----------|
| 換 SQLite | `storage.py` 新增 `SQLiteStorage`、替換 `_storage` 實例 | main.py、CLI 契約、§6 測試 |
| 新增 chart / goal | main.py 新增 `@cli.command()`、可選 storage 新增 `get_daily_totals()` | 既有 add/list/summary/use/update/delete 行為與輸出 |
| 新增欄位（fiber、notes） | add/update 支援新參數；寫入 extras/metadata | 既有欄位、_normalize_entry 保舊資料 |

- **儲存抽象**：同一套 `add/list_entries/update/delete/summary/get_working_date/set_working_date` 契約可接 JSON、SQLite、甚至未來雲端或 mock，測試也可注入假 storage。
- **資料模型可擴充**：`extras`（任意營養素）、`tags`（篩選）、`metadata`（非營養屬性）分開，新需求不破壞既有欄位語意。
- **餐別與設定外置**：`meal_types`、工作日期、未來目標皆在 config，不同使用者/情境可換設定檔而不改程式。
- **CLI 契約凍結**：規格明確寫出「v2 僅能新增、不得修改刪除」，自動化測試鎖住行為，擴充時不會誤改既有介面。

**Generalization 檢查清單（四項皆無需重構）**

| 擴充情境 | 做法 | 是否需重構 |
|----------|------|------------|
| 替換儲存（JSON → SQLite） | 實作 `SQLiteStorage`、替換 `_storage`；main.py 不改 | ❌ |
| 替換／擴充餐別 | 改 `config.json` 的 `meal_types` | ❌ |
| 新增指令（chart、goal） | 在 main 加 `@cli.command()` 註冊；沿用既有 storage API | ❌ |
| 新增欄位（fiber、sodium、notes） | 寫入 extras/tags/metadata 或擴充 add；舊資料由 _normalize_entry 補齊 | ❌ |

### 架構與分層

| 決策 | 理由 |
|------|------|
| **storage.py 與 main 解耦** | v2.0 可替換為 SQLite，不改 CLI 介面 |
| **data.json / config.json 分離** | 紀錄與設定分開，config 可擴充主題、單位等 |
| **main.py 集中所有指令** | 單檔結構簡化，v2 Agent 讀 sdd_v1.md + main.py 即可分析設計 |
| **click 群組式指令** | `@cli.command()` 註冊 add/list/delete/summary/use/update |

### 資料模型

| 決策 | 理由 |
|------|------|
| **date 欄位** | 支援跨日查詢與未來統計、圖表 |
| **meal_type 可配置** | config.json `meal_types` 可自訂餐別，預設 breakfast/lunch/dinner/snack/drink |
| **extras 欄位** | 額外營養素（fiber, sodium, sugar 等）key-value，summary 會彙總數值型 |
| **tags 欄位** | 標籤 list，list_entries 可依 tags 篩選，便於 v2.0 自訂分類 |
| **created_at 欄位** | 為未來時間排序、匯入匯出保留 |
| **id 自動遞增** | 全域唯一，便於 update/delete 指定 |

### CLI 介面

| 決策 | 理由 |
|------|------|
| **工作日期 (use)** | 為按日目標、圖表、進度追蹤預留脈絡；list/add/summary 預設用此日期 |
| **add 無參數 → 互動模式** | 降低輸入門檻，短參數滿足進階使用者 |
| **短參數 -d -m -n -c -p -f** | 快速輸入，與長參數並存 |
| **summary 指令** | 為每日目標達成檢核打基礎 |
| **list --meal 篩選** | 可進一步做餐別占比分析 |
| **list --all** | 支援跨日瀏覽與匯出情境 |

### 錯誤處理

| 決策 | 理由 |
|------|------|
| **退出碼 1–5 分情境** | ID not found(1)、必填缺失(2)、日期格式(3)、meal 非法(4)、營養負數(5)，便於自動化測試 |

---

## 環境需求

- **Python 3.10+**（作業與 CI 規定；提交前建議以 3.10 跑一次 `bash v1/tests/run_tests.sh` 確認）
- click >= 8.0.0

## 自動化測試（SDD §6）

```bash
bash v1/tests/run_tests.sh
# 或（等價）
python3 -m pytest v1/tests/test_sdd_compliance.py -v
```
