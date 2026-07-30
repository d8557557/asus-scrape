---
name: asus-scrape
description: ASUS 筆電商品圖抓取 + 長圖分割技能。給定華碩筆電型號，從 PChome / 環球Online / Sinya 等電商網站抓取商品圖檔至型號資料夾，並將超長 infographic 自動分割為方型小圖。說「抓華碩圖」「asus-scrape」「華碩筆電圖片」「ASUS 商品圖」時載入。
---

# ASUS 筆電商品圖抓取 + 長圖分割技能

## 腳本位置
```
~\.config\opencode\skills\asus-scrape\
├── SKILL.md
├── asus_scrape.py         主程式（自動化執行）
└── split_infographic.py   長圖分割引擎（可獨立使用）
```

## 支援的電商來源

| 來源 | 需要 | 成功率 |
|------|------|--------|
| **PChome 24h** | PChome 商品 ID（如 `DHABAQ-A900K4SHH`）or 型號搜尋 | 高 |
| **環球Online** | 商品 ID（如 `2EC0321120004847`）| 中（需 CloudFront URL 有效） |
| **Sinya 欣亞** | 型號 Google 搜尋 (`site:sinya.com.tw <型號>`) | 高 |
| **Google 圖片** | 型號 + "ASUS" | 中（需人工篩選） |

## 使用方式

### 自動流程（OpenCode 內執行）

技能載入後，AI 會依次執行：

1. 用 **Playwright** 搜尋 `site:sinya.com.tw <型號>` → 找到商品頁 → 下載圖片
2. 若失敗則搜尋 PChome / 環球Online
3. 所有圖片存入 `./<型號>/` 目錄
4. 掃描目錄內是否有超長圖片（寬 < 1200px 且高/寬比 > 2.0）
5. 若有，執行 `split_infographic.py` 分割

### 手動執行長圖分割

```powershell
python <skill_path>\split_infographic.py <圖片路徑.png> [輸出目錄]
```

### 參數
| 參數 | 說明 |
|------|------|
| `圖片路徑` | 要分割的長條 infographic PNG（必填） |
| `輸出目錄` | 輸出目錄（選填，預設為圖片所在目錄） |

---

## 分割演算法（兩層空白列偵測）

### 核心策略
以「空白列」（該列非白像素 < 30px）為切割點，分兩次處理：

1. **嚴格閾值 (230)**：R/G/B 任 < 230 就算非白，用 ≥25px 的空行間隔做初切
2. **寬鬆閾值 (200)**：針對初切後仍 > 1400px 的區塊，用 ≥15px 的空行間隔補切

### 參數速查
| 參數 | 值 |
|------|-----|
| 非白定義 | 任一通道 < 閾值 |
| 嚴格閾值 | 230 |
| 寬鬆閾值 | 200 |
| 初切最小間隔 | 25px |
| 補切最小間隔 | 15px |
| 目標區段高度 | 500–1200px |
| 目標長寬比 | 0.4–1.3（998px 寬時約 400–1300px） |

---

## 依賴套件

```powershell
pip install pillow numpy playwright
playwright install chromium
```

---

## 處理流程

### Step 1：建立型號資料夾
`New-Item -ItemType Directory -Path "<型號>" -Force`

### Step 2：搜尋商品頁
- 用 Playwright 搜尋 `site:sinya.com.tw <型號>` + `site:24h.pchome.com.tw <型號>`
- 或直接查找已知電商通路

### Step 3：下載圖片
- 過濾 logo、icon、tracking pixel（< 50KB 且 < 200px）
- 保留 product、banner、detail 圖
- 依來源排序命名

### Step 4：偵測長圖
掃描所有 PNG，符合以下條件判定為 infographic：
- 寬 < 1200px
- 高/寬比 > 2.0
- 檔案 > 1MB

### Step 5：分割長圖
執行兩層空白列演算法（見上方），輸出 `型號_detail_XX.png`

---

## 注意事項
- PChome 圖床 (img.pchome.com.tw) 有 429 rate limit，**必須用 Playwright 模擬瀏覽器** 並在每次請求間延遲 1–2 秒
- 環球Online 圖片走 CloudFront CDN，URL 可能過期；若 403 需重新從商品頁獲取
- Sinya 圖片無防禦機制，可直接 `requests.get()`
