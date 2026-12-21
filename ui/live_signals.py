"""Real-time market signals for the Market Signals tab.

Truly live (fetched over HTTP at page load, cached 15 min):
- USD/PKR      : open.er-api.com (ExchangeRate-API free endpoint, daily update)
- Petrol/Diesel: ograprices.com OGRA-notified prices (effective date parsed)

Calendar (published yearly, computed for today):
- Next Pakistan public holiday from the official 2026 list.

NOT live (labelled honestly in the UI):
- Competitor fares: no free live fare API exists; values are the last
  simulated snapshot and can be edited manually in the dashboard.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timezone, timedelta

import requests

PKT = timezone(timedelta(hours=5), name="PKT")
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}

FX_URL = "https://open.er-api.com/v6/latest/USD"
PETROL_URL = "https://ograprices.com/today-petrol-price/"
DIESEL_URL = "https://ograprices.com/today-diesel-price/"

HOLIDAYS_2026 = [
    (date(2026, 2, 5), "Kashmir Day"), (date(2026, 3, 21), "Eid-ul-Fitr Day 1"),
    (date(2026, 3, 22), "Eid-ul-Fitr Day 2"), (date(2026, 3, 23), "Eid-ul-Fitr Day 3 / Pakistan Day"),
    (date(2026, 5, 1), "Labour Day"), (date(2026, 5, 27), "Eid-ul-Azha Day 1"),
    (date(2026, 5, 28), "Eid-ul-Azha Day 2 / Youm-e-Takbeer"), (date(2026, 5, 29), "Eid-ul-Azha Day 3"),
    (date(2026, 6, 25), "Ashura (9th Muharram)"), (date(2026, 6, 26), "Ashura (10th Muharram)"),
    (date(2026, 8, 14), "Independence Day"), (date(2026, 8, 25), "Eid Milad-un-Nabi"),
    (date(2026, 9, 6), "Defence Day"), (date(2026, 11, 9), "Allama Iqbal Day"),
    (date(2026, 12, 25), "Quaid-e-Azam Day / Christmas"),
]


def now_pkt() -> str:
    return datetime.now(PKT).strftime("%d %b %Y, %I:%M %p PKT")


def fetch_fx() -> dict:
    r = requests.get(FX_URL, timeout=15, headers=HEADERS)
    r.raise_for_status()
    d = r.json()
    if d.get("result") != "success":
        raise ValueError("FX API did not return success")
    return {
        "signal": "USD → PKR", "value": round(float(d["rates"]["PKR"]), 4),
        "unit": "PKR per USD", "source": "open.er-api.com (ExchangeRate-API)",
        "source_date": d.get("time_last_update_utc", ""), "status": "LIVE",
    }


def _fuel_price(url: str) -> tuple[float, str]:
    r = requests.get(url, timeout=15, headers=HEADERS)
    r.raise_for_status()
    html = r.text
    m = re.search(r'data-target="([\d.]+)"', html)
    if not m:
        m = re.search(r"Rs\.?\s*([\d,]+\.?\d*)\s*per litre", html, re.I)
    if not m:
        raise ValueError(f"No price found at {url} (site structure changed)")
    price = float(m.group(1).replace(",", ""))
    if not 150 <= price <= 600:
        raise ValueError(f"Rejected implausible fuel price {price}")
    eff = ""
    em = re.search(r"[Ee]ffective\s+(\d{1,2}\s+\w+\s+\d{4})", re.sub("<[^>]+>", " ", html))
    if em:
        eff = em.group(1)
    return price, eff


def fetch_fuel() -> list[dict]:
    petrol, eff_p = _fuel_price(PETROL_URL)
    diesel, eff_d = _fuel_price(DIESEL_URL)
    return [
        {"signal": "Petrol price", "value": petrol, "unit": "PKR / litre",
         "source": "ograprices.com (OGRA-notified)", "source_date": f"Effective {eff_p}" if eff_p else "",
         "status": "LIVE"},
        {"signal": "Diesel (HSD) price", "value": diesel, "unit": "PKR / litre",
         "source": "ograprices.com (OGRA-notified)", "source_date": f"Effective {eff_d}" if eff_d else "",
         "status": "LIVE"},
    ]


def next_holiday(today: date | None = None) -> dict:
    today = today or datetime.now(PKT).date()
    upcoming = [(d, n) for d, n in HOLIDAYS_2026 if d >= today]
    if upcoming:
        d, n = upcoming[0]
        return {"signal": "Next public holiday", "value": n, "unit": d.isoformat(),
                "source": "Pakistan Cabinet Division 2026 calendar",
                "source_date": f"in {(d - today).days} day(s)", "status": "CALENDAR"}
    return {"signal": "Next public holiday", "value": "2027 calendar not loaded yet",
            "unit": "", "source": "Pakistan Cabinet Division", "source_date": "", "status": "CALENDAR"}


def fetch_live_signals() -> dict:
    """Returns {rows, fetched_at, errors}. Never raises: failures are
    reported per-signal so the UI can show a stale warning instead of
    silently presenting old numbers as live."""
    rows, errors = [], []
    for label, fn in [("USD/PKR", lambda: [fetch_fx()]), ("Fuel prices", fetch_fuel)]:
        try:
            rows.extend(fn())
        except Exception as e:
            errors.append(f"{label}: {e}")
    rows.append(next_holiday())
    return {"rows": rows, "fetched_at": now_pkt(), "errors": errors}
