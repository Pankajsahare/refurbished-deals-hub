from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlsplit
import re, hashlib

SPECS = {
    "newjaisa.com": (".product-card", "a.product-full-clickable-link", ".nj-card__price"),
    "renewfyindia.com": (".compact-product-card", "a[href]", ".sale-price"),
    "saudewala.in": (".card-wrapper", ".card__heading a", ".product-price-current"),
    "www.electronicsbazaar.com": (".product-item", ".product-item-link", "[data-price-type=finalPrice] .price"),
}

def parse_catalog(html, host, base):
    card_sel, link_sel, price_sel = SPECS[host]
    soup = BeautifulSoup(html, "html.parser")
    result = {}
    for card in soup.select(card_sel):
        link, price = card.select_one(link_sel), card.select_one(price_sel)
        if not link or not price:
            continue
        url = urljoin(base, link.get("href", ""))
        if urlsplit(url).scheme != "https" or urlsplit(url).hostname != host:
            continue
        name = link.get_text(" ", strip=True) if host != "renewfyindia.com" else ""
        if host == "newjaisa.com":
            name = link.get("aria-label", "").removeprefix("View ")
        if host == "renewfyindia.com":
            title = card.select_one(".product-name")
            name = title.get_text(" ", strip=True) if title else ""
        raw = price.get("data-price") or price.get_text(" ", strip=True)
        m = re.search(r"₹\s*([\d,]+(?:\.\d{1,2})?)", raw)
        if not m or not name:
            continue
        amount = float(m.group(1).replace(",", ""))
        if not 0 < amount < 10000000:
            continue
        key = hashlib.sha256(url.encode()).hexdigest()[:24]
        result[key] = {"id": key, "store":host, "name":name, "price":amount, "currency":"INR", "url":url, "available":None, "price_type":"listed", "brand":name.split()[0]}
    if not result:
        raise ValueError("No matching product cards")
    return list(result.values())
