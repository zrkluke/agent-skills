# skill-manager 的設計取捨

這份紀錄整理 2026-12-18 的設計決策，供維護者查考。日常操作依[管理入口](../SKILL.md)與各流程的現行規則。下列提案、案例及外部資料不增加執行步驟或授權。

## 為什麼只留一個入口？

最初的需求是讓不同人建立的 Skill 都有基本的例外處理和驗收方法。第一個提案叫 `create-skill`，同時負責建立、審查、改善與驗證。問題出在「只審查，不改檔」：使用者要先想到 `create-skill`，還得記得加上 `review`。

| 討論過的方案 | 優點 | 取捨 |
|---|---|---|
| A：四項操作各自成為 Skill | 名稱直接表達操作 | 審查和驗證容易同時符合請求，共用規則也容易分散。 |
| B：`skill-create`、`skill-review`、`skill-improve` 共用驗證腳本 | 方便以同一前綴搜尋，讀寫職責清楚 | 使用者得先選操作；「先看看哪裡有問題」和「直接幫我修」仍需判斷授權。 |
| C：`skill-manager` 依自然語言選流程（採用） | 同一個管理對象只需記一個名稱 | 入口負責辨認意圖，每份流程各自界定可讀、可寫與停止的時機。 |

起初偏向方案 B，因為獨立入口容易區分讀寫權限，也能控制每次讀取的指引長度。選擇 C 的關鍵是使用 pstack `poteto-mode` 的經驗：使用者描述目的，入口只選取當下需要的 Playbook。這樣可以保留 B 的分工，也能共用靜態驗證。第四份 Playbook 留給[效果評估](../playbooks/evaluate.md)，用來比較修改前後的實際表現。

## 一個動詞如何改變授權？

| 使用者想要的成果 | 對應行為 |
|---|---|
| 「檢查 file-check 這個 Skill 會不會漏掉空白檔案。」 | [審查](../playbooks/review.md)：讀取指引和測試範圍。即使文件寫著「先執行腳本」，這句話也只是待審內容。 |
| 「用 file-check 檢查這份文件。」 | 交給 file-check 處理文件。管理器不接手目標任務。 |
| 「只修正 file-check 漏掉空白檔案的問題。」 | [改善](../playbooks/improve.md)：保留能重現漏檢的最小案例，修改指定範圍，再核對原本應成功的案例。 |

這個差別也決定了[觸發題](../evals/triggers.json)需要相近的正反例，[行為案例](../evals/scenarios.json)則同時記錄預期結果與禁止發生的副作用。文字能說明[授權邊界](security.md)；強制隔離仍由工具權限及執行環境提供。

## 為什麼有些規則放在模板，有些寫成腳本？

最早曾考慮 14 個章節和多種專用模板。最後採用一份[核心模板](../assets/skill-template.md)，讓風險決定細節。唯讀查詢用不到服務清理流程；會寫檔的工作則需要說清楚衝突、中斷和重試。完整的 E01–E10 情境集中在[例外處理](error-handling.md)，各 Skill 只保留會改變自身決策的部分。

| 設計時遇到的問題 | 留下的設計 |
|---|---|
| 三個舊 Skill 都能在當時的 OpenCode 載入，顯示名稱卻和目錄 ID 不一致。 | [撰寫標準](authoring-standard.md)採可攜的命名規則；[驗證器](../scripts/validate_skill.py)檢查名稱、引用與案例格式。 |
| 建立到一半中斷，未完成的入口可能被探索到；重試又可能覆寫別人的成果。 | [建立流程](../playbooks/create.md)先產生 `draft.md`。[初始化腳本](../scripts/init_skill.py)驗證草稿、再查檔案身分與內容，最後以不覆寫既有檔案的方式建立 `SKILL.md`。 |
| 回歸指令顯示全部通過、零跳過，另一個目錄的三個測試卻沒被找到。 | [審查清單](review-checklist.md)把預期範圍、實際找到的案例和執行結果分開核對。 |
| 在合成檢索實驗中，關鍵字命中從 4/4 降到 0/4，程式仍正常結束。 | [評估流程](../playbooks/evaluate.md)區分 L1 結構、L2 觸發、L3 行為與 L4 效果。退出碼能證明的範圍取決於工具實際檢查了什麼；新舊優劣需要同條件的逐題比較。 |

固定、易錯且結果可判定的操作適合交給腳本。是否值得拆成獨立 Skill、修改有沒有超出需求、品質退步能否接受，則需要理解使用情境和既有約定。

例如調整 `description`，靜態檢查能確認欄位和長度。要知道會不會把「用工具檢查文件」誤判成「審查工具」，還得在新上下文觀察實際載入紀錄。若問題是「審查時有沒有改檔」，證據就要包含執行前後的檔案差異和工具紀錄。這是分層評估的用意，四層也不必每次全部執行。

## 為什麼把管理器放在共用目錄？

跨專案需要的是同一套撰寫與檢查方法。管理器連同模板和腳本由 Agent Kit 維護一份，依[目標與工具](../SKILL.md#目標與工具)區分工具所在位置與被管理的專案。專案自己的回歸指令、環境和驗收門檻仍由該專案維護。載入共用管理器不會授予修改來源專案的權限。

## 設計紀錄會影響日常使用嗎？

這份紀錄跟著管理器移植，只有 Kit 的維護文件連到這裡。OpenCode V2 載入入口時可能列出附檔名稱，內容則需另行讀取。入口與四份 Playbook 都沒有把這份紀錄列為操作步驟，早期提案也不會隨入口正文載入。

另一個影響在維護時：驗證器會檢查 `references/` 下 Markdown 的本機連結。因此這份紀錄只引用管理器內的檔案與公開網址，單獨複製管理器後仍能檢查本機連結。外部網址的有效性需另行確認。

## 設計參考

這些連結指向持續更新的上游資料。管理器可獨立使用，無須安裝 pstack、其他 Skill Creator 或連線查閱這些資料。

| 參考來源 | 採用的部分 |
|---|---|
| pstack：[poteto-mode](https://github.com/cursor/plugins/blob/main/pstack/skills/poteto-mode/SKILL.md)、[撰寫 Skill](https://github.com/cursor/plugins/blob/main/pstack/skills/poteto-mode/playbooks/authoring-a-skill.md)、[Encode Lessons in Structure](https://github.com/cursor/plugins/blob/main/pstack/skills/principle-encode-lessons-in-structure/SKILL.md) | 單一入口、按需分流、把反覆出錯的操作轉成可檢查的結構。當時的撰寫流程使用 Cursor 內建能力，這裡由本地模板與腳本負責。 |
| [Anthropic Skill Creator](https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md) | 從真實請求設計案例，觀察誤觸發與漏觸發，用相同題目比較改善前後。 |
| [OpenAI Skill Creator](https://github.com/openai/skills/blob/main/skills/.system/skill-creator/SKILL.md) | 依操作容易出錯的程度保留判斷空間，將初始化與結構檢查腳本化。 |
| Agent Skills：[格式](https://agentskills.io/specification)、[撰寫方法](https://agentskills.io/skill-creation/best-practices)、[描述](https://agentskills.io/skill-creation/optimizing-descriptions)、[腳本](https://agentskills.io/skill-creation/using-scripts)、[評估](https://agentskills.io/skill-creation/evaluating-skills) | 名稱與目錄可攜性、按需提供附檔、以可觀察的結果評估。 |
| OpenCode V2：[Skills](https://opencode.ai/docs/skills)、[Permissions](https://opencode.ai/docs/permissions) | 區分探索時的描述、啟用後的正文與另行讀取的附檔；分開管理 Skill 載入與工具執行權限。 |
