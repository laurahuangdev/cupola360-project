import argparse
import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import qrcode

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8-sig"))

def main():
    parser = argparse.ArgumentParser(description="產生 prototype 用的一次性 QR challenge")
    parser.add_argument("--person-id", required=True, help="已登記的匿名 ID")
    parser.add_argument("--seconds", type=int, default=120, help="有效秒數，預設 120")
    args = parser.parse_args()
    if args.seconds < 10 or args.seconds > 3600:
        raise SystemExit("有效秒數請設在 10 到 3600 秒之間。")

    challenge = {
        "person_id": args.person_id,
        "device_id": CONFIG["device_id"],
        "challenge_id": uuid.uuid4().hex,
        "expires_at": (datetime.now(timezone.utc) + timedelta(seconds=args.seconds))
            .replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    }
    payload = json.dumps(challenge, separators=(",", ":"))
    output_dir = ROOT / "data"
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f"challenge_{challenge['challenge_id'][:8]}.png"
    qrcode.make(payload).save(output)

    print("Challenge JSON:")
    print(json.dumps(challenge, ensure_ascii=False, indent=2))
    print(f"QR 圖片已建立：{output}")
    print("請把 QR 顯示在手機螢幕，讓它和已登記者的臉同時進入相機畫面。")

if __name__ == "__main__":
    main()
