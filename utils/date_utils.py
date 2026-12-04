from datetime import datetime, timedelta


def parse_date_range(mode, value):
    """Ubah mode+value filter jadi rentang [start, end) datetime, portable di SQLite & MySQL
    (tidak pakai fungsi tanggal khas satu DB, cuma perbandingan datetime biasa)."""
    if mode == "date":
        d = datetime.strptime(value, "%Y-%m-%d")
        start = d.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)
    elif mode == "month":
        y_str, m_str = value.split("-")
        y, m = int(y_str), int(m_str)
        start = datetime(y, m, 1)
        end = datetime(y + 1, 1, 1) if m == 12 else datetime(y, m + 1, 1)
    elif mode == "year":
        y = int(value)
        start = datetime(y, 1, 1)
        end = datetime(y + 1, 1, 1)
    else:
        raise ValueError("mode filter tidak dikenal")
    return start, end
