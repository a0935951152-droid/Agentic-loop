# 變更審查記錄（模板）

> **用法**（NRF-keyless 制度）：結構性改動（schema、治理規則、管線介面、儀錶板合約）前，
> 複製此檔 → 改名 `XXX_YYYYMMDD_更動vX.md`（`XXX`=範圍/模組）。小改（面板調整、加 metric）不用開。

- **作者**：
- **日期**：YYYY-MM-DD
- **範圍**：<pipeline/common / 03_agent / dashboard / skills 治理 / ...>
- **關聯 commit**：<hash（合併後補）>

## 1. 動機（為什麼改）

## 2. 變更清單（改了什麼）
| 檔案 | 動作 | 摘要 |
|---|---|---|
|  | 新增 / 修改 / 刪除 |  |

## 3. 影響 / 風險
<是否動到 tracker 事件 schema（唯一合約，只准加欄位）？是否影響 candidate/verified 治理門？
是否破壞舊 runs/ 的可讀性？>

## 4. 回滾方式
<git revert / 還原步驟>
