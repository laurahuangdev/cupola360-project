import json
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.json"
if not CONFIG_PATH.exists():
    raise SystemExit("找不到 config.json。請先複製 config.example.json 並檢查串流位址。")
CONFIG = json.loads(CONFIG_PATH.read_text(encoding="utf-8-sig"))

def load_used_challenges(path: Path) -> set[str]:
    used = set()
    if not path.exists():
        return used
    with path.open("r", encoding="utf-8-sig") as f:
        for line in f:
            try:
                item = json.loads(line)
                if item.get("challenge_id"):
                    used.add(item["challenge_id"])
            except json.JSONDecodeError:
                continue
    return used

def parse_challenge(raw: str):
    try:
        data = json.loads(raw)
        required = ("person_id", "device_id", "challenge_id", "expires_at")
        if not isinstance(data, dict) or not all(isinstance(data.get(key), str) and data[key] for key in required):
            return None
        expires = datetime.fromisoformat(data["expires_at"].replace("Z", "+00:00"))
        if expires.tzinfo is None:
            return None
        if expires.astimezone(timezone.utc) <= datetime.now(timezone.utc):
            return None
        return data
    except (ValueError, TypeError, json.JSONDecodeError):
        return None

def main():
    db_path = ROOT / CONFIG["face_database"]
    if not db_path.exists():
        raise SystemExit("尚無已登記人臉。先執行 enroll.py 登記一個匿名 ID。")

    database = json.loads(db_path.read_text(encoding="utf-8-sig"))
    if not database:
        raise SystemExit("人臉資料庫是空的，請先登記人臉。")

    yunet_path = ROOT / CONFIG["yunet_model"]
    sface_path = ROOT / CONFIG["sface_model"]
    for path in (yunet_path, sface_path):
        if not path.exists():
            raise SystemExit(f"找不到模型檔：{path}。請先執行 python download_models.py")

    process_width = int(CONFIG.get("process_width", 1280))
    face_threshold = float(CONFIG.get("face_threshold", 0.363))
    detect_threshold = float(CONFIG.get("detect_threshold", 0.8))
    event_path = ROOT / CONFIG["event_log"]
    event_path.parent.mkdir(parents=True, exist_ok=True)
    used_challenges = load_used_challenges(event_path)

    capture = cv2.VideoCapture(CONFIG["stream_url"], cv2.CAP_FFMPEG)
    if not capture.isOpened():
        raise SystemExit("無法開啟 RTSP 串流。請確認 VLC 可播放且 config.json 的位址正確。")

    recognizer = cv2.FaceRecognizerSF.create(str(sface_path), "")
    detector = None
    qr_detector = cv2.QRCodeDetector()
    print("Prototype 執行中：同一畫面需看到已登記人臉與有效 QR。按 q 離開。")

    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                print("讀取影格失敗，停止串流。")
                break

            h, w = frame.shape[:2]
            scaled_h = max(1, round(h * process_width / w))
            view = cv2.resize(frame, (process_width, scaled_h))

            if detector is None:
                detector = cv2.FaceDetectorYN.create(
                    str(yunet_path), "", (view.shape[1], view.shape[0]),
                    detect_threshold, 0.3, 5000
                )
            else:
                detector.setInputSize((view.shape[1], view.shape[0]))

            _, faces = detector.detect(view)
            raw_qr, _, _ = qr_detector.detectAndDecode(view)
            challenge = parse_challenge(raw_qr) if raw_qr else None

            best_person, best_score, best_box = None, -1.0, None
            if faces is not None:
                for face in faces:
                    aligned = recognizer.alignCrop(view, face)
                    feature = recognizer.feature(aligned)
                    for person_id, stored in database.items():
                        score = float(recognizer.match(
                            feature,
                            np.asarray(stored, dtype=np.float32).reshape(1, -1),
                            cv2.FaceRecognizerSF_FR_COSINE
                        ))
                        if score > best_score:
                            best_person, best_score, best_box = person_id, score, face[:4].astype(int)

            status, color = "No valid face/QR match", (0, 0, 255)
            if best_box is not None:
                x, y, bw, bh = best_box
                known = best_score >= face_threshold
                label = f"{best_person} {best_score:.2f}" if known else f"Unknown {best_score:.2f}"
                color = (0, 200, 0) if known else (0, 0, 255)
                cv2.rectangle(view, (x, y), (x + bw, y + bh), color, 2)
                cv2.putText(view, label, (x, max(25, y - 8)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)

                if known and challenge:
                    same_person = challenge["person_id"] == best_person
                    correct_device = challenge["device_id"] == CONFIG["device_id"]
                    unused = challenge["challenge_id"] not in used_challenges
                    if same_person and correct_device and unused:
                        event = {
                            "event_type": "physical_human_presence",
                            "person_id": best_person,
                            "device_id": CONFIG["device_id"],
                            "location": CONFIG.get("location", ""),
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "challenge_id": challenge["challenge_id"],
                            "face_cosine_score": round(best_score, 4),
                            "relevance": "prototype: face and QR observed in the same camera frame"
                        }
                        with event_path.open("a", encoding="utf-8") as f:
                            f.write(json.dumps(event, ensure_ascii=False) + "\n")
                        used_challenges.add(challenge["challenge_id"])
                        status, color = f"PHP saved: {best_person}", (0, 200, 0)
                        print(status, event["timestamp"])
                    elif not same_person:
                        status = "QR person does not match face"
                    elif not correct_device:
                        status = "QR device does not match this camera"
                    elif not unused:
                        status = "QR challenge already used"
                    else:
                        status = "Face + QR seen, challenge invalid"
                elif known:
                    status = f"Known face: {best_person}; show a valid QR"
                else:
                    status = "Face not enrolled"

            cv2.putText(view, status, (12, 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)
            cv2.imshow("Cupola360 PHP Prototype", view)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        capture.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()



