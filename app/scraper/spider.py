import httpx
import asyncio
from typing import Optional, List, Dict, Any
from app.config.settings import settings
from app.scraper.extractor import DataExtractor

class MaddogSpider:
    def __init__(self):
        # Client initialization
        self.client = httpx.AsyncClient(
            headers={"Content-Type": "application/json"},
            timeout=60.0 
        )

    async def fetch_page(self, url: str) -> Optional[str]:
        """Loads HTML via FlareSolverr"""
        payload = {
            "cmd": "request.get",
            "url": url,
            "maxTimeout": 60000,
        }
        try:
            response = await self.client.post(settings.scraper.flaresolverr_url, json=payload)
            if response.status_code == 200 and response.json().get("status") == "ok":
                return response.json()["solution"]["response"]
            return None
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None

    async def get_categories(self) -> List[Dict[str, str]]:
        """STEP 1: Get categories"""
        url = f"{settings.scraper.base_url}/produkty"
        print(f"Getting categories from {url}...")
        html = await self.fetch_page(url)
        return DataExtractor.extract_categories(html) if html else []

    async def get_category_products(self, category_url: str) -> List[str]:
        """STEP 2: Collects links with pagination"""
        all_products = []
        page = 1
        print(f"Starting scraper for category: {category_url}")

        while True:
            target_url = category_url if page == 1 else f"{category_url}?page={page}"
            print(f"  📄 Scraping page {page}...")
            
            html = await self.fetch_page(target_url)
            if not html: break

            new_links = DataExtractor.extract_product_links(html)
            if not new_links: break
            
            # Check for duplicates
            if set(new_links).issubset(set(all_products)):
                print(f"  Page {page} contains duplicates. Stopping pagination.")
                break
            
            all_products.extend(new_links)
            
            # Safety limit
            if page > 100: break
            
            page += 1
            await asyncio.sleep(settings.scraper.delay_min)

        return sorted(list(set(all_products)))

    async def parse_product(self, product_url: str, category_name: str) -> Optional[Dict[str, Any]]:
        """
        STEP 3: Parses data and returns structure for saving in main.py
        """
        html = await self.fetch_page(product_url)
        
        if not html: return None

        details = DataExtractor.extract_product_details(html)
        
        # Form final object for database
        return {
            "model": product_url.rstrip("/").split("/")[-1], # ID from URL
            "name": details["name"],
            "category": category_name,
            "specification": details["specification"],
            "foto": details["foto"],
            "url": product_url
        }

    async def close(self):
        await self.client.aclose()