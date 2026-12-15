import hashlib
from pathlib import Path
from urllib.request import urlretrieve

MODELS = {
    Path("models/face_recognition_sface_2021dec.onnx"): (
        "https://huggingface.co/opencv/opencv_zoo/resolve/main/"
        "models/face_recognition_sface/face_recognition_sface_2021dec.onnx",
        "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79",
    ),
}

def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

for path, (url, expected) in MODELS.items():
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and sha256(path) == expected:
        print(f"已存在且驗證成功：{path}")
        continue
    print(f"下載模型：{path}（約 39 MB）")
    urlretrieve(url, path)
    actual = sha256(path)
    if actual.lower() != expected.lower():
        path.unlink(missing_ok=True)
        raise SystemExit(f"SHA256 不符，已刪除錯誤檔案。預期 {expected}，實際 {actual}")
    print(f"下載與驗證完成：{path}")
