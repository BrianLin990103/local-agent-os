# Local Agent OS

一個純本機、GUI-first 的 AI Agent 控制台，目標是讓 Agent 能夠看見螢幕、理解語音、操作滑鼠鍵盤、記住你的偏好，並從錯誤與回饋中改進。

> 目前版本是可運作的 UI + Local Runtime MVP。模型推理、語音轉文字、桌面控制與長期學習模組採用可插拔架構，逐步接入。

## 已包含

- 深色圖形化控制台，不依賴終端機操作
- Ollama、LM Studio、OpenAI 相容 API、Anthropic、Gemini 設定入口
- 本機任務佇列與活動紀錄
- 可編輯的長期記憶
- Safe Mode：滑鼠、鍵盤與高風險操作先要求確認
- 可選 PyAutoGUI 桌面控制適配器
- 所有資料預設保存在 `data/`

## 快速啟動（Windows）

第一次使用，在專案資料夾執行：

```powershell
powershell -ExecutionPolicy Bypass -File .\\install-shortcut.ps1
```

桌面會建立 **Local Agent OS** 圖示。之後只要雙擊圖示，系統就會自動啟動本機服務並開啟控制台，不需要每次輸入指令。

若不使用桌面圖示，也可以執行 `start.ps1` 或直接使用 `py server.py`。

## 選配桌面控制

如果要啟用螢幕截圖、滑鼠與鍵盤操作：

```powershell
py -m pip install pyautogui pillow
```

請注意：桌面控制具有高風險。開發與測試時請保留 Safe Mode，不要讓 Agent 在沒有確認的情況下執行付款、刪除、帳號變更或對外發送。

## Windows 桌面安裝程式

專案現在也支援 Electron + PyInstaller 桌面打包。建置後會產生一般使用者可安裝的 Windows NSIS 安裝程式，安裝程式會自動建立桌面與開始選單捷徑：

```powershell
npm install
npm run build:win
```

輸出位置：`dist/Local Agent OS Setup 0.1.0.exe`。

桌面版採用「Electron Shell + headless Local Runtime」分層：Electron 負責視窗、捷徑與生命週期，Python Runtime 負責 API、記憶與工具。使用者資料會寫到 Windows AppData，不會寫進安裝目錄，也不會把本機記憶或 API Key 打包進 Git。

## 架構參考

桌面產品的分層與體驗參考了 [Hermes Agent](https://github.com/NousResearch/hermes-agent) 的公開桌面架構理念：同一個 Agent Runtime 可以被不同介面共用、模型供應商保持可替換、資料與執行環境分離、GUI 不依賴終端機。這個專案不包含 Hermes Agent 的程式碼，並維持自己的 MIT 開源實作。

## 模型連接方向

- Ollama：`http://localhost:11434`
- LM Studio：通常是 `http://localhost:1234/v1`
- OpenAI 相容 API：填入 Base URL 與模型名稱

API Key 不應寫入程式碼或 commit。正式接入時請使用本機 `.env` 或 Windows 使用者環境變數。

## 開發路線圖

1. 接入 Ollama / OpenAI 相容 API 的真正推理與 tool calling
2. 螢幕擷取 + 視覺模型分析
3. 麥克風錄音與語音轉文字
4. 可回放的操作軌跡與錯誤標註
5. SQLite 記憶庫與向量檢索
6. 技能插件系統與權限沙盒
7. 多 Agent 協作、任務排程與可分享工作流

## 安全原則

這不是一個應該「無限制接管電腦」的工具。任何開源版本都應該保留：權限分級、可停止、完整日誌、敏感操作確認、資料本機優先與可撤銷設定。

## License

MIT，詳見 [LICENSE](LICENSE)。
