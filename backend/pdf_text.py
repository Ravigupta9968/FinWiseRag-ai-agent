def is_two_column(page):
    """Two columns if almost no word crosses the middle of the page."""
    words = page.extract_words()
    if len(words) < 50:
        return False
    mid = page.width / 2
    crossing = sum(w["x0"] < mid < w["x1"] for w in words)
    return crossing / len(words) < 0.02


def extract_page_text(page):
    """Read the left column fully before the right one."""
    if not is_two_column(page):
        return page.extract_text() or ""
    mid = page.width / 2
    boxes = [(0, 0, mid, page.height), (mid, 0, page.width, page.height)]
    return "\n".join(page.crop(box).extract_text() or "" for box in boxes)