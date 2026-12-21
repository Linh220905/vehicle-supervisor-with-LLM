"""Seed 10 real signalized intersections in Da Nang (coordinates from OpenStreetMap Nominatim).

Run from repo root:
    python -m backend.scripts.seed_danang_locations
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.config import Settings, load_dotenv
from backend.app.db import make_session_factory
from backend.app.models import Location

# Coordinates verified via OpenStreetMap Nominatim API (2026-12-21).
DANANG_INTERSECTIONS: list[dict] = [
    {
        "name": "Cầu Rồng (Bạch Đằng – Nguyễn Văn Linh)",
        "address": "Phường Hải Châu, TP. Đà Nẵng",
        "latitude": 16.061168,
        "longitude": 108.227897,
        "scenario": "4way",
    },
    {
        "name": "Nguyễn Văn Linh – Hoàng Diệu",
        "address": "Phường Hải Châu, TP. Đà Nẵng",
        "latitude": 16.060316,
        "longitude": 108.214332,
        "scenario": "4way",
    },
    {
        "name": "Nguyễn Văn Linh – Phan Châu Trinh",
        "address": "Phường Hải Châu, TP. Đà Nẵng",
        "latitude": 16.057249,
        "longitude": 108.219059,
        "scenario": "4way",
    },
    {
        "name": "Điện Biên Phủ – Nguyễn Tri Phương",
        "address": "Quận Thanh Khê, TP. Đà Nẵng",
        "latitude": 16.067846,
        "longitude": 108.199086,
        "scenario": "4way",
    },
    {
        "name": "Lê Duẩn – Ngô Gia Tự",
        "address": "Phường Hải Châu, TP. Đà Nẵng",
        "latitude": 16.071570,
        "longitude": 108.221939,
        "scenario": "4way",
    },
    {
        "name": "Cầu Sông Hàn (Trần Phú – Lê Duẩn)",
        "address": "Phường Hải Châu / An Hải, TP. Đà Nẵng",
        "latitude": 16.072360,
        "longitude": 108.228411,
        "scenario": "4way",
    },
    {
        "name": "2 Tháng 9 – Phan Đăng Lưu",
        "address": "Phường Hòa Cường, TP. Đà Nẵng",
        "latitude": 16.036924,
        "longitude": 108.217727,
        "scenario": "4way",
    },
    {
        "name": "Ngô Quyền – Võ Văn Kiệt",
        "address": "Phường An Hải, Sơn Trà, TP. Đà Nẵng",
        "latitude": 16.063534,
        "longitude": 108.243598,
        "scenario": "4way",
    },
    {
        "name": "Ngô Quyền – Phạm Văn Đồng",
        "address": "Phường An Hải, Sơn Trà, TP. Đà Nẵng",
        "latitude": 16.072306,
        "longitude": 108.232994,
        "scenario": "4way",
    },
    {
        "name": "Tôn Đức Thắng – Hoàng Thị Loan",
        "address": "Hòa Khánh, Liên Chiểu, TP. Đà Nẵng",
        "latitude": 16.069641,
        "longitude": 108.167264,
        "scenario": "3way",
    },
]


def seed_danang_locations(db: Session) -> int:
    """Insert missing Da Nang intersections idempotently (by name). Returns count inserted."""
    existing = set(db.scalars(select(Location.name)))
    added = 0
    for item in DANANG_INTERSECTIONS:
        if item["name"] in existing:
            continue
        db.add(Location(**item))
        added += 1
    if added:
        db.commit()
    return added


def main() -> None:
    load_dotenv()
    settings = Settings()
    session_factory = make_session_factory(settings.database_url)
    with session_factory() as db:
        added = seed_danang_locations(db)
    print(f"Seeded {added} Da Nang intersections into {settings.database_url}")


if __name__ == "__main__":
    main()
