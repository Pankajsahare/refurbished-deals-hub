#!/usr/bin/env python3
"""
SW Electronics Deals Hub - Deal Fetcher
Fetches refurbished electronics from multiple Indian stores.
Sources: NewJaisa, Saudewala, Renewfy India, Electronics Bazaar
"""

import json
import os
import sys
import time
import hashlib
import re
import traceback
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from html.parser import HTMLParser

# Configuration
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
SOURCES_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sources.json')
DEALS_FILE = os.path.join(DATA_DIR, 'deals.json')
HISTORY_FILE = os.path.join(DATA_DIR, 'history.json')
STATUS_FILE = os.path.join(DATA_DIR, 'status.json')

REQUEST_TIMEOUT = 30
RATE_LIMIT_DELAY = 2  # seconds between requests
USER_AGENT = 'SWDealsHub/1.0 (Personal price comparison tool; contact: advisor4u.in)'


def ensure_dirs():
    """Ensure data directory exists."""
    os.makedirs(DATA_DIR, exist_ok=True)


def make_request(url, headers=None):
    """Make HTTP request with proper headers and error handling."""
    default_headers = {
        'User-Agent': USER_AGENT,
        'Accept': 'text/html,application/json,*/*',
        'Accept-Language': 'en-IN,en;q=0.9',
    }
    if headers:
        default_headers.update(headers)

    req = Request(url, headers=default_headers)
    try:
        with urlopen(req, timeout=REQUEST_TIMEOUT) as response:
            return response.read().decode('utf-8', errors='replace')
    except HTTPError as e:
        print(f"  HTTP Error {e.code}: {e.reason}")
        return None
    except URLError as e:
        print(f"  URL Error: {e.reason}")
        return None
    except Exception as e:
        print(f"  Request error: {e}")
        return None


def generate_id(source, product_id):
    """Generate unique deal ID."""
    raw = f"{source}:{product_id}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]


def parse_price(price_str):
    """Parse price string to integer."""
    if not price_str:
        return 0
    # Remove currency symbols, commas, spaces
    cleaned = re.sub(r'[₹$,\s]', '', str(price_str))
    try:
        return int(float(cleaned))
    except (ValueError, TypeError):
        return 0


def extract_processor_info(title):
    """Extract processor brand, type and generation from product title."""
    title_lower = title.lower()

    processor = "Unknown"
    gen = "Unknown"

    # Intel processors
    intel_patterns = [
        (r'core\s*i9[\s-]*(\d+)(?:st|nd|rd|th)?\s*gen', 'Intel Core i9'),
        (r'core\s*i7[\s-]*(\d+)(?:st|nd|rd|th)?\s*gen', 'Intel Core i7'),
        (r'core\s*i5[\s-]*(\d+)(?:st|nd|rd|th)?\s*gen', 'Intel Core i5'),
        (r'core\s*i3[\s-]*(\d+)(?:st|nd|rd|th)?\s*gen', 'Intel Core i3'),
        (r'i9[\s-]*(\d+)th\s*gen', 'Intel Core i9'),
        (r'i7[\s-]*(\d+)th\s*gen', 'Intel Core i7'),
        (r'i5[\s-]*(\d+)th\s*gen', 'Intel Core i5'),
        (r'i3[\s-]*(\d+)th\s*gen', 'Intel Core i3'),
        (r'i7[\s-]*(\d+)', 'Intel Core i7'),
        (r'i5[\s-]*(\d+)', 'Intel Core i5'),
        (r'i3[\s-]*(\d+)', 'Intel Core i3'),
    ]

    for pattern, proc_name in intel_patterns:
        match = re.search(pattern, title_lower)
        if match:
            processor = proc_name
            gen_num = match.group(1)
            gen = f"{gen_num}th Gen"
            break

    # AMD processors
    amd_patterns = [
        (r'ryzen\s*9\s*(\d+)?', 'AMD Ryzen 9'),
        (r'ryzen\s*7\s*(\d+)?', 'AMD Ryzen 7'),
        (r'ryzen\s*5\s*(?:pro\s*)?(\d+)?', 'AMD Ryzen 5'),
        (r'ryzen\s*3\s*(\d+)?', 'AMD Ryzen 3'),
    ]

    for pattern, proc_name in amd_patterns:
        match = re.search(pattern, title_lower)
        if match:
            processor = proc_name
            if match.group(1):
                series = match.group(1)
                if series.startswith('5'):
                    gen = "5000 Series"
                elif series.startswith('4'):
                    gen = "4000 Series"
                elif series.startswith('3'):
                    gen = "3000 Series"
                else:
                    gen = f"{series} Series"
            else:
                gen = "AMD"
            break

    return processor, gen


def extract_ram(title):
    """Extract RAM in GB from title."""
    match = re.search(r'(\d+)\s*gb\s*ram', title.lower())
    if match:
        return int(match.group(1))
    match = re.search(r'(\d+)\s*gb(?!.*ssd)', title.lower())
    if match:
        return int(match.group(1))
    return 0


def extract_storage(title):
    """Extract storage in GB from title."""
    # Check for TB
    match = re.search(r'(\d+)\s*tb', title.lower())
    if match:
        return int(match.group(1)) * 1024

    # Check for GB SSD/HDD
    match = re.search(r'(\d+)\s*gb\s*(?:ssd|hdd|storage)', title.lower())
    if match:
        return int(match.group(1))

    match = re.search(r'(\d+)gb', title.lower())
    if match:
        val = int(match.group(1))
        if val >= 128:  # Likely storage, not RAM
            return val
    return 0


def extract_storage_type(title):
    """Extract storage type (SSD/HDD)."""
    title_lower = title.lower()
    if 'ssd' in title_lower or 'nvme' in title_lower:
        return 'SSD'
    if 'hdd' in title_lower:
        return 'HDD'
    return 'SSD'  # Default for refurbished


def extract_brand(title):
    """Extract brand from title."""
    brands = ['Lenovo', 'Dell', 'HP', 'Apple', 'Asus', 'Acer', 'Microsoft']
    for brand in brands:
        if brand.lower() in title.lower():
            return brand
    return 'Other'


def extract_category(title, product_type=''):
    """Extract category from title or type."""
    title_lower = title.lower()
    if 'desktop' in title_lower or product_type.lower() == 'desktop':
        return 'Desktop'
    if 'laptop' in title_lower or product_type.lower() == 'laptop':
        return 'Laptop'
    if 'mini' in title_lower and 'pc' in title_lower:
        return 'Mini PC'
    if 'workstation' in title_lower:
        return 'Workstation'
    return 'Laptop'  # Default


def extract_display(title):
    """Extract display size from title."""
    match = re.search(r'(\d+\.?\d*)["\s]*(?:inch|")', title.lower())
    if match:
        return f'{match.group(1)}"'
    match = re.search(r'(\d+\.?\d*)\s*inch', title.lower())
    if match:
        return f'{match.group(1)}"'
    return 'N/A'


def extract_os(title):
    """Extract operating system from title."""
    title_lower = title.lower()
    if 'windows 11' in title_lower:
        return 'Windows 11'
    if 'windows 10' in title_lower:
        return 'Windows 10'
    if 'chrome' in title_lower:
        return 'Chrome OS'
    if 'macos' in title_lower or 'mac' in title_lower:
        return 'macOS'
    return 'Windows'


def extract_warranty(title, body=''):
    """Extract warranty info."""
    combined = (title + ' ' + body).lower()
    if '2 year' in combined or '2-year' in combined:
        return '2 Years'
    if '1 year' in combined or '1-year' in combined:
        return '1 Year'
    if '6 month' in combined or '6-month' in combined:
        return '6 Months'
    if '3 month' in combined or '3-month' in combined:
        return '3 Months'
    return '6 Months'  # Default for refurbished


def calculate_deal_score(price, ram, storage, processor_gen, condition, warranty):
    """Calculate a value-for-money deal score (0-100)."""
    score = 50  # Base score

    # Price factor (lower is better)
    if price < 15000:
        score += 15
    elif price < 25000:
        score += 10
    elif price < 35000:
        score += 5
    elif price > 60000:
        score -= 10

    # RAM factor
    if ram >= 32:
        score += 15
    elif ram >= 16:
        score += 10
    elif ram >= 8:
        score += 5

    # Storage factor
    if storage >= 512:
        score += 10
    elif storage >= 256:
        score += 5

    # Processor generation factor
    gen_match = re.search(r'(\d+)', str(processor_gen))
    if gen_match:
        gen_num = int(gen_match.group(1))
        if gen_num >= 12:
            score += 15
        elif gen_num >= 10:
            score += 10
        elif gen_num >= 8:
            score += 5

    # Warranty factor
    if '1 year' in warranty.lower() or '2 year' in warranty.lower():
        score += 5

    # Condition factor
    if 'open box' in condition.lower():
        score += 3

    return min(100, max(0, score))


# ============================================================
# SOURCE ADAPTERS
# ============================================================

def fetch_newjaisa():
    """Fetch products from NewJaisa (Shopify store)."""
    print("\n[NewJaisa] Fetching products...")
    deals = []

    # Shopify public product JSON endpoint
    page = 1
    while True:
        url = f"https://newjaisa.com/products.json?page={page}&limit=250"
        print(f"  Fetching page {page}...")
        response = make_request(url)

        if not response:
            break

        try:
            data = json.loads(response)
        except json.JSONDecodeError:
            print("  Error parsing JSON response")
            break

        products = data.get('products', [])
        if not products:
            break

        for product in products:
            title = product.get('title', '')
            handle = product.get('handle', '')
            vendor = product.get('vendor', '')
            product_type = product.get('product_type', '')

            # Get cheapest available variant
            variants = product.get('variants', [])
            available_variants = [v for v in variants if v.get('available', False)]

            if not available_variants:
                available_variants = variants

            if not available_variants:
                continue

            # Get lowest price variant
            cheapest = min(available_variants, key=lambda v: float(v.get('price', '999999')))
            price = parse_price(cheapest.get('price', '0'))

            # Extract variant specs from option titles
            ram = extract_ram(cheapest.get('title', '') + ' ' + title)
            storage = extract_storage(cheapest.get('title', '') + ' ' + title)
            warranty = extract_warranty(cheapest.get('title', '') + ' ' + title)

            if ram == 0:
                ram = extract_ram(title)
            if storage == 0:
                storage = extract_storage(title)

            # Get image
            images = product.get('images', [])
            image_url = images[0].get('src', '') if images else ''

            processor, gen = extract_processor_info(title)
            brand = vendor if vendor else extract_brand(title)
            category = extract_category(title, product_type)
            storage_type = extract_storage_type(title)
            display = extract_display(title)
            os_name = extract_os(title)

            deal_score = calculate_deal_score(price, ram, storage, gen, category, warranty)

            deal = {
                'id': generate_id('newjaisa', product.get('id', handle)),
                'name': title,
                'brand': brand,
                'model': title.split('|')[1].strip() if '|' in title else title,
                'processor': processor,
                'processorGen': gen,
                'ram': ram if ram > 0 else 8,
                'storage': storage if storage > 0 else 256,
                'storageType': storage_type,
                'price': price,
                'originalPrice': None,
                'currency': 'INR',
                'url': f"https://newjaisa.com/products/{handle}",
                'image': image_url,
                'source': 'NewJaisa',
                'sourceUrl': 'https://newjaisa.com',
                'category': category,
                'condition': 'Refurbished',
                'warranty': warranty,
                'inStock': cheapest.get('available', True),
                'display': display,
                'os': os_name,
                'grade': 'A',
                'dealScore': deal_score,
                'discountPercent': 0,
                'fetchedAt': datetime.now(timezone.utc).isoformat(),
                'priceHistory': []
            }
            deals.append(deal)

        # Check if there are more pages
        if len(products) < 250:
            break
        page += 1
        time.sleep(RATE_LIMIT_DELAY)

    print(f"  Found {len(deals)} products from NewJaisa")
    return deals


def fetch_saudewala():
    """Fetch products from Saudewala (Shopify store)."""
    print("\n[Saudewala] Fetching products...")
    deals = []

    page = 1
    while True:
        url = f"https://saudewala.in/products.json?page={page}&limit=250"
        print(f"  Fetching page {page}...")
        response = make_request(url)

        if not response:
            break

        try:
            data = json.loads(response)
        except json.JSONDecodeError:
            print("  Error parsing JSON response")
            break

        products = data.get('products', [])
        if not products:
            break

        for product in products:
            title = product.get('title', '')
            handle = product.get('handle', '')
            body_html = product.get('body_html', '')

            # Get cheapest available variant
            variants = product.get('variants', [])
            available_variants = [v for v in variants if v.get('available', False)]

            if not available_variants:
                available_variants = variants

            if not available_variants:
                continue

            cheapest = min(available_variants, key=lambda v: float(v.get('price', '999999')))
            price = parse_price(cheapest.get('price', '0'))
            compare_price = parse_price(cheapest.get('compare_at_price', '0'))

            # Extract specs
            ram = extract_ram(cheapest.get('title', '') + ' ' + title)
            storage = extract_storage(cheapest.get('title', '') + ' ' + title)

            if ram == 0:
                ram = extract_ram(title)
            if storage == 0:
                storage = extract_storage(title)

            warranty = extract_warranty(title, body_html)

            # Get image
            images = product.get('images', [])
            image_url = images[0].get('src', '') if images else ''

            processor, gen = extract_processor_info(title)
            brand = extract_brand(title)
            category = extract_category(title)
            storage_type = extract_storage_type(title)
            display = extract_display(title)
            os_name = extract_os(title)

            discount = 0
            if compare_price > 0 and compare_price > price:
                discount = round((1 - price / compare_price) * 100)

            deal_score = calculate_deal_score(price, ram, storage, gen, category, warranty)

            deal = {
                'id': generate_id('saudewala', product.get('id', handle)),
                'name': title,
                'brand': brand,
                'model': title.split('|')[0].strip() if '|' in title else title.split('Intel')[0].strip() if 'Intel' in title else title,
                'processor': processor,
                'processorGen': gen,
                'ram': ram if ram > 0 else 8,
                'storage': storage if storage > 0 else 256,
                'storageType': storage_type,
                'price': price,
                'originalPrice': compare_price if compare_price > price else None,
                'currency': 'INR',
                'url': f"https://saudewala.in/products/{handle}",
                'image': image_url,
                'source': 'Saudewala',
                'sourceUrl': 'https://saudewala.in',
                'category': category,
                'condition': 'Refurbished',
                'warranty': warranty,
                'inStock': cheapest.get('available', True),
                'display': display,
                'os': os_name,
                'grade': 'B+',
                'dealScore': deal_score,
                'discountPercent': discount,
                'fetchedAt': datetime.now(timezone.utc).isoformat(),
                'priceHistory': []
            }
            deals.append(deal)

        if len(products) < 250:
            break
        page += 1
        time.sleep(RATE_LIMIT_DELAY)

    print(f"  Found {len(deals)} products from Saudewala")
    return deals


class RenewfyHTMLParser(HTMLParser):
    """Parse Renewfy India product listing page."""

    def __init__(self):
        super().__init__()
        self.products = []
        self.current_product = {}
        self.in_link = False
        self.in_bold = False
        self.current_text = ''
        self.capture_text = False
        self.link_href = ''
        self.img_src = ''
        self.price_text = ''
        self.in_price = False
        self.in_old_price = False
        self.old_price_text = ''

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)

        if tag == 'a' and 'href' in attrs_dict and '/products/' in attrs_dict.get('href', ''):
            self.in_link = True
            self.link_href = attrs_dict['href']
            self.current_text = ''

        if tag == 'strong' and self.in_link:
            self.in_bold = True

        if tag == 'img' and self.in_link:
            self.img_src = attrs_dict.get('src', '')

        if tag == 'del' or (tag == 'span' and 'text-decoration' in attrs_dict.get('style', '')):
            self.in_old_price = True
            self.old_price_text = ''

    def handle_endtag(self, tag):
        if tag == 'strong' and self.in_bold:
            self.in_bold = False

        if tag == 'a' and self.in_link:
            self.in_link = False
            if self.current_text.strip():
                self.current_product['name'] = self.current_text.strip()
                self.current_product['url'] = self.link_href
                if self.img_src:
                    self.current_product['image'] = self.img_src

        if tag == 'del':
            self.in_old_price = False

    def handle_data(self, data):
        if self.in_link:
            self.current_text += data
        if self.in_old_price:
            self.old_price_text += data


def fetch_renewfy():
    """Fetch products from Renewfy India (custom website)."""
    print("\n[Renewfy India] Fetching products...")
    deals = []

    # Try multiple collection pages
    collections = ['windows', 'shop']

    for collection in collections:
        url = f"https://renewfyindia.com/collection/{collection}"
        print(f"  Fetching {url}...")
        response = make_request(url)

        if not response:
            continue

        # Parse product links and info from HTML
        # Pattern: [![IMAGE](img)](url) **NAME** PRICE OLD_PRICE
        product_pattern = re.compile(
            r'\[!\[([^\]]*)\]\(([^)]+)\)\]\(([^)]+)\)\s*\n?\s*\\?\*?\*?([^*\\]+)\\?\*?\*?\s*\\?\n?\s*(?:\d+%?\s*OFF)?\s*\\?\n?\s*₹([\d,]+)\s*~~₹([\d,]+)~~',
            re.MULTILINE
        )

        # Alternative simpler pattern
        simple_pattern = re.compile(
            r'\]\((/products/[^)]+)\).*?\*\*([^*]+)\*\*.*?₹([\d,]+).*?~~₹([\d,]+)~~',
            re.MULTILINE | re.DOTALL
        )

        matches = simple_pattern.findall(response)

        seen_urls = set()
        for match in matches:
            product_path = match[0]
            name = match[1].replace('\\', '').strip()
            price = parse_price(match[2])
            old_price = parse_price(match[3])

            if product_path in seen_urls:
                continue
            seen_urls.add(product_path)

            if not name or price == 0:
                continue

            full_url = f"https://renewfyindia.com{product_path}"

            processor, gen = extract_processor_info(name)
            ram = extract_ram(name)
            storage = extract_storage(name)
            brand = extract_brand(name)
            category = extract_category(name)
            storage_type = extract_storage_type(name)
            display = extract_display(name)
            os_name = extract_os(name)
            warranty = extract_warranty(name)

            discount = 0
            if old_price > 0 and old_price > price:
                discount = round((1 - price / old_price) * 100)

            deal_score = calculate_deal_score(price, ram, storage, gen, category, warranty)

            deal = {
                'id': generate_id('renewfy', product_path),
                'name': name,
                'brand': brand,
                'model': name.split('|')[0].strip() if '|' in name else name,
                'processor': processor,
                'processorGen': gen,
                'ram': ram if ram > 0 else 8,
                'storage': storage if storage > 0 else 256,
                'storageType': storage_type,
                'price': price,
                'originalPrice': old_price if old_price > price else None,
                'currency': 'INR',
                'url': full_url,
                'image': '',
                'source': 'Renewfy India',
                'sourceUrl': 'https://renewfyindia.com',
                'category': category,
                'condition': 'Pre-Owned',
                'warranty': warranty,
                'inStock': True,
                'display': display,
                'os': os_name,
                'grade': 'A',
                'dealScore': deal_score,
                'discountPercent': discount,
                'fetchedAt': datetime.now(timezone.utc).isoformat(),
                'priceHistory': []
            }
            deals.append(deal)

        time.sleep(RATE_LIMIT_DELAY)

    # Deduplicate
    seen = set()
    unique_deals = []
    for d in deals:
        if d['url'] not in seen:
            seen.add(d['url'])
            unique_deals.append(d)

    print(f"  Found {len(unique_deals)} products from Renewfy India")
    return unique_deals


def fetch_electronicsbazaar():
    """Fetch products from Electronics Bazaar (Magento store)."""
    print("\n[Electronics Bazaar] Fetching products...")
    deals = []

    url = "https://www.electronicsbazaar.com/en-us/laptops/"
    print(f"  Fetching {url}...")
    response = make_request(url)

    if not response:
        print("  Could not fetch Electronics Bazaar")
        return deals

    # Parse product info from Magento HTML
    # Pattern for product items
    product_pattern = re.compile(
        r'<a[^>]*class="[^"]*product-item-link[^"]*"[^>]*href="([^"]+)"[^>]*>([^<]+)</a>',
        re.MULTILINE | re.DOTALL
    )

    price_pattern = re.compile(
        r'data-price-amount="([\d.]+)"',
        re.MULTILINE
    )

    matches = product_pattern.findall(response)
    prices = price_pattern.findall(response)

    for i, (url_path, name) in enumerate(matches[:50]):  # Limit to 50 products
        name = name.strip()
        if not name:
            continue

        price = 0
        if i < len(prices):
            price = int(float(prices[i]))

        processor, gen = extract_processor_info(name)
        ram = extract_ram(name)
        storage = extract_storage(name)
        brand = extract_brand(name)
        display = extract_display(name)

        # Convert USD to INR (approximate)
        usd_to_inr = 83
        price_inr = price * usd_to_inr if price > 0 else 0

        deal_score = calculate_deal_score(price_inr, ram, storage, gen, 'Laptop', '1 Year')

        deal = {
            'id': generate_id('eb', url_path),
            'name': name,
            'brand': brand,
            'model': name.split(',')[0].strip() if ',' in name else name,
            'processor': processor,
            'processorGen': gen,
            'ram': ram if ram > 0 else 16,
            'storage': storage if storage > 0 else 256,
            'storageType': 'SSD',
            'price': price_inr,
            'originalPrice': None,
            'currency': 'INR',
            'url': url_path if url_path.startswith('http') else f"https://www.electronicsbazaar.com{url_path}",
            'image': '',
            'source': 'Electronics Bazaar',
            'sourceUrl': 'https://www.electronicsbazaar.com',
            'category': 'Laptop',
            'condition': 'Renewed',
            'warranty': '1 Year',
            'inStock': True,
            'display': display,
            'os': 'Windows 11',
            'grade': 'A',
            'dealScore': deal_score,
            'discountPercent': 0,
            'fetchedAt': datetime.now(timezone.utc).isoformat(),
            'priceHistory': []
        }
        deals.append(deal)

    print(f"  Found {len(deals)} products from Electronics Bazaar")
    return deals


def load_history():
    """Load price history from file."""
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {}


def save_history(history):
    """Save price history to file."""
    with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
        json.dump(history, f, indent=2, ensure_ascii=False)


def update_price_history(deals, history):
    """Update price history for deals."""
    today = datetime.now(timezone.utc).strftime('%Y-%m-%d')

    for deal in deals:
        deal_id = deal['id']
        if deal_id not in history:
            history[deal_id] = []

        # Check if we already have today's price
        today_entry = [e for e in history[deal_id] if e['date'] == today]
        if not today_entry:
            history[deal_id].append({
                'date': today,
                'price': deal['price']
            })

        # Keep last 90 days
        history[deal_id] = history[deal_id][-90:]

        # Add history to deal
        deal['priceHistory'] = history[deal_id]

    return deals, history


def detect_duplicates(deals):
    """Detect and mark duplicate products across stores."""
    # Group by normalized model name
    model_groups = {}
    for deal in deals:
        # Normalize model name
        model = deal['model'].lower().strip()
        model = re.sub(r'[^a-z0-9\s]', '', model)
        model = ' '.join(model.split())

        key = f"{deal['brand']}:{model}:{deal['ram']}gb:{deal['storage']}gb"
        if key not in model_groups:
            model_groups[key] = []
        model_groups[key].append(deal['id'])

    # Mark duplicates
    duplicate_count = 0
    for key, ids in model_groups.items():
        if len(ids) > 1:
            duplicate_count += len(ids) - 1

    return deals, duplicate_count


def save_deals(deals):
    """Save deals to JSON file."""
    output = {
        'metadata': {
            'generatedAt': datetime.now(timezone.utc).isoformat(),
            'totalDeals': len(deals),
            'sources': list(set(d['source'] for d in deals)),
            'version': '1.0.0'
        },
        'deals': deals
    }

    with open(DEALS_FILE, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Saved {len(deals)} deals to {DEALS_FILE}")


def save_status(source_results):
    """Save source status information."""
    status = {
        'lastRun': datetime.now(timezone.utc).isoformat(),
        'sources': source_results
    }

    with open(STATUS_FILE, 'w', encoding='utf-8') as f:
        json.dump(status, f, indent=2, ensure_ascii=False)


def main():
    """Main entry point."""
    print("=" * 60)
    print("SW Electronics Deals Hub - Deal Fetcher")
    print(f"Started at: {datetime.now(timezone.utc).isoformat()}")
    print("=" * 60)

    ensure_dirs()

    all_deals = []
    source_results = {}

    # Fetch from each source
    sources = [
        ('NewJaisa', fetch_newjaisa),
        ('Saudewala', fetch_saudewala),
        ('Renewfy India', fetch_renewfy),
        ('Electronics Bazaar', fetch_electronicsbazaar),
    ]

    for name, fetcher in sources:
        try:
            start_time = time.time()
            deals = fetcher()
            elapsed = round(time.time() - start_time, 1)

            all_deals.extend(deals)
            source_results[name] = {
                'status': 'ok',
                'productCount': len(deals),
                'elapsed': f"{elapsed}s",
                'lastFetch': datetime.now(timezone.utc).isoformat()
            }
            print(f"  ✅ {name}: {len(deals)} products in {elapsed}s")

        except Exception as e:
            print(f"  ❌ {name}: Error - {e}")
            traceback.print_exc()
            source_results[name] = {
                'status': 'error',
                'productCount': 0,
                'error': str(e),
                'lastFetch': datetime.now(timezone.utc).isoformat()
            }

        time.sleep(RATE_LIMIT_DELAY)

    # Update price history
    print("\n📊 Updating price history...")
    history = load_history()
    all_deals, history = update_price_history(all_deals, history)
    save_history(history)

    # Detect duplicates
    print("\n🔍 Detecting duplicates...")
    all_deals, dup_count = detect_duplicates(all_deals)
    print(f"  Found {dup_count} potential duplicates across stores")

    # Save results
    save_deals(all_deals)
    save_status(source_results)

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total deals: {len(all_deals)}")
    for name, result in source_results.items():
        status_icon = "✅" if result['status'] == 'ok' else "❌"
        print(f"  {status_icon} {name}: {result['productCount']} products")
    print(f"Duplicates detected: {dup_count}")
    print(f"Price history entries: {sum(len(v) for v in history.values())}")
    print(f"\nCompleted at: {datetime.now(timezone.utc).isoformat()}")

    return 0 if any(r['status'] == 'ok' for r in source_results.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
