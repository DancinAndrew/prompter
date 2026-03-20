"""promptctl 全域常數，集中管理以利調整與測試。"""

# CLI 版本，與 sdd_v1 一致
VERSION = "1.0"

# list 指令預設 body 預覽字元數
BODY_PREVIEW_LEN = 80

# 檔案讀寫與 JSON 輸出一律使用此編碼
ENCODING = "utf-8"

# 預設資料檔名（與 storage 模組之 _DEFAULT_DATA_FILE 基底名一致）
PROMPTCTL_DATA_FILENAME = "prompts.json"

# list --limit 未指定時不限制筆數（由 storage 回傳全部）
LIST_DEFAULT_LIMIT = None
