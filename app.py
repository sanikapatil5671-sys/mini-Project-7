"""
Document Scanner - One Code Project
-----------------------------------
Tech used in this single file:
Python, Flask, HTML, CSS, JavaScript, OpenCV, NumPy, Pandas,
Matplotlib, Tkinter, and SQLite database.

Run web app:
    python app.py

Run desktop Tkinter helper:
    python app.py --desktop
"""

import os
import io
import sys
import uuid
import shutil
import sqlite3
import datetime as dt
from pathlib import Path
from typing import Optional, Tuple, List, Dict, Any

import cv2
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from flask import Flask, request, jsonify, send_file, send_from_directory, render_template_string

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox
except Exception:
    tk = None
    filedialog = None
    messagebox = None

APP_TITLE = "AI Document Scanner"
BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
SCAN_DIR = BASE_DIR / "scans"
DB_PATH = BASE_DIR / "scanner_history.db"
ALLOWED_EXT = {"png", "jpg", "jpeg", "bmp", "webp"}

UPLOAD_DIR.mkdir(exist_ok=True)
SCAN_DIR.mkdir(exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

HTML_PAGE = r"""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AI Document Scanner</title>
  <style>
    :root{
      --bg:#09111f;--card:#111c31;--card2:#16243d;--text:#ecf3ff;--muted:#a8b5cc;
      --primary:#6ee7ff;--secondary:#a78bfa;--success:#4ade80;--danger:#fb7185;
      --shadow:0 20px 60px rgba(0,0,0,.35);--radius:24px;
    }
    *{box-sizing:border-box} body{margin:0;font-family:Inter,Segoe UI,Arial,sans-serif;background:
      radial-gradient(circle at top left,rgba(103,232,249,.22),transparent 32%),
      radial-gradient(circle at bottom right,rgba(167,139,250,.22),transparent 30%),var(--bg);color:var(--text);min-height:100vh;}
    .nav{display:flex;align-items:center;justify-content:space-between;padding:20px 7%;position:sticky;top:0;z-index:5;background:rgba(9,17,31,.72);backdrop-filter:blur(18px);border-bottom:1px solid rgba(255,255,255,.08)}
    .brand{display:flex;align-items:center;gap:12px;font-weight:800;font-size:22px;letter-spacing:.4px}.logo{width:42px;height:42px;border-radius:14px;background:linear-gradient(135deg,var(--primary),var(--secondary));display:grid;place-items:center;box-shadow:0 10px 30px rgba(110,231,255,.25);animation:float 3s ease-in-out infinite}.logo:before{content:"📄"}.pill{padding:8px 14px;border:1px solid rgba(255,255,255,.12);border-radius:999px;color:var(--muted);font-size:13px}.hero{padding:56px 7% 30px;display:grid;grid-template-columns:1.08fr .92fr;gap:30px;align-items:center}.title{font-size:clamp(38px,6vw,72px);line-height:.95;margin:0 0 18px;font-weight:900}.gradient{background:linear-gradient(90deg,var(--primary),var(--secondary));-webkit-background-clip:text;color:transparent}.subtitle{color:var(--muted);font-size:18px;line-height:1.7;max-width:680px}.heroCard{background:linear-gradient(180deg,rgba(255,255,255,.08),rgba(255,255,255,.03));border:1px solid rgba(255,255,255,.12);border-radius:var(--radius);padding:24px;box-shadow:var(--shadow);position:relative;overflow:hidden}.heroCard:after{content:"";position:absolute;inset:-2px;background:linear-gradient(120deg,transparent,rgba(110,231,255,.18),transparent);transform:translateX(-100%);animation:shine 4s linear infinite}.scannerMock{aspect-ratio:4/3;border-radius:20px;background:linear-gradient(135deg,#1f2d4a,#10192c);display:grid;place-items:center;position:relative;overflow:hidden}.paper{width:66%;height:76%;background:#f8fbff;border-radius:10px;box-shadow:0 20px 40px rgba(0,0,0,.3);transform:perspective(600px) rotateX(8deg) rotateZ(-5deg);position:relative}.paper span{display:block;height:9px;background:#cbd5e1;border-radius:20px;margin:22px}.scanLine{position:absolute;left:12%;right:12%;height:4px;background:linear-gradient(90deg,transparent,var(--primary),transparent);box-shadow:0 0 20px var(--primary);animation:scan 2.2s ease-in-out infinite}.wrap{padding:0 7% 60px;display:grid;grid-template-columns:1fr 1fr;gap:24px}.panel{background:rgba(17,28,49,.86);border:1px solid rgba(255,255,255,.1);border-radius:var(--radius);padding:24px;box-shadow:var(--shadow)}.panel h2{margin:0 0 14px}.drop{border:2px dashed rgba(110,231,255,.45);border-radius:22px;padding:34px;text-align:center;background:rgba(110,231,255,.05);transition:.25s;cursor:pointer}.drop.drag{transform:scale(1.01);background:rgba(110,231,255,.11);border-color:var(--primary)}.drop .big{font-size:54px;display:block;margin-bottom:10px}.controls{display:flex;gap:12px;flex-wrap:wrap;margin-top:16px}.btn{border:0;border-radius:14px;padding:12px 18px;background:linear-gradient(135deg,var(--primary),var(--secondary));color:#06111f;font-weight:800;cursor:pointer;box-shadow:0 14px 28px rgba(110,231,255,.18);transition:.2s}.btn:hover{transform:translateY(-2px)}.btn.secondary{background:#233452;color:var(--text);box-shadow:none}.btn.danger{background:linear-gradient(135deg,#fb7185,#f97316);color:white}.muted{color:var(--muted)}.preview{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:18px}.imgBox{min-height:220px;background:#07101e;border:1px solid rgba(255,255,255,.08);border-radius:18px;overflow:hidden;display:grid;place-items:center;position:relative}.imgBox img{width:100%;height:100%;object-fit:contain}.label{position:absolute;top:10px;left:10px;background:rgba(0,0,0,.45);padding:6px 10px;border-radius:999px;font-size:12px}.status{margin-top:14px;min-height:24px;color:var(--primary);font-weight:700}.progress{height:10px;background:#0a1323;border-radius:999px;overflow:hidden;margin-top:12px}.bar{height:100%;width:0;background:linear-gradient(90deg,var(--primary),var(--secondary));transition:.25s}.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:16px}.stat{background:rgba(255,255,255,.06);border-radius:18px;padding:16px}.stat b{display:block;font-size:24px}.tableWrap{max-height:330px;overflow:auto;border-radius:18px;border:1px solid rgba(255,255,255,.08);margin-top:14px}table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:12px;border-bottom:1px solid rgba(255,255,255,.08);text-align:left}th{position:sticky;top:0;background:#14213a}a{color:var(--primary);text-decoration:none}.chart{width:100%;min-height:260px;background:#07101e;border-radius:18px;margin-top:16px;display:grid;place-items:center;overflow:hidden}.chart img{width:100%;height:auto}.features{padding:0 7% 65px;display:grid;grid-template-columns:repeat(4,1fr);gap:18px}.feature{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.09);border-radius:22px;padding:20px}.feature h3{margin:8px 0}.hidden{display:none}.toast{position:fixed;right:22px;bottom:22px;background:#111c31;border:1px solid rgba(255,255,255,.12);border-radius:16px;padding:14px 18px;box-shadow:var(--shadow);opacity:0;transform:translateY(15px);transition:.25s}.toast.show{opacity:1;transform:translateY(0)}
    @keyframes scan{0%,100%{top:16%}50%{top:82%}}@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}@keyframes shine{to{transform:translateX(100%)}}
    @media(max-width:900px){.hero,.wrap{grid-template-columns:1fr}.features{grid-template-columns:1fr 1fr}.preview{grid-template-columns:1fr}}@media(max-width:560px){.features{grid-template-columns:1fr}.nav{padding:16px}.wrap,.hero,.features{padding-left:16px;padding-right:16px}.stats{grid-template-columns:1fr}.title{font-size:40px}}
  </style>
</head>
<body>
  <nav class="nav"><div class="brand"><div class="logo"></div>AI Document Scanner</div><div class="pill">OpenCV + Flask + SQLite</div></nav>
  <section class="hero">
    <div><h1 class="title">Scan documents with <span class="gradient">one Python file</span></h1><p class="subtitle">Upload any document image. The app detects edges, corrects perspective, enhances text, stores history in SQLite, builds analytics with Pandas and Matplotlib, and runs inside VS Code.</p></div>
    <div class="heroCard"><div class="scannerMock"><div class="paper"><span></span><span></span><span></span><span></span></div><div class="scanLine"></div></div></div>
  </section>
  <main class="wrap">
    <section class="panel"><h2>Upload Document</h2><p class="muted">JPG, PNG, BMP, WEBP supported. Camera/photo image also works.</p><form id="uploadForm"><input id="file" class="hidden" type="file" accept="image/*" /><div id="drop" class="drop"><span class="big">⬆️</span><b>Click or drag image here</b><p class="muted">Auto crop + perspective transform + clean B/W output</p></div><div class="controls"><button type="submit" class="btn">Scan Now</button><button type="button" id="sampleBtn" class="btn secondary">Refresh History</button><button type="button" id="clearBtn" class="btn danger">Clear History</button></div><div class="progress"><div id="bar" class="bar"></div></div><div id="status" class="status"></div></form><div class="preview"><div class="imgBox"><span class="label">Original</span><img id="orig" alt="Original preview" /></div><div class="imgBox"><span class="label">Scanned</span><img id="scan" alt="Scanned preview" /></div></div></section>
    <section class="panel"><h2>Dashboard</h2><p class="muted">SQLite history + Pandas table + Matplotlib chart.</p><div class="stats"><div class="stat"><span class="muted">Total</span><b id="total">0</b></div><div class="stat"><span class="muted">Avg confidence</span><b id="avg">0%</b></div><div class="stat"><span class="muted">Last scan</span><b id="last">-</b></div></div><div class="chart"><img id="chart" alt="Chart" /></div><div class="tableWrap"><table><thead><tr><th>ID</th><th>Date</th><th>Size</th><th>Confidence</th><th>File</th></tr></thead><tbody id="rows"></tbody></table></div></section>
  </main>
  <section class="features"><div class="feature"><h3>📐 Edge Detection</h3><p class="muted">Canny + contour detection finds the paper boundary.</p></div><div class="feature"><h3>🔄 Perspective Fix</h3><p class="muted">Four point transform makes the document straight.</p></div><div class="feature"><h3>✨ Text Enhance</h3><p class="muted">Adaptive threshold improves readability.</p></div><div class="feature"><h3>📊 Analytics</h3><p class="muted">Scan records are stored and visualized.</p></div></section>
  <div id="toast" class="toast"></div>
  <script>
    const fileInput=document.getElementById('file'),drop=document.getElementById('drop'),form=document.getElementById('uploadForm'),statusBox=document.getElementById('status'),bar=document.getElementById('bar'),orig=document.getElementById('orig'),scan=document.getElementById('scan'),rows=document.getElementById('rows'),chart=document.getElementById('chart'),toast=document.getElementById('toast');
    function showToast(msg){toast.textContent=msg;toast.classList.add('show');setTimeout(()=>toast.classList.remove('show'),2400)}
    function setProgress(v){bar.style.width=v+'%'}
    drop.onclick=()=>fileInput.click();
    drop.ondragover=e=>{e.preventDefault();drop.classList.add('drag')};
    drop.ondragleave=()=>drop.classList.remove('drag');
    drop.ondrop=e=>{e.preventDefault();drop.classList.remove('drag');if(e.dataTransfer.files.length){fileInput.files=e.dataTransfer.files;previewOriginal()}};
    fileInput.onchange=previewOriginal;
    function previewOriginal(){const f=fileInput.files[0];if(!f)return;orig.src=URL.createObjectURL(f);scan.removeAttribute('src');statusBox.textContent='Selected: '+f.name;setProgress(15)}
    form.onsubmit=async e=>{e.preventDefault();const f=fileInput.files[0];if(!f){showToast('Please choose image first');return}const data=new FormData();data.append('image',f);statusBox.textContent='Scanning document...';setProgress(40);try{const res=await fetch('/upload',{method:'POST',body:data});const out=await res.json();if(!out.ok)throw new Error(out.error||'Failed');setProgress(100);scan.src=out.scanned_url+'?t='+Date.now();statusBox.textContent='Done. Confidence: '+out.confidence+'%';showToast('Document scanned successfully');loadHistory()}catch(err){statusBox.textContent='Error: '+err.message;showToast('Scan failed')}setTimeout(()=>setProgress(0),1000)};
    async function loadHistory(){const res=await fetch('/history');const data=await res.json();document.getElementById('total').textContent=data.total;document.getElementById('avg').textContent=data.avg_confidence+'%';document.getElementById('last').textContent=data.last_scan||'-';rows.innerHTML='';data.items.forEach(r=>{const tr=document.createElement('tr');tr.innerHTML=`<td>${r.id}</td><td>${r.created_at}</td><td>${r.width}x${r.height}</td><td>${r.confidence}%</td><td><a href="${r.scanned_url}" target="_blank">open</a></td>`;rows.appendChild(tr)});chart.src='/chart?t='+Date.now()}
    document.getElementById('sampleBtn').onclick=loadHistory;
    document.getElementById('clearBtn').onclick=async()=>{if(!confirm('Clear all scan history?'))return;await fetch('/clear',{method:'POST'});loadHistory();showToast('History cleared')};
    loadHistory();
  </script>
</body>
</html>
"""


def init_db() -> None:
    """Create SQLite database table."""
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS scans(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_name TEXT NOT NULL,
                original_path TEXT NOT NULL,
                scanned_path TEXT NOT NULL,
                width INTEGER,
                height INTEGER,
                confidence REAL,
                created_at TEXT NOT NULL
            )
            """
        )
        con.commit()


def allowed(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT


def unique_name(filename: str, prefix: str = "doc") -> str:
    ext = filename.rsplit(".", 1)[1].lower() if "." in filename else "jpg"
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{stamp}_{uuid.uuid4().hex[:8]}.{ext}"


def order_points(pts: np.ndarray) -> np.ndarray:
    """Order four points: top-left, top-right, bottom-right, bottom-left."""
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    diff = np.diff(pts, axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    return rect


def four_point_transform(image: np.ndarray, pts: np.ndarray) -> np.ndarray:
    rect = order_points(pts)
    (tl, tr, br, bl) = rect
    width_a = np.linalg.norm(br - bl)
    width_b = np.linalg.norm(tr - tl)
    max_width = max(int(width_a), int(width_b), 1)
    height_a = np.linalg.norm(tr - br)
    height_b = np.linalg.norm(tl - bl)
    max_height = max(int(height_a), int(height_b), 1)
    dst = np.array([[0, 0], [max_width - 1, 0], [max_width - 1, max_height - 1], [0, max_height - 1]], dtype="float32")
    matrix = cv2.getPerspectiveTransform(rect, dst)
    warped = cv2.warpPerspective(image, matrix, (max_width, max_height))
    return warped


def resize_for_detection(image: np.ndarray, height: int = 720) -> Tuple[np.ndarray, float]:
    h, w = image.shape[:2]
    ratio = h / float(height) if h > height else 1.0
    new_w = int(w / ratio)
    resized = cv2.resize(image, (new_w, height)) if ratio != 1.0 else image.copy()
    return resized, ratio


def find_document_contour(image: np.ndarray) -> Tuple[Optional[np.ndarray], float]:
    """Find document contour and return confidence score."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(gray, 55, 180)
    kernel = np.ones((3, 3), np.uint8)
    edged = cv2.dilate(edged, kernel, iterations=1)
    contours, _ = cv2.findContours(edged.copy(), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:8]
    image_area = image.shape[0] * image.shape[1]
    best = None
    best_score = 0.0
    for cnt in contours:
        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)
        area = cv2.contourArea(cnt)
        if len(approx) == 4 and area > image_area * 0.08:
            score = min(99.0, (area / image_area) * 130)
            if score > best_score:
                best = approx.reshape(4, 2)
                best_score = score
    return best, round(best_score, 2)


def enhance_scan(warped: np.ndarray) -> np.ndarray:
    """Improve document readability."""
    gray = cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY)
    gray = cv2.bilateralFilter(gray, 9, 75, 75)
    bright = cv2.convertScaleAbs(gray, alpha=1.08, beta=8)
    thresh = cv2.adaptiveThreshold(bright, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 21, 12)
    return thresh


def scan_document(input_path: Path, output_path: Path) -> Dict[str, Any]:
    """Main OpenCV scanner pipeline."""
    image = cv2.imread(str(input_path))
    if image is None:
        raise ValueError("Image cannot be read. Try JPG or PNG file.")
    original = image.copy()
    small, ratio = resize_for_detection(image)
    contour, confidence = find_document_contour(small)
    if contour is not None:
        contour = contour * ratio
        warped = four_point_transform(original, contour.astype("float32"))
    else:
        warped = original
        confidence = 35.0
    scanned = enhance_scan(warped)
    if scanned.shape[0] < scanned.shape[1]:
        pass
    cv2.imwrite(str(output_path), scanned)
    h, w = scanned.shape[:2]
    return {"width": int(w), "height": int(h), "confidence": round(float(confidence), 2)}


def save_history(original_name: str, original_path: Path, scanned_path: Path, width: int, height: int, confidence: float) -> int:
    now = dt.datetime.now().strftime("%d-%m-%Y %H:%M")
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute(
            "INSERT INTO scans(original_name, original_path, scanned_path, width, height, confidence, created_at) VALUES(?,?,?,?,?,?,?)",
            (original_name, str(original_path), str(scanned_path), width, height, confidence, now),
        )
        con.commit()
        return int(cur.lastrowid)


def load_history_df() -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as con:
        df = pd.read_sql_query("SELECT * FROM scans ORDER BY id DESC", con)
    return df


def rel_scan_url(path_value: str) -> str:
    return "/scans/" + Path(path_value).name


@app.route("/")
def index():
    return render_template_string(HTML_PAGE)


@app.route("/upload", methods=["POST"])
def upload():
    if "image" not in request.files:
        return jsonify({"ok": False, "error": "No image uploaded"}), 400
    file = request.files["image"]
    if file.filename == "" or not allowed(file.filename):
        return jsonify({"ok": False, "error": "Only png, jpg, jpeg, bmp, webp allowed"}), 400
    in_name = unique_name(file.filename, "original")
    out_name = unique_name("scanned.png", "scan")
    input_path = UPLOAD_DIR / in_name
    output_path = SCAN_DIR / out_name
    file.save(input_path)
    try:
        result = scan_document(input_path, output_path)
        scan_id = save_history(file.filename, input_path, output_path, result["width"], result["height"], result["confidence"])
        return jsonify({
            "ok": True,
            "id": scan_id,
            "scanned_url": rel_scan_url(str(output_path)),
            "width": result["width"],
            "height": result["height"],
            "confidence": result["confidence"],
        })
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/history")
def history():
    df = load_history_df()
    if df.empty:
        return jsonify({"total": 0, "avg_confidence": 0, "last_scan": None, "items": []})
    df["scanned_url"] = df["scanned_path"].apply(rel_scan_url)
    items = df.head(20)[["id", "created_at", "width", "height", "confidence", "scanned_url"]].to_dict(orient="records")
    avg_conf = round(float(df["confidence"].mean()), 1)
    last_scan = str(df.iloc[0]["created_at"])
    return jsonify({"total": int(len(df)), "avg_confidence": avg_conf, "last_scan": last_scan, "items": items})


@app.route("/chart")
def chart():
    df = load_history_df()
    fig, ax = plt.subplots(figsize=(7, 3.2))
    if df.empty:
        ax.text(0.5, 0.5, "No scans yet", ha="center", va="center", fontsize=16)
        ax.set_axis_off()
    else:
        df2 = df.copy()
        df2["date"] = pd.to_datetime(df2["created_at"], format="%d-%m-%Y %H:%M", errors="coerce").dt.strftime("%d %b")
        daily = df2.groupby("date").size().tail(7)
        daily.plot(kind="bar", ax=ax)
        ax.set_title("Scans by day")
        ax.set_xlabel("Date")
        ax.set_ylabel("Count")
        ax.grid(axis="y", alpha=0.25)
        plt.xticks(rotation=0)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=140, transparent=True)
    plt.close(fig)
    buf.seek(0)
    return send_file(buf, mimetype="image/png")


@app.route("/scans/<path:filename>")
def scans(filename: str):
    return send_from_directory(SCAN_DIR, filename)


@app.route("/uploads/<path:filename>")
def uploads(filename: str):
    return send_from_directory(UPLOAD_DIR, filename)


@app.route("/clear", methods=["POST"])
def clear():
    with sqlite3.connect(DB_PATH) as con:
        con.execute("DELETE FROM scans")
        con.commit()
    for folder in [UPLOAD_DIR, SCAN_DIR]:
        for file in folder.glob("*"):
            if file.is_file():
                file.unlink(missing_ok=True)
    return jsonify({"ok": True})


def run_desktop_gui() -> None:
    """Small Tkinter launcher for local desktop scanning."""
    if tk is None:
        print("Tkinter is not available on this system.")
        return
    init_db()
    root = tk.Tk()
    root.title("Document Scanner - Desktop")
    root.geometry("520x330")
    root.configure(bg="#09111f")
    title = tk.Label(root, text="AI Document Scanner", fg="#ecf3ff", bg="#09111f", font=("Segoe UI", 22, "bold"))
    title.pack(pady=24)
    info = tk.Label(root, text="Choose an image and this tool will create a scanned copy.\nDatabase history is shared with the Flask web app.", fg="#a8b5cc", bg="#09111f", font=("Segoe UI", 11))
    info.pack(pady=8)
    status = tk.Label(root, text="Ready", fg="#6ee7ff", bg="#09111f", font=("Segoe UI", 11, "bold"))
    status.pack(pady=12)
    def choose_file() -> None:
        path = filedialog.askopenfilename(title="Select document image", filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp *.webp")])
        if not path:
            return
        try:
            src = Path(path)
            in_name = unique_name(src.name, "desktop_original")
            out_name = unique_name("desktop_scan.png", "desktop_scan")
            input_path = UPLOAD_DIR / in_name
            output_path = SCAN_DIR / out_name
            shutil.copy(src, input_path)
            result = scan_document(input_path, output_path)
            save_history(src.name, input_path, output_path, result["width"], result["height"], result["confidence"])
            status.config(text=f"Saved: {output_path.name} | Confidence {result['confidence']}%")
            messagebox.showinfo("Done", f"Scanned file saved:\n{output_path}")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
    btn = tk.Button(root, text="Choose Image & Scan", command=choose_file, bg="#6ee7ff", fg="#06111f", font=("Segoe UI", 12, "bold"), padx=20, pady=10, relief="flat")
    btn.pack(pady=18)
    hint = tk.Label(root, text="Tip: Run 'python app.py' for the animated web dashboard.", fg="#a8b5cc", bg="#09111f")
    hint.pack(side="bottom", pady=18)
    root.mainloop()


def main() -> None:
    init_db()
    if "--desktop" in sys.argv:
        run_desktop_gui()
    else:
        print("\nDocument Scanner running...")
        print("Open in browser: http://127.0.0.1:5000")
        print("Stop server: CTRL + C\n")
        app.run(debug=True, host="127.0.0.1", port=5000)


if __name__ == "__main__":
    main()
