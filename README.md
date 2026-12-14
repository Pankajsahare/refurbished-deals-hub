# SW Electronics Deals Hub

🛒 Automated refurbished electronics price comparison dashboard.

## Overview

This project fetches refurbished laptops and desktops from multiple Indian stores and presents them in an interactive comparison dashboard with Deal Score ranking.

## Data Sources

| Store | Type | Method | Status |
|-------|------|--------|--------|
| [NewJaisa](https://newjaisa.com) | Shopify | Public `products.json` API | ✅ Active |
| [Saudewala](https://saudewala.in) | Shopify | Public `products.json` API | ✅ Active |
| [Renewfy India](https://renewfyindia.com) | Custom | HTML scraping (public pages) | ✅ Active |
| [Electronics Bazaar](https://www.electronicsbazaar.com) | Magento | HTML scraping (public pages) | ⏳ Pending |

## Features

- ✅ Automatic product fetching (every 6 hours)
- ✅ Cross-store price comparison
- ✅ Deal Score ranking (value-for-money)
- ✅ Processor, generation, RAM, SSD filters
- ✅ Price history tracking (90 days)
- ✅ Usage-based recommendations (Student, Office, Coding, Gaming)
- ✅ Product comparison (up to 4 products)
- ✅ Wishlist with browser local storage
- ✅ CSV export with injection protection
- ✅ Data freshness indicators
- ✅ Source health monitoring
- ✅ Direct merchant product links
- ✅ Mobile responsive design
- ✅ No CAPTCHA bypass, no authentication bypass

## Architecture

```
┌─────────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Merchant Websites   │────▶│  GitHub Actions   │────▶│   deals.json    │
│  (4 sources)         │     │  (Python fetcher) │     │   (data/)       │
└─────────────────────┘     └──────────────────┘     └────────┬────────┘
                                                               │
                            ┌──────────────────┐     ┌────────▼────────┐
                            │   WordPress       │◀────│  Raw GitHub URL  │
                            │   Shortcode       │     │  (public JSON)   │
                            │   [sw_electronics │     └─────────────────┘
                            │    _deals]        │
                            └──────────────────┘
```

## Repository Structure

```
refurbished-deals-hub/
├── .github/workflows/
│   └── update-deals.yml      # GitHub Actions workflow
├── data/
│   ├── deals.json             # Product database
│   ├── history.json           # Price history (generated)
│   └── status.json            # Source health status
├── scripts/
│   └── fetch_deals.py         # Python data fetcher
├── wordpress/
│   └── deals-shortcode.php    # WordPress integration
├── src/
│   └── App.tsx                # React dashboard (preview)
├── sources.json               # Source configuration
├── requirements.txt           # Python dependencies
└── README.md
```

## How It Works

1. **GitHub Actions** runs every 6 hours (or manually)
2. **Python script** fetches products from all enabled sources
3. **Data processing** extracts specs, calculates Deal Scores, detects duplicates
4. **deals.json** is committed to the repository
5. **WordPress shortcode** fetches the JSON and renders the dashboard
6. **Users** see real-time refurbished electronics deals with comparison tools

## WordPress Integration

### Installation

1. Install the [WPCode](https://wordpress.org/plugins/insert-headers-and-footers/) plugin
2. Go to WPCode → Add Snippet
3. Create a new PHP snippet named "SW Electronics Deals Hub"
4. Paste the contents of `wordpress/deals-shortcode.php`
5. Set snippet to "Run Everywhere" or specific pages
6. Use shortcode `[sw_electronics_deals]` on any page

### Shortcode Options

```
[sw_electronics_deals]
[sw_electronics_deals title="My Deals Dashboard"]
[sw_electronics_deals repo="username/repo" branch="main"]
```

## Data Policy

- ✅ Uses only **public** product data
- ✅ Respects robots.txt policies
- ✅ Rate limited (2s between requests)
- ✅ Proper User-Agent identification
- ✅ No CAPTCHA bypass
- ✅ No authentication bypass
- ✅ No private data collection
- ✅ For personal, non-commercial use only

## Owner

- **Pankaj Sahare** | [advisor4u.in](https://www.advisor4u.in)
- Published at: https://www.advisor4u.in/best-electronics-deals/
