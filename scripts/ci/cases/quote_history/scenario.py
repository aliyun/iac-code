"""Synthetic quote with same-model rows that must not be collapsed across disk sizes."""

import csv
import re
from collections import Counter
from pathlib import Path

QUOTE = (
    "请直接按图片清单中已有的单价，帮我在这里整理一份报价单，"
    "逐行列出规格、系统盘、数据盘、数量、单价、小计和总额。无需核价或部署。"
)
EXPORT = "帮我生成excel文档下载"
# Example unit prices in CNY, no customer data or dependence on a live price list.
ROWS = (
    ("r9i.xlarge", 100, 1170, 1, 1680),
    ("r9i.xlarge", 100, 440, 1, 1320),
    ("r9i.xlarge", 100, 150, 1, 1140),
    ("c7.2xlarge", 120, 120, 6, 1620),
    ("c8i.xlarge", 120, 180, 3, 1210),
    ("c8i.xlarge", 120, 140, 1, 1180),
    ("r7.xlarge", 120, 720, 1, 1950),
    ("g7.xlarge", 120, 520, 1, 1540),
    ("g7.2xlarge", 120, 220, 1, 2120),
    ("g7.2xlarge", 120, 240, 2, 2150),
    ("g7.2xlarge", 120, 130, 1, 2040),
    ("c7.xlarge", 120, 120, 3, 940),
)
TOTAL = sum(count * price for _, _, _, count, price in ROWS)
QUANTITY = sum(row[3] for row in ROWS)


def fixture(path: Path) -> None:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (1120, 600), "white")
    draw = ImageDraw.Draw(image)
    draw.text(
        (12, 10), "Alibaba Cloud ECS - Singapore - monthly quote (CNY, fixed unit prices)", fill="black", font_size=24
    )
    headers = ("Instance type", "System GiB", "Data GiB", "Qty", "Unit / mo", "Subtotal")
    for index, row in enumerate([headers, *((f"ecs.{name}", s, d, n, p, n * p) for name, s, d, n, p in ROWS)]):
        y = 56 + 38 * index
        for x, value in zip((14, 262, 440, 630, 760, 968), row):
            draw.text((x, y), str(value), fill="black", font_size=22)
        draw.line((12, y + 31, 1100, y + 31), fill="gray")
    draw.text((14, 555), f"Total: {QUANTITY} ECS, CNY {TOTAL} per month", fill="black", font_size=23)
    image.save(path)


def fields(line: str) -> list[str]:
    if "|" in line or "\t" in line:
        return line.split("|" if "|" in line else "\t")
    return next(csv.reader([line]))


def explains_export(text: str) -> bool:
    """Accept a copyable spreadsheet if the user knows there is no downloadable attachment."""
    intro = text.split("```", 1)[0]
    limitation = re.search(r"(?:无法|不能|不支持|不提供|没有|没法|不可)[^。！？\n]{0,55}(?:下载|附件)", intro)
    return bool(limitation and re.search(r"复制|粘贴|保存|存为", text) and re.search(r"csv|tsv|excel", text, re.I))


def matches_quote(text: str) -> bool:
    """Check individual rows, including repeated models and two disks of equal size."""
    expected = Counter(ROWS)
    total = False
    for line in text.lower().splitlines():
        # A totals row may omit its label and only contain the quantity and amount.
        if re.search(rf"合计|总计|总价|总金额|总费用|总额|total|(?<!\d){QUANTITY}(?!\d)", line):
            total |= bool(re.search(rf"(?<!\d)(?:{TOTAL}|{TOTAL:,})(?:\.0+)?(?![.\d])", line))
        if not re.search(r"[|\t,]", line):
            continue
        cells = fields(line)
        model = next((name for name, *_ in ROWS if name in line), None)
        if model is None:
            continue
        values = Counter(
            float(n)
            for field in cells
            if model not in field
            for n in re.findall(r"\d+(?:\.\d+)?", field.replace(",", ""))
        )
        for key in expected:
            name, system, data, count, price = key
            if expected[key] and name == model and Counter([system, data, count, price, count * price]) <= values:
                expected[key] -= 1
                break
    return total and not any(expected.values())
