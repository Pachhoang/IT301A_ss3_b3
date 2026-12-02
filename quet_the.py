"""Nghiệp vụ nhật ký quẹt thẻ ra vào tòa nhà văn phòng Viettel Tower.

Mỗi lượt quẹt là một list: [mã thẻ, giờ quẹt tính bằng phút từ 00:00]. Nhật ký xếp theo thời gian, cũ trước mới sau.
"""
import re
import timeit

SAMPLE_LOGS = [
    ["VT1024", 470], ["VT2048", 475], ["VT1024", 485], ["VT3001", 490],
    ["VT2048", 520], ["VT1024", 720], ["VT3001", 725], ["VT4096", 810],
]

_TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
_CARD_PATTERN = re.compile(r"^VT\d{4}$")


def make_logs():
    """Có sẵn. Trả về bản sao nhật ký mẫu."""
    return [log[:] for log in SAMPLE_LOGS]


def make_big_logs(n):
    """Có sẵn. Nhật ký giả lập n lượt (xếp theo thời gian) dùng để đo hiệu năng."""
    return [[f"VT{1000 + k % 500}", k * 1440 // n] for k in range(n)]


def to_text(minute):
    """Có sẵn. 485 -> "08:05"."""
    return f"{minute // 60:02d}:{minute % 60:02d}"


def parse_time(text):
    """Đổi "HH:MM" thành số phút từ 00:00. Sai dạng hoặc ngoài 00:00-23:59 báo
    ValueError("Giờ quẹt phải có dạng HH:MM từ 00:00 đến 23:59")."""
    if not isinstance(text, str):
        raise ValueError("Giờ quẹt phải có dạng HH:MM từ 00:00 đến 23:59")

    cleaned = text.strip()
    match = _TIME_PATTERN.fullmatch(cleaned)
    if not match:
        raise ValueError("Giờ quẹt phải có dạng HH:MM từ 00:00 đến 23:59")

    hours = int(match.group(1))
    minutes = int(match.group(2))
    return hours * 60 + minutes


def latest(logs, k):
    """List k lượt gần nhất, mới nhất trước (ít hơn k thì trả tất cả); không làm đổi logs."""
    if k <= 0 or not logs:
        return []
    # Lấy tối đa k phần tử cuối rồi đảo ngược để đưa lượt mới nhất lên đầu.
    return [entry[:] for entry in reversed(logs[-k:])]


def add_swipe(logs, card, time_text):
    """Ghi lượt quẹt vào cuối nhật ký, trả về lượt mới. Lỗi (nhật ký giữ nguyên):
    "Mã thẻ phải gồm VT và 4 chữ số", thông báo của parse_time,
    "Giờ quẹt không được sớm hơn lượt trước (<HH:MM>)"."""
    normalized_card = card.strip().upper() if isinstance(card, str) else ""
    if not _CARD_PATTERN.fullmatch(normalized_card):
        raise ValueError("Mã thẻ phải gồm VT và 4 chữ số")

    minute = parse_time(time_text)

    if logs:
        last_minute = logs[-1][1]
        if minute < last_minute:
            raise ValueError(
                f"Giờ quẹt không được sớm hơn lượt trước ({to_text(last_minute)})"
            )

    new_entry = [normalized_card, minute]
    logs.append(new_entry)
    return new_entry


def count_card(logs, card):
    """Số lượt quẹt của một thẻ (không phân biệt hoa thường)."""
    target = card.strip().upper() if isinstance(card, str) else ""
    total = 0
    for entry in logs:
        if entry[0].upper() == target:
            total += 1
    return total


def busiest_hour(logs):
    """(giờ đông nhất 0-23, số lượt trong giờ đó); bằng nhau lấy giờ sớm hơn; nhật ký rỗng trả (None, 0).
    Dùng một list 24 bộ đếm: bộ nhớ phụ không tăng theo số lượt."""
    if not logs:
        return (None, 0)

    hour_counts = [0] * 24
    for _, minute in logs:
        hour_counts[minute // 60] += 1

    best_hour = 0
    best_count = hour_counts[0]
    for hour in range(1, 24):
        # Dùng '>'strictly để khi bằng nhau giữ giờ sớm hơn.
        if hour_counts[hour] > best_count:
            best_hour = hour
            best_count = hour_counts[hour]

    return (best_hour, best_count)


def benchmark(sizes, number=10):
    """Đo bằng timeit trên make_big_logs(n) với từng n trong sizes. Trả về list bộ
    (n, ms một lần count_card(logs, "VT1000"), ms một lần busiest_hour(logs))."""
    results = []
    for n in sizes:
        logs = make_big_logs(n)
        scope = {"count_card": count_card, "busiest_hour": busiest_hour, "logs": logs}

        count_secs = timeit.timeit(
            stmt='count_card(logs, "VT1000")',
            globals=scope,
            number=number,
        )
        busiest_secs = timeit.timeit(
            stmt="busiest_hour(logs)",
            globals=scope,
            number=number,
        )

        count_ms = (count_secs / number) * 1000.0
        busiest_ms = (busiest_secs / number) * 1000.0
        results.append((n, count_ms, busiest_ms))

    return results