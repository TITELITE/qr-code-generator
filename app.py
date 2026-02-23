from __future__ import annotations

import io
import re
from urllib.parse import quote

from flask import Flask, jsonify, render_template, request, send_file
import qrcode
from PIL import Image

app = Flask(__name__)

HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def clamp_int(value, default: int, min_v: int, max_v: int) -> int:
    try:
        n = int(value)
        return max(min_v, min(max_v, n))
    except Exception:
        return default


def safe_color(value, default: str) -> str:
    if isinstance(value, str) and HEX_COLOR_RE.match(value):
        return value
    return default


def safe_filename(name: str) -> str:
    """
    Разрешаем: буквы/цифры/пробел/._-() и ограничиваем длину.
    Убираем слэши и опасные символы.
    """
    if not isinstance(name, str):
        return "qr code"
    name = name.strip()
    if not name:
        return "qr code"

    name = re.sub(r"[^\w\s\.\-\(\)_]", "", name, flags=re.UNICODE)
    name = name.replace("/", " ").replace("\\", " ")
    name = re.sub(r"\s+", " ", name).strip()
    return name[:80] if name else "qr code"


def make_qr_png_or_jpg(data: str, box_size: int, border: int, fg: str, bg: str) -> Image.Image:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)
    return qr.make_image(fill_color=fg, back_color=bg).convert("RGB")


def make_qr_svg_bytes(data: str, box_size: int, border: int, fg: str, bg: str) -> bytes:
    """
    Генерируем SVG вручную из матрицы QR.
    box_size = размер модуля (px). border учитывается в матрице.
    """
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=1,          # для матрицы не важно
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)

    matrix = qr.get_matrix()  # list[list[bool]]
    n = len(matrix)           # количество модулей по стороне (включая border)
    size = n * box_size

    parts = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{size}" height="{size}" viewBox="0 0 {size} {size}" '
        f'shape-rendering="crispEdges">'
    )

    # фон
    parts.append(f'<rect width="{size}" height="{size}" fill="{bg}"/>')

    # модули
    for y, row in enumerate(matrix):
        for x, cell in enumerate(row):
            if cell:
                parts.append(
                    f'<rect x="{x * box_size}" y="{y * box_size}" '
                    f'width="{box_size}" height="{box_size}" fill="{fg}"/>'
                )

    parts.append("</svg>")
    svg = "".join(parts)
    return svg.encode("utf-8")


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/preview")
def api_preview():
    payload = request.json or {}
    data = payload.get("data", "")
    data = data if isinstance(data, str) else ""
    data = data.strip()

    if not data:
        return jsonify({"ok": False, "error": "Введите текст или ссылку."}), 400
    if len(data) > 2048:
        return jsonify({"ok": False, "error": "Слишком длинный текст (макс 2048 символов)."}), 400

    box_size = clamp_int(payload.get("size", 8), default=8, min_v=2, max_v=30)
    border = clamp_int(payload.get("border", 4), default=4, min_v=0, max_v=20)
    fg = safe_color(payload.get("fg", "#000000"), "#000000")
    bg = safe_color(payload.get("bg", "#FFFFFF"), "#FFFFFF")

    img = make_qr_png_or_jpg(data, box_size, border, fg, bg)

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    buf.seek(0)

    import base64
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return jsonify({"ok": True, "dataUrl": f"data:image/png;base64,{b64}"})


@app.get("/download")
def download():
    data = request.args.get("data", "").strip()
    fmt = request.args.get("fmt", "png").lower()

    if not data:
        return "Empty data", 400
    if len(data) > 2048:
        return "Data too long", 400
    if fmt not in ("png", "jpg", "jpeg", "svg"):
        return "Unsupported format", 400

    box_size = clamp_int(request.args.get("size", "8"), default=8, min_v=2, max_v=30)
    border = clamp_int(request.args.get("border", "4"), default=4, min_v=0, max_v=20)
    fg = safe_color(request.args.get("fg", "#000000"), "#000000")
    bg = safe_color(request.args.get("bg", "#FFFFFF"), "#FFFFFF")

    filename = safe_filename(request.args.get("filename", "qr code"))

    # --- SVG ---
    if fmt == "svg":
        svg_bytes = make_qr_svg_bytes(data, box_size, border, fg, bg)
        buf = io.BytesIO(svg_bytes)
        buf.seek(0)

        resp = send_file(
            buf,
            mimetype="image/svg+xml",
            as_attachment=True,
            download_name=f"{filename}.svg",
        )

        quoted = quote(f"{filename}.svg")
        resp.headers["Content-Disposition"] = (
            f'attachment; filename="{filename}.svg"; filename*=UTF-8\'\'{quoted}'
        )
        return resp

    # --- PNG/JPG ---
    ext = "png" if fmt == "png" else "jpg"
    img = make_qr_png_or_jpg(data, box_size, border, fg, bg)

    buf = io.BytesIO()
    if ext == "png":
        img.save(buf, format="PNG", optimize=True)
        mimetype = "image/png"
    else:
        img = img.convert("RGB")
        img.save(buf, format="JPEG", quality=92, optimize=True)
        mimetype = "image/jpeg"
    buf.seek(0)

    resp = send_file(
        buf,
        mimetype=mimetype,
        as_attachment=True,
        download_name=f"{filename}.{ext}",
    )

    quoted = quote(f"{filename}.{ext}")
    resp.headers["Content-Disposition"] = (
        f'attachment; filename="{filename}.{ext}"; filename*=UTF-8\'\'{quoted}'
    )
    return resp


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)