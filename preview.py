import cv2

url = "rtsp://192.168.1.100/streaming"
cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)

if not cap.isOpened():
    raise SystemExit(
        "無法開啟 RTSP 串流。請確認 VLC 可播放、相機 IP 正確，"
        "並檢查相機是否需要串流帳密。"
    )

print("串流已開啟，按 q 關閉視窗")

while True:
    ok, frame = cap.read()

    if not ok:
        print("讀取影格失敗")
        break

    cv2.imshow("Cupola360", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()