import asyncio
import json
import time
import threading
from datetime import datetime
import logging
from playwright.async_api import async_playwright
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WebCollector:
    """Combined Playwright and Selenium collector for BC.Game"""
    
    def __init__(self):
        self.playwright_browser = None
        self.selenium_driver = None
        self.crash_history = []
        
    async def init_playwright(self):
        """Initialize Playwright browser"""
        playwright = await async_playwright().start()
        self.playwright_browser = await playwright.chromium.launch(
            headless=True,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-dev-shm-usage'
            ]
        )
        context = await self.playwright_browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        )
        return await context.new_page()
    
    def init_selenium(self):
        """Initialize Selenium driver"""
        chrome_options = Options()
        chrome_options.add_argument('--headless=new')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        
        service = Service(ChromeDriverManager().install())
        self.selenium_driver = webdriver.Chrome(service=service, options=chrome_options)
        return self.selenium_driver
    
    async def scrape_with_playwright(self, limit=100):
        """Scrape crash data using Playwright"""
        try:
            page = await self.init_playwright()
            await page.goto('https://bc.game/game/crash', wait_until='networkidle', timeout=30000)
            
            # Wait for game to load
            await page.wait_for_selector('canvas', timeout=15000)
            await asyncio.sleep(3)
            
            # Extract crash values from DOM
            crashes = []
            selectors = ['.crash-value', '.multiplier', '[class*="result"]']
            
            for selector in selectors:
                elements = await page.query_selector_all(selector)
                for elem in elements[:limit]:
                    text = await elem.text_content()
                    value = self._extract_crash_value(text)
                    if value:
                        crashes.append({
                            'value': value,
                            'timestamp': datetime.now().isoformat(),
                            'source': 'playwright'
                        })
                if crashes:
                    break
            
            await self.playwright_browser.close()
            return crashes
            
        except Exception as e:
            logger.error(f"Playwright error: {e}")
            return []
    
    def scrape_with_selenium(self, limit=100):
        """Scrape crash data using Selenium"""
        try:
            if not self.selenium_driver:
                self.init_selenium()
            
            self.selenium_driver.get('https://bc.game/game/crash')
            time.sleep(5)
            
            crashes = []
            selectors = ['.crash-value', '.multiplier', '[class*="result"]']
            
            for selector in selectors:
                elements = self.selenium_driver.find_elements(By.CSS_SELECTOR, selector)
                for elem in elements[:limit]:
                    text = elem.text
                    value = self._extract_crash_value(text)
                    if value:
                        crashes.append({
                            'value': value,
                            'timestamp': datetime.now().isoformat(),
                            'source': 'selenium'
                        })
                if crashes:
                    break
            
            return crashes
            
        except Exception as e:
            logger.error(f"Selenium error: {e}")
            return []
    
    def _extract_crash_value(self, text):
        """Extract crash multiplier from text"""
        if not text:
            return None
        
        import re
        patterns = [r'(\d+\.?\d*)x', r'x(\d+\.?\d*)', r'(\d+\.?\d*)']
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    value = float(match.group(1))
                    if 1.0 <= value <= 1000:
                        return value
                except:
                    continue
        return None
    
    async def collect_all(self, limit=200):
        """Collect data from all sources"""
        playwright_crashes = await self.scrape_with_playwright(limit)
        selenium_crashes = await asyncio.get_event_loop().run_in_executor(
            None, self.scrape_with_selenium, limit
        )
        
        # Combine and deduplicate
        all_crashes = playwright_crashes + selenium_crashes
        unique = []
        seen = set()
        
        for crash in all_crashes:
            key = f"{crash['value']}_{crash['timestamp'][:16]}"
            if key not in seen:
                unique.append(crash)
                seen.add(key)
        
        unique.sort(key=lambda x: x['timestamp'])
        
        if unique:
            self.crash_history = unique
            self._save_to_file(unique)
        
        return unique
    
    def _save_to_file(self, crashes):
        """Save crashes to file"""
        import os
        os.makedirs('data', exist_ok=True)
        with open('data/crash_history.json', 'w') as f:
            json.dump(crashes[-1000:], f)
    
    def close(self):
        """Close all connections"""
        if self.selenium_driver:
            self.selenium_driver.quit()