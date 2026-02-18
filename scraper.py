"""Main scraper class for NRSC website"""

import asyncio
import os
import time
from playwright.async_api import async_playwright, Page, Browser
from urllib.parse import urlparse
from typing import Set, List, Dict, Optional
import logging
import json

from config import *
from utils import *

class NRSCScraper:
    def __init__(self):
        self.logger = setup_logging(LOG_FILE, LOG_LEVEL)
        self.visited_urls: Set[str] = set()
        self.pdf_metadata: List[Dict] = []
        self.urls_to_visit: List[tuple] = [(START_URL, 0)]  # (url, depth)
        self.downloaded_pdfs: Set[str] = set()
        self.metadata_path = os.path.join(METADATA_DIR, METADATA_FILE)
        
        # Create directories
        create_directories(DOWNLOAD_DIR, METADATA_DIR)
        
        # Load existing metadata
        self.pdf_metadata = load_metadata(self.metadata_path)
        self.downloaded_pdfs = {item['pdf_url'] for item in self.pdf_metadata}
        
        self.logger.info(f"Loaded {len(self.pdf_metadata)} existing PDF records")
        
    async def start(self):
        """Start the scraping process"""
        self.logger.info("Starting NRSC scraper...")
        
        async with async_playwright() as p:
            # Try different browsers in order of preference for macOS
            browser = None
            browser_type = None
            
            # Try WebKit (Safari) - works best on macOS
            try:
                self.logger.info("Attempting to launch WebKit browser...")
                browser = await p.webkit.launch(
                    headless=True
                )
                browser_type = "webkit"
                self.logger.info("Successfully launched WebKit browser")
            except Exception as e:
                self.logger.warning(f"WebKit failed: {e}")
                
                # Try Firefox
                try:
                    self.logger.info("Attempting to launch Firefox browser...")
                    browser = await p.firefox.launch(
                        headless=True
                    )
                    browser_type = "firefox"
                    self.logger.info("Successfully launched Firefox browser")
                except Exception as e:
                    self.logger.warning(f"Firefox failed: {e}")
                    
                    # Last resort: Chromium with additional flags
                    try:
                        self.logger.info("Attempting to launch Chromium browser...")
                        browser = await p.chromium.launch(
                            headless=True,
                            args=[
                                '--disable-blink-features=AutomationControlled',
                                '--disable-dev-shm-usage',
                                '--no-sandbox',
                                '--disable-setuid-sandbox',
                                '--disable-gpu',
                                '--disable-software-rasterizer',
                                '--disable-extensions'
                            ]
                        )
                        browser_type = "chromium"
                        self.logger.info("Successfully launched Chromium browser")
                    except Exception as e:
                        self.logger.error(f"All browsers failed. Error: {e}")
                        raise Exception("Could not launch any browser. Please install browsers with: playwright install")
            
            if not browser:
                raise Exception("Failed to launch browser")
            
            context = await browser.new_context(
                user_agent=USER_AGENT,
                viewport={'width': 1920, 'height': 1080},
                accept_downloads=True
            )
            
            try:
                while self.urls_to_visit:
                    url, depth = self.urls_to_visit.pop(0)
                    
                    # Check if already visited or max depth reached
                    if url in self.visited_urls or depth > MAX_DEPTH:
                        continue
                    
                    self.logger.info(f"Crawling (depth {depth}): {url}")
                    await self.crawl_page(context, url, depth)
                    self.visited_urls.add(url)
                    
                    # Save metadata after every page
                    self.save_progress()
                    
                    # Delay between requests
                    await asyncio.sleep(DELAY_BETWEEN_REQUESTS)
                    
            except KeyboardInterrupt:
                self.logger.info("Interrupted by user. Saving progress...")
                self.save_progress()
                raise
            except Exception as e:
                self.logger.error(f"Error during scraping: {e}")
                self.save_progress()
                raise
            finally:
                await context.close()
                await browser.close()
                self.save_progress()
                
        self.logger.info(f"Scraping completed!")
        self.logger.info(f"Total pages visited: {len(self.visited_urls)}")
        self.logger.info(f"Total PDFs found: {len(self.pdf_metadata)}")
    
    async def crawl_page(self, context, url: str, depth: int):
        """Crawl a single page"""
        page = await context.new_page()
        
        try:
            # Navigate to page with retry logic
            for attempt in range(MAX_RETRIES):
                try:
                    await page.goto(url, timeout=NAVIGATION_TIMEOUT, wait_until='domcontentloaded')
                    break
                except Exception as e:
                    if attempt == MAX_RETRIES - 1:
                        raise
                    self.logger.warning(f"Retry {attempt + 1}/{MAX_RETRIES} for {url}")
                    await asyncio.sleep(RETRY_DELAY)
            
            await asyncio.sleep(1)  # Wait for dynamic content
            
            # Find and process PDF links
            await self.find_and_process_pdfs(page, url)
            
            # Find and queue new pages to visit
            if depth < MAX_DEPTH:
                await self.find_links_to_visit(page, url, depth)
                
        except Exception as e:
            self.logger.error(f"Error crawling {url}: {e}")
        finally:
            await page.close()
    
    async def find_and_process_pdfs(self, page: Page, source_url: str):
        """Find all PDF links on the page and download them"""
        try:
            # Find all links
            links = await page.locator('a').all()
            
            for link in links:
                try:
                    # Get href attribute
                    href = await link.get_attribute('href')
                    if not href:
                        continue
                    
                    # Normalize URL
                    absolute_url = normalize_url(href, source_url)
                    
                    # Check if it's a PDF and from allowed domain
                    if is_pdf_url(absolute_url) and is_valid_url(absolute_url, ALLOWED_DOMAIN):
                        
                        # Skip if already downloaded
                        if absolute_url in self.downloaded_pdfs:
                            self.logger.debug(f"Skipping already downloaded: {absolute_url}")
                            continue
                        
                        # Extract metadata
                        link_text = await link.inner_text() or "No text"
                        link_text = link_text.strip()
                        
                        title = await link.get_attribute('title') or ""
                        
                        context = await self.extract_link_context(link)
                        
                        # Download PDF
                        await self.download_pdf(
                            page=page,
                            pdf_url=absolute_url,
                            source_page=source_url,
                            link_text=link_text,
                            context=context,
                            title=title
                        )
                        
                        # Save immediately after each download
                        self.save_progress()
                        
                except Exception as e:
                    self.logger.debug(f"Error processing link: {e}")
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error finding PDFs on {source_url}: {e}")
    
    async def extract_link_context(self, element) -> str:
        """Extract context around the link"""
        try:
            # Get parent element text
            parent = await element.evaluate_handle("el => el.parentElement")
            context_text = await parent.inner_text()
            
            # Limit context length
            context_text = context_text.strip()[:300]
            return context_text if context_text else "No context available"
        except:
            return "No context available"
    
    async def download_pdf(self, page: Page, pdf_url: str, source_page: str, 
                          link_text: str, context: str, title: str):
        """Download a PDF file using aiohttp for better compatibility"""
        import aiohttp
        
        try:
            self.logger.info(f"Downloading PDF: {pdf_url}")
            
            # Generate filename
            filename = generate_filename_from_url(pdf_url)
            local_path = os.path.join(DOWNLOAD_DIR, filename)
            
            # Avoid filename conflicts
            counter = 1
            base_name, ext = os.path.splitext(filename)
            while os.path.exists(local_path):
                filename = f"{base_name}_{counter}{ext}"
                local_path = os.path.join(DOWNLOAD_DIR, filename)
                counter += 1
            
            # Download using aiohttp (more reliable than Playwright download)
            async with aiohttp.ClientSession() as session:
                async with session.get(pdf_url, timeout=aiohttp.ClientTimeout(total=60)) as response:
                    if response.status == 200:
                        content = await response.read()
                        with open(local_path, 'wb') as f:
                            f.write(content)
                    else:
                        raise Exception(f"HTTP {response.status}")
            
            # Verify file was downloaded
            if not os.path.exists(local_path):
                raise Exception("File was not saved successfully")
            
            # Get file size
            file_size = get_file_size_mb(local_path)
            
            # Create metadata entry
            metadata = {
                "pdf_url": pdf_url,
                "source_page": source_page,
                "link_text": link_text,
                "context": context,
                "title": title,
                "local_path": local_path,
                "download_status": "success",
                "file_size": file_size
            }
            
            self.pdf_metadata.append(metadata)
            self.downloaded_pdfs.add(pdf_url)
            
            self.logger.info(f"✓ Successfully downloaded: {filename} ({file_size})")
            
        except Exception as e:
            self.logger.error(f"✗ Failed to download {pdf_url}: {e}")
            
            # Add failed download to metadata
            metadata = {
                "pdf_url": pdf_url,
                "source_page": source_page,
                "link_text": link_text,
                "context": context,
                "title": title,
                "local_path": "",
                "download_status": f"failed: {str(e)}",
                "file_size": "0 MB"
            }
            self.pdf_metadata.append(metadata)
    
    async def find_links_to_visit(self, page: Page, current_url: str, current_depth: int):
        """Find all links on the page to visit"""
        try:
            links = await page.locator('a').all()
            
            for link in links:
                try:
                    href = await link.get_attribute('href')
                    if not href:
                        continue
                    
                    # Normalize URL
                    absolute_url = normalize_url(href, current_url)
                    
                    # Check if valid and not a PDF
                    if (is_valid_url(absolute_url, ALLOWED_DOMAIN) and 
                        not is_pdf_url(absolute_url) and 
                        absolute_url not in self.visited_urls):
                        
                        # Add to queue if not already there
                        if (absolute_url, current_depth + 1) not in self.urls_to_visit:
                            self.urls_to_visit.append((absolute_url, current_depth + 1))
                            
                except Exception as e:
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error finding links on {current_url}: {e}")
    
    def save_progress(self):
        """Save current progress to metadata file with proper error handling"""
        try:
            # Ensure directory exists
            os.makedirs(METADATA_DIR, exist_ok=True)
            
            # Write to file with explicit encoding
            with open(self.metadata_path, 'w', encoding='utf-8') as f:
                json.dump(self.pdf_metadata, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"💾 Progress saved: {len(self.pdf_metadata)} PDFs in {self.metadata_path}")
            
        except Exception as e:
            self.logger.error(f"Failed to save metadata: {e}")
            # Try backup location
            try:
                backup_path = f"pdf_metadata_backup_{int(time.time())}.json"
                with open(backup_path, 'w', encoding='utf-8') as f:
                    json.dump(self.pdf_metadata, f, indent=2, ensure_ascii=False)
                self.logger.info(f"Saved backup metadata to {backup_path}")
            except Exception as e2:
                self.logger.error(f"Failed to save backup: {e2}")