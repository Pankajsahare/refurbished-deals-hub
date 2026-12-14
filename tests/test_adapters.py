import unittest
from sources.adapters import parse_catalog
class AdapterTests(unittest.TestCase):
    def test_price(self):
        html='<div class="compact-product-card"><a href="/products/test"><h6 class="product-name">HP Test</h6><span class="sale-price">₹9,999</span></a></div>'
        self.assertEqual(parse_catalog(html,"renewfyindia.com","https://renewfyindia.com")[0]["price"],9999)
    def test_empty(self):
        with self.assertRaises(ValueError):
            parse_catalog("<html></html>","newjaisa.com","https://newjaisa.com")
