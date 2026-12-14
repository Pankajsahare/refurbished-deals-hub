#!/usr/bin/env python3
"""
Tests for the SW Electronics Deals Hub data fetcher.
Run with: python -m pytest tests/test_adapters.py -v
Or: python tests/test_adapters.py
"""

import sys
import os
import json
import unittest

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from scripts.fetch_deals import (
    parse_price,
    extract_processor_info,
    extract_ram,
    extract_storage,
    extract_storage_type,
    extract_brand,
    extract_category,
    extract_display,
    extract_os,
    extract_warranty,
    calculate_deal_score,
    generate_id,
)


class TestParsePrice(unittest.TestCase):
    def test_basic_inr(self):
        self.assertEqual(parse_price('₹25,999'), 25999)

    def test_basic_usd(self):
        self.assertEqual(parse_price('$390'), 390)

    def test_with_commas(self):
        self.assertEqual(parse_price('1,00,000'), 100000)

    def test_float_string(self):
        self.assertEqual(parse_price('25999.00'), 25999)

    def test_empty(self):
        self.assertEqual(parse_price(''), 0)

    def test_none(self):
        self.assertEqual(parse_price(None), 0)


class TestExtractProcessor(unittest.TestCase):
    def test_i5_8th_gen(self):
        proc, gen = extract_processor_info('HP 240 G6 CORE I5 - 8TH GEN')
        self.assertIn('i5', proc.lower())
        self.assertIn('8', gen)

    def test_i7_11th_gen(self):
        proc, gen = extract_processor_info('Dell Latitude 7320 Core i7 11th Gen')
        self.assertIn('i7', proc.lower())
        self.assertIn('11', gen)

    def test_ryzen_5(self):
        proc, gen = extract_processor_info('HP ProBook 635 Aero G8 AMD Ryzen 5 Pro')
        self.assertIn('ryzen', proc.lower())

    def test_i3_7th_gen(self):
        proc, gen = extract_processor_info('Lenovo ThinkCentre V520 Core i3 7th Gen')
        self.assertIn('i3', proc.lower())
        self.assertIn('7', gen)


class TestExtractRAM(unittest.TestCase):
    def test_8gb(self):
        self.assertEqual(extract_ram('8 GB RAM / 256 GB SSD'), 8)

    def test_16gb(self):
        self.assertEqual(extract_ram('16GB RAM'), 16)

    def test_4gb(self):
        self.assertEqual(extract_ram('4GB/128GB'), 4)

    def test_no_ram(self):
        self.assertEqual(extract_ram('Some random text'), 0)


class TestExtractStorage(unittest.TestCase):
    def test_256gb_ssd(self):
        self.assertEqual(extract_storage('256 GB SSD'), 256)

    def test_512gb(self):
        self.assertEqual(extract_storage('512GB SSD'), 512)

    def test_1tb(self):
        self.assertEqual(extract_storage('1TB SSD'), 1024)

    def test_128gb(self):
        self.assertEqual(extract_storage('128GB'), 128)


class TestExtractBrand(unittest.TestCase):
    def test_lenovo(self):
        self.assertEqual(extract_brand('Lenovo ThinkPad T450'), 'Lenovo')

    def test_dell(self):
        self.assertEqual(extract_brand('Dell Latitude 5480'), 'Dell')

    def test_hp(self):
        self.assertEqual(extract_brand('HP ProBook 440 G5'), 'HP')

    def test_apple(self):
        self.assertEqual(extract_brand('Apple MacBook Pro'), 'Apple')


class TestExtractCategory(unittest.TestCase):
    def test_laptop(self):
        self.assertEqual(extract_category('HP 240 G6 Laptop'), 'Laptop')

    def test_desktop(self):
        self.assertEqual(extract_category('Lenovo ThinkCentre Desktop'), 'Desktop')

    def test_default(self):
        self.assertEqual(extract_category('Some Product'), 'Laptop')


class TestExtractDisplay(unittest.TestCase):
    def test_14_inch(self):
        self.assertEqual(extract_display('14" HD Display'), '14"')

    def test_13_3_inch(self):
        self.assertEqual(extract_display('13.3 inch Display'), '13.3"')

    def test_no_display(self):
        self.assertEqual(extract_display('No display info'), 'N/A')


class TestExtractOS(unittest.TestCase):
    def test_windows_11(self):
        self.assertEqual(extract_os('Windows 11 Refurbished'), 'Windows 11')

    def test_windows_10(self):
        self.assertEqual(extract_os('Windows 10 Laptop'), 'Windows 10')

    def test_chrome(self):
        self.assertEqual(extract_os('Chromebook X360 ChromeOS'), 'Chrome OS')


class TestExtractWarranty(unittest.TestCase):
    def test_6_months(self):
        self.assertEqual(extract_warranty('Free 6 Month Wty'), '6 Months')

    def test_1_year(self):
        self.assertEqual(extract_warranty('1 Year Additional Warranty'), '1 Year')

    def test_2_year(self):
        self.assertEqual(extract_warranty('2 Year Brand Warranty'), '2 Years')

    def test_default(self):
        self.assertEqual(extract_warranty('No warranty info'), '6 Months')


class TestDealScore(unittest.TestCase):
    def test_high_score(self):
        score = calculate_deal_score(25000, 16, 512, '11th Gen', 'Laptop', '1 Year')
        self.assertGreater(score, 70)

    def test_low_score(self):
        score = calculate_deal_score(80000, 4, 128, '4th Gen', 'Laptop', '3 Months')
        self.assertLess(score, 60)

    def test_score_range(self):
        score = calculate_deal_score(30000, 8, 256, '8th Gen', 'Laptop', '6 Months')
        self.assertGreaterEqual(score, 0)
        self.assertLessEqual(score, 100)


class TestGenerateId(unittest.TestCase):
    def test_consistent(self):
        id1 = generate_id('newjaisa', '12345')
        id2 = generate_id('newjaisa', '12345')
        self.assertEqual(id1, id2)

    def test_different(self):
        id1 = generate_id('newjaisa', '12345')
        id2 = generate_id('saudewala', '12345')
        self.assertNotEqual(id1, id2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
