# Cupola360 PHP Prototype（單機版）

本專案提供單台 Windows 電腦連接一台 Cupola360 的 prototype。程式透過 RTSP 讀取全景影像，以 YuNet 偵測臉、SFace 比對本機登記特徵，再用 OpenCV QRCodeDetector 讀取 QR。同一畫面同時出現已登記且符合 QR person_id 的人臉與有效 QR 時，程式才新增一筆本機 PHP 事件。

## 範圍與限制

- 單機 prototype：事件寫入 data/php_events.jsonl，尚未送到伺服器或樹莓派。
- QR 使用 JSON，需包含 person_id、device_id、challenge_id、expires_at。expires_at 必須是含時區的 ISO 8601 時間，例如 2026-12-08T08:30:00Z。
- 程式檢查有效期限、人臉 ID、相機 device ID，並避免重複記錄已用 challenge_id。
- QR 尚未經伺服器簽章，因此 prototype 無法防止偽造 QR 或完整重播攻擊；不要用於真實門禁、出勤或身分驗證。
- SFace cosine threshold 0.363 是 OpenCV 文件的參考值，實際門檻需用你們的測試資料調整。
- 使用人臉前請取得當事人同意。程式保存 embedding 特徵，不保存登記原圖；特徵仍是敏感資料，請勿公開分享。

## 安裝與設定

在 PowerShell 進入專案資料夾並啟用目前虛擬環境：

    cd D:\\LAB\\cupola360-project
    .\\.venv3\\Scripts\\Activate.ps1

若尚未安裝依賴：

    python -m pip install -r requirements.txt

專案已預先建立 config.json；若檔案遺失，從範本複製後編輯：

    if (!(Test-Path config.json)) { Copy-Item config.example.json config.json }
    notepad config.json

確認 RTSP 位址、location、device_id。若串流需要帳密，不要分享 config.json，也不要提交到版控。

下載並驗證 SFace 模型（約 39 MB）：

    python download_models.py

YuNet 模型應位於專案根目錄，檔名為 face_detection_yunet_2023mar.onnx。

## 登記測試人臉

使用已同意參與測試者的清楚正面照：

    python enroll.py --id person-001 --image "D:\\LAB\\test-face.jpg"

每個 ID 目前保存一組特徵；用相同 ID 再登記會覆寫。特徵存於 data/face_db.json。

## 產生測試 QR

登記完人臉後，建立一張有效 120 秒的一次性 QR：

    python make_challenge.py --person-id person-001

程式會在 data 資料夾建立 QR PNG。將它顯示在手機上，或以另一個螢幕呈現，讓 QR 和已登記者的臉同時進入相機畫面。可用 --seconds 300 調整有效時間。

## 執行與測試 QR

    python php_prototype.py

讓已登記的人臉與尚未過期、格式符合的 QR 同時出現在相機畫面。按 q 離開。成功時畫面和終端會顯示 PHP saved，事件追加至 data/php_events.jsonl。

QR JSON 範例（person_id、device_id 及時間需配合 config.json；每次測試使用新的 challenge_id）：

    {"person_id":"person-001","device_id":"cupola360-01","challenge_id":"demo-001","expires_at":"2026-12-08T08:30:00Z"}

可用 QR 產生器把 JSON 轉成 QR。此靜態 prototype 沒有 QR 簽章，不可視為正式安全驗證。

## 檔案說明

- preview.py：RTSP 即時預覽。
- detect.py：YuNet 綠框測試程式。
- download_models.py：下載並核對 SFace ONNX 模型。
- make_challenge.py：產生 prototype 用的一次性 QR 圖片。
- enroll.py：從照片建立匿名人臉特徵資料。
- php_prototype.py：人臉比對、QR 驗證與本機 PHP 事件紀錄。
- config.example.json：設定範本；實際設定放在 config.json，已加入 .gitignore。


