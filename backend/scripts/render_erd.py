"""Render the database ERD (Supabase-style) and the table reference from the SQLAlchemy models.

    python -m backend.scripts.render_erd          # writes docs/assets/erd.png and docs/database.md

Everything comes from backend.app.models (Base.metadata), so the diagram cannot drift from the code:
re-run this script after changing a model.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from sqlalchemy import Column, Table

from backend.app.models import Base

ROOT = Path(__file__).resolve().parents[2]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

# Supabase-like dark palette
BG, CARD, HEADER, BORDER = (18, 18, 18), (32, 32, 32), (44, 44, 44), (62, 62, 62)
TEXT, MUTED, ACCENT, FK_COLOR = (236, 236, 236), (150, 150, 150), (62, 207, 142), (110, 160, 255)

# Column (x) and order of the tables; rows are stacked with a gap inside each column.
LAYOUT = [  # every relationship joins neighbouring columns (or loops inside one), so no line runs under a card
    ["audit_logs"],
    ["users", "llm_profiles", "override_logs"],
    ["runs"],
    ["run_steps", "cameras"],
    ["camera_rois", "locations"],
]
DESCRIPTIONS = {
    "users": "Tài khoản đăng nhập; mật khẩu băm bcrypt; token_version tăng khi thu hồi phiên.",
    "cameras": "Nguồn camera (RTSP, file video, ảnh SUMO) và cấu hình detector, hiệu chuẩn vận tốc.",
    "camera_rois": "Vùng ROI (đa giác 0..1) của từng hướng di chuyển trên một camera.",
    "locations": "Nút giao trên bản đồ Đà Nẵng, gắn với một camera và kịch bản SUMO.",
    "llm_profiles": "Cấu hình LLM (model, base_url); API key mã hoá Fernet, chỉ lưu 4 ký tự gợi ý.",
    "runs": "Một lần chạy mô phỏng: bộ điều khiển, nguồn quan sát, trạng thái, tổng kết chỉ số.",
    "run_steps": "Từng bước quyết định của một run: pha, nguồn quyết định, giải thích, trạng thái nút giao.",
    "override_logs": "Lần điều hành viên ép pha thủ công trong một run.",
    "audit_logs": "Nhật ký hệ thống: ai làm gì, trên tài nguyên nào, từ IP nào.",
}
W_CARD, ROW_H, HEAD_H, GAP_X, GAP_Y, MARGIN, TITLE_H = 430, 30, 46, 150, 60, 60, 90


def type_name(col: Column) -> str:
    t = str(col.type).lower()
    return {"datetime": "timestamp", "integer": "int", "boolean": "bool"}.get(t, t)


def bezier(p0, c1, c2, p3, t: float) -> tuple[float, float]:
    """Point at t on the cubic Bezier curve p0 -> p3 with control points c1, c2."""
    a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t**2, t**3
    return a * p0[0] + b * c1[0] + c * c2[0] + d * p3[0], a * p0[1] + b * c1[1] + c * c2[1] + d * p3[1]


def render(out: Path) -> None:
    tables: dict[str, Table] = {t.name: t for t in Base.metadata.sorted_tables}
    placed = {name for col in LAYOUT for name in col}
    missing = set(tables) - placed
    if missing:
        raise SystemExit(f"add these tables to LAYOUT: {sorted(missing)}")

    f_title, f_head = ImageFont.truetype(FONT_BOLD, 34), ImageFont.truetype(FONT_BOLD, 21)
    f_col, f_type = ImageFont.truetype(FONT, 17), ImageFont.truetype(FONT_MONO, 15)
    f_badge, f_small = ImageFont.truetype(FONT_BOLD, 11), ImageFont.truetype(FONT, 15)

    boxes: dict[str, tuple[int, int, int, int]] = {}
    height = 0
    for ci, column in enumerate(LAYOUT):
        x, y = MARGIN + ci * (W_CARD + GAP_X), MARGIN + TITLE_H
        for name in column:
            h = HEAD_H + ROW_H * len(tables[name].columns) + 10
            boxes[name] = (x, y, x + W_CARD, y + h)
            y += h + GAP_Y
        height = max(height, y)
    width = MARGIN * 2 + len(LAYOUT) * W_CARD + (len(LAYOUT) - 1) * GAP_X
    img = Image.new("RGB", (width, height + MARGIN), BG)
    d = ImageDraw.Draw(img)
    d.text((MARGIN, MARGIN - 10), "SmartLight – Lược đồ cơ sở dữ liệu", font=f_title, fill=TEXT)
    d.text((MARGIN, MARGIN + 34), "SQLite (SQLAlchemy) · 9 bảng · sinh tự động từ backend/app/models.py",
           font=f_small, fill=MUTED)  # fmt: skip

    def row_y(table: str, col_name: str) -> int:
        x0, y0, _, _ = boxes[table]
        idx = [c.name for c in tables[table].columns].index(col_name)
        return y0 + HEAD_H + idx * ROW_H + ROW_H // 2

    # relationship lines first (under the cards)
    for name, table in tables.items():
        for col in table.columns:
            for fk in col.foreign_keys:
                target = fk.column.table.name
                sx0, _, sx1, _ = boxes[name]
                tx0, _, tx1, _ = boxes[target]
                sy, ty = row_y(name, col.name), row_y(target, fk.column.name)
                if sx0 > tx1:  # source right of target
                    p0, p3 = (sx0, sy), (tx1, ty)
                    c1, c2 = (sx0 - 70, sy), (tx1 + 70, ty)
                elif sx1 < tx0:
                    p0, p3 = (sx1, sy), (tx0, ty)
                    c1, c2 = (sx1 + 70, sy), (tx0 - 70, ty)
                else:  # same column: loop on the left side
                    p0, p3 = (sx0, sy), (tx0, ty)
                    c1, c2 = (sx0 - 90, sy), (tx0 - 90, ty)
                pts = [bezier(p0, c1, c2, p3, i / 40) for i in range(41)]
                d.line(pts, fill=ACCENT, width=2)
                for px, py in (p0, p3):
                    d.ellipse((px - 5, py - 5, px + 5, py + 5), fill=ACCENT)

    for name, table in tables.items():
        x0, y0, x1, y1 = boxes[name]
        d.rounded_rectangle((x0, y0, x1, y1), radius=10, fill=CARD, outline=BORDER, width=2)
        d.rounded_rectangle((x0, y0, x1, y0 + HEAD_H), radius=10, fill=HEADER, outline=BORDER, width=2)
        d.rectangle((x0 + 2, y0 + HEAD_H - 10, x1 - 2, y0 + HEAD_H), fill=HEADER)
        d.text((x0 + 16, y0 + 11), name, font=f_head, fill=TEXT)
        for i, col in enumerate(table.columns):
            y = y0 + HEAD_H + i * ROW_H
            if i:
                d.line((x0 + 10, y, x1 - 10, y), fill=(42, 42, 42), width=1)
            badge = "PK" if col.primary_key else ("FK" if col.foreign_keys else "")
            if badge:
                color = ACCENT if badge == "PK" else FK_COLOR
                d.rounded_rectangle((x0 + 12, y + 7, x0 + 40, y + 23), radius=4, outline=color, width=2)
                d.text((x0 + 17, y + 8), badge, font=f_badge, fill=color)
            label = col.name + ("" if col.primary_key or not col.nullable else " ?")
            d.text((x0 + 50, y + 5), label, font=f_col, fill=TEXT if badge else (210, 210, 210))
            tn = type_name(col)
            tw = d.textlength(tn, font=f_type)
            d.text((x1 - 16 - tw, y + 7), tn, font=f_type, fill=MUTED)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, optimize=True)


def reference_markdown() -> str:
    lines = [
        "# Cơ sở dữ liệu",
        "",
        "SQLite qua SQLAlchemy 2 (đổi sang Postgres bằng `DATABASE_URL`). Bảng được tạo khi backend khởi động.",
        "Sinh tự động: `python -m backend.scripts.render_erd` (đọc `backend/app/models.py`).",
        "",
        "![Lược đồ cơ sở dữ liệu](assets/erd.png)",
        "",
        "`PK` khoá chính · `FK` khoá ngoại · `?` cho phép NULL.",
        "",
        "## Quan hệ",
        "",
        "| Bảng | Cột | Tham chiếu | Khi xoá bản ghi cha |",
        "|---|---|---|---|",
    ]
    for t in Base.metadata.sorted_tables:
        for c in t.columns:
            for fk in c.foreign_keys:
                action = {"CASCADE": "xoá theo", "SET NULL": "đặt NULL"}.get(fk.ondelete or "", "chặn xoá")
                lines.append(f"| `{t.name}` | `{c.name}` | `{fk.target_fullname}` | {action} |")
    lines += ["", "## Các bảng", ""]
    for t in Base.metadata.sorted_tables:
        lines += [f"### `{t.name}`", "", DESCRIPTIONS.get(t.name, ""), ""]
        lines += ["| Cột | Kiểu | Ràng buộc |", "|---|---|---|"]
        for c in t.columns:
            flags = []
            if c.primary_key:
                flags.append("PK")
            for fk in c.foreign_keys:
                flags.append(f"FK → `{fk.target_fullname}`")
            if c.unique:
                flags.append("unique")
            if c.index:
                flags.append("index")
            if c.nullable and not c.primary_key:
                flags.append("NULL")
            lines.append(f"| `{c.name}` | {type_name(c)} | {', '.join(flags)} |")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    render(ROOT / "docs" / "assets" / "erd.png")
    (ROOT / "docs" / "database.md").write_text(reference_markdown(), encoding="utf-8")
    print("wrote docs/assets/erd.png and docs/database.md")


if __name__ == "__main__":
    main()
