import cv2

url = "rtsp://192.168.1.100/streaming"
model = "face_detection_yunet_2023mar.onnx"

cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)

if not cap.isOpened():
    raise SystemExit("無法開啟相機串流，請先確認 VLC 還能播放。")

detector = None

print("YuNet 偵測中，按 q 關閉視窗")

while True:
    ok, frame = cap.read()

    if not ok:
        print("讀取影格失敗")
        break

    # 把全景畫面縮小，讓初次測試跑得輕一點
    height, width = frame.shape[:2]
    scale = 1280 / width
    small = cv2.resize(frame, (1280, int(height * scale)))

    small_h, small_w = small.shape[:2]

    if detector is None:
        detector = cv2.FaceDetectorYN.create(
            model,
            "",
            (small_w, small_h),
            0.8,   # 偵測信心門檻
            0.3,   # 重疊框抑制門檻
            5000,
        )
    else:
        detector.setInputSize((small_w, small_h))

    _, faces = detector.detect(small)

    if faces is not None:
        for face in faces:
            x, y, w, h = face[:4].astype(int)
            cv2.rectangle(small, (x, y), (x + w, y + h), (0, 255, 0), 2)

    cv2.imshow("Cupola360 YuNet Face Detection", small)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()