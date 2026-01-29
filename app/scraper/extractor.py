from bs4 import BeautifulSoup
from typing import Dict, Any, List, Set
import re

class DataExtractor:
    
    @staticmethod
    def extract_categories(html: str) -> List[Dict[str, str]]:
        soup = BeautifulSoup(html, 'html.parser')
        categories = []
        for link in soup.select("a.main-category-item-link"):
            url = link.get("href")
            name_tag = link.select_one("h2.cat-btn-prod")
            name = name_tag.get_text(strip=True) if name_tag else "Unknown"
            if url:
                categories.append({"name": name, "url": url})
        return categories

    @staticmethod
    def extract_product_links(html: str) -> List[str]:
        soup = BeautifulSoup(html, 'html.parser')
        links: Set[str] = set()

        # Variant 1 (PC)
        for item in soup.select(".listing-item"):
            url = item.get("data-url")
            if not url:
                a = item.select_one("a.btn")
                if a: url = a.get("href")
            if url: links.add(url)

        # Variant 2 (Accessories)
        for item in soup.select(".product-box"):
            a = item.select_one(".thumb a") or item.select_one(".item-desc h2 a")
            if a and a.get("href"):
                links.add(a.get("href"))

        return sorted(list(links))

    @staticmethod
    def extract_product_details(html: str) -> Dict[str, Any]:
        """Extracts raw data from the product HTML page"""
        soup = BeautifulSoup(html, 'html.parser')
        
        # 1. Name
        name_tag = soup.select_one("h1")
        name = name_tag.get_text(strip=True) if name_tag else "Unknown Product"

        # 3. Photos
        images = []
        for img in soup.select(".product-cover img, .thumbs_list img, .js-qv-product-cover"):
            src = img.get("src") or img.get("data-src")
            if src:
                if not src.startswith("http"):
                    src = f"https://maddog.pl{src}"
                if src not in images:
                    images.append(src)

        # 4. Specification
        specs = {}
        for item in soup.select("#attributes .item"):
            key_tag = item.select_one(".name")
            val_tag = item.select_one(".val")
            if key_tag and val_tag:
                key = key_tag.get_text(strip=True).rstrip(":")
                val = val_tag.get_text(strip=True)
                # Check for "no data" placeholders in Polish
                if val.lower() not in ["brak danych", "brak", "nie dotyczy"]:
                    specs[key] = val

        return {
            "name": name,
            "specification": specs,
            "foto": images
        }