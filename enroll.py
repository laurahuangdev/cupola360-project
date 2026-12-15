import argparse
import json
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8-sig"))
YUNET = ROOT / CONFIG["yunet_model"]
SFACE = ROOT / CONFIG["sface_model"]

def main():
    parser = argparse.ArgumentParser(description="從一張同意使用的照片註冊匿名人臉 ID")
    parser.add_argument("--id", required=True, help="匿名 ID，例如 person-001")
    parser.add_argument("--image", required=True, help="清楚、正面的人臉照片路徑")
    args = parser.parse_args()

    image = cv2.imread(args.image)
    if image is None:
        raise SystemExit(f"讀不到照片：{args.image}")

    h, w = image.shape[:2]
    detector = cv2.FaceDetectorYN.create(
        str(YUNET), "", (w, h),
        float(CONFIG.get("detect_threshold", 0.8)), 0.3, 5000
    )
    _, faces = detector.detect(image)
    if faces is None or len(faces) == 0:
        raise SystemExit("照片中沒有偵測到人臉，請換一張清楚、正面且光線充足的照片。")

    face = max(faces, key=lambda f: float(f[2] * f[3]))
    recognizer = cv2.FaceRecognizerSF.create(str(SFACE), "")
    aligned = recognizer.alignCrop(image, face)
    feature = recognizer.feature(aligned).astype("float32").reshape(-1)

    db_path = ROOT / CONFIG["face_database"]
    db_path.parent.mkdir(parents=True, exist_ok=True)
    database = json.loads(db_path.read_text(encoding="utf-8-sig")) if db_path.exists() else {}
    database[args.id] = feature.tolist()
    db_path.write_text(json.dumps(database, ensure_ascii=False, indent=2), encoding="utf-8-sig")
    print(f"已將匿名 ID {args.id} 的特徵存入 {db_path}")
    print("程式保存特徵向量，不保存這張原始照片。")

if __name__ == "__main__":
    main()

