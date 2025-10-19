"""
Web Scraper for Government Websites
Handles scraping of official government websites for scheme information.
"""

import asyncio
import logging
from typing import List, Dict, Any, Optional
import aiohttp
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re

logger = logging.getLogger(__name__)

class GovernmentScraper:
    """Web scraper for government websites"""
    
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.timeout = aiohttp.ClientTimeout(total=30)
        
        # Common selectors for government websites
        self.scheme_selectors = [
            "div.scheme-item",
            "div.scheme-card",
            "div.program-item",
            "div.yojana-item",
            "article.scheme",
            "li.scheme",
            ".scheme-list li",
            ".program-list li",
            ".yojana-list li"
        ]
        
        self.title_selectors = [
            "h1", "h2", "h3", "h4",
            ".title", ".scheme-title", ".program-title",
            "a", ".heading"
        ]
        
        self.description_selectors = [
            "p", ".description", ".summary", ".details",
            ".scheme-description", ".program-description"
        ]
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession(
            timeout=self.timeout,
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def scrape_website(self, website_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Scrape a government website for scheme information
        
        Args:
            website_config: Configuration for the website to scrape
            
        Returns:
            List of scraped scheme information
        """
        schemes = []
        
        try:
            if not self.session:
                self.session = aiohttp.ClientSession(
                    timeout=self.timeout,
                    headers={
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                    }
                )
            
            # Get main schemes page
            schemes_url = urljoin(website_config["url"], website_config["schemes_path"])
            logger.info(f"Scraping schemes from: {schemes_url}")
            
            async with self.session.get(schemes_url) as response:
                if response.status == 200:
                    html = await response.text()
                    schemes = await self._parse_schemes_page(html, website_config)
                else:
                    logger.warning(f"Failed to fetch {schemes_url}: {response.status}")
            
        except Exception as e:
            logger.error(f"Error scraping {website_config['name']}: {e}")
        
        return schemes
    
    async def _parse_schemes_page(self, html: str, website_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Parse the schemes page HTML"""
        schemes = []
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Try different selectors to find scheme elements
            scheme_elements = []
            for selector in self.scheme_selectors:
                elements = soup.select(selector)
                if elements:
                    scheme_elements = elements
                    logger.info(f"Found {len(elements)} schemes using selector: {selector}")
                    break
            
            if not scheme_elements:
                # Fallback: look for links that might be schemes
                scheme_elements = soup.find_all('a', href=True)
                scheme_elements = [elem for elem in scheme_elements 
                                 if self._looks_like_scheme_link(elem)]
                logger.info(f"Fallback: Found {len(scheme_elements)} potential scheme links")
            
            # Extract scheme information from each element
            for element in scheme_elements:
                scheme_info = await self._extract_scheme_info(element, website_config)
                if scheme_info:
                    schemes.append(scheme_info)
            
        except Exception as e:
            logger.error(f"Error parsing schemes page: {e}")
        
        return schemes
    
    async def _extract_scheme_info(self, element, website_config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract scheme information from an HTML element"""
        try:
            scheme_info = {
                "name": "",
                "description": "",
                "url": "",
                "source": website_config["name"],
                "eligibility": "",
                "benefits": "",
                "application_process": ""
            }
            
            # Extract title/name
            title = self._extract_text_by_selectors(element, self.title_selectors)
            if not title:
                title = element.get_text(strip=True)[:100]  # Fallback
            
            scheme_info["name"] = title
            
            # Extract description
            description = self._extract_text_by_selectors(element, self.description_selectors)
            scheme_info["description"] = description
            
            # Extract URL
            if element.name == 'a':
                scheme_info["url"] = urljoin(website_config["url"], element.get('href', ''))
            else:
                # Look for links within the element
                link = element.find('a', href=True)
                if link:
                    scheme_info["url"] = urljoin(website_config["url"], link.get('href', ''))
            
            # If we have a URL, try to get more details
            if scheme_info["url"] and scheme_info["url"] != website_config["url"]:
                detailed_info = await self._scrape_scheme_details(scheme_info["url"])
                if detailed_info:
                    scheme_info.update(detailed_info)
            
            # Validate that we have meaningful information
            if scheme_info["name"] and len(scheme_info["name"]) > 5:
                return scheme_info
            
        except Exception as e:
            logger.error(f"Error extracting scheme info: {e}")
        
        return None
    
    def _extract_text_by_selectors(self, element, selectors: List[str]) -> str:
        """Extract text using multiple selectors"""
        for selector in selectors:
            try:
                found_element = element.select_one(selector)
                if found_element:
                    text = found_element.get_text(strip=True)
                    if text and len(text) > 10:  # Ensure meaningful text
                        return text
            except Exception:
                continue
        
        return ""
    
    def _looks_like_scheme_link(self, element) -> bool:
        """Check if a link looks like it points to a scheme"""
        if not element.get('href'):
            return False
        
        href = element.get('href', '').lower()
        text = element.get_text(strip=True).lower()
        
        # Check for scheme-related keywords in URL or text
        scheme_keywords = [
            'scheme', 'yojana', 'program', 'initiative', 'mission',
            'kisan', 'ayushman', 'mgnrega', 'mudra', 'jan dhan',
            'poshan', 'digital', 'skill', 'health', 'education'
        ]
        
        return any(keyword in href or keyword in text for keyword in scheme_keywords)
    
    async def _scrape_scheme_details(self, url: str) -> Optional[Dict[str, Any]]:
        """Scrape detailed information from a scheme's dedicated page"""
        try:
            if not self.session:
                return None
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    return self._parse_scheme_details(html)
                else:
                    logger.warning(f"Failed to fetch scheme details from {url}: {response.status}")
        
        except Exception as e:
            logger.error(f"Error scraping scheme details from {url}: {e}")
        
        return None
    
    def _parse_scheme_details(self, html: str) -> Dict[str, Any]:
        """Parse detailed scheme information from HTML"""
        details = {
            "eligibility": "",
            "benefits": "",
            "application_process": ""
        }
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Look for common sections
            sections = {
                "eligibility": ["eligibility", "criteria", "who can apply", "qualification"],
                "benefits": ["benefits", "features", "what you get", "advantages"],
                "application_process": ["how to apply", "application", "process", "steps"]
            }
            
            for section_name, keywords in sections.items():
                section_text = self._find_section_by_keywords(soup, keywords)
                if section_text:
                    details[section_name] = section_text
            
        except Exception as e:
            logger.error(f"Error parsing scheme details: {e}")
        
        return details
    
    def _find_section_by_keywords(self, soup: BeautifulSoup, keywords: List[str]) -> str:
        """Find a section by looking for keywords in headings"""
        try:
            # Look for headings containing keywords
            for keyword in keywords:
                headings = soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'], 
                                       string=re.compile(keyword, re.IGNORECASE))
                
                for heading in headings:
                    # Get the next sibling or parent's next sibling
                    content_element = heading.find_next_sibling()
                    if not content_element:
                        content_element = heading.parent.find_next_sibling()
                    
                    if content_element:
                        text = content_element.get_text(strip=True)
                        if text and len(text) > 20:
                            return text[:1000]  # Limit length
            
            # Fallback: look for paragraphs containing keywords
            for keyword in keywords:
                paragraphs = soup.find_all('p', string=re.compile(keyword, re.IGNORECASE))
                for p in paragraphs:
                    text = p.get_text(strip=True)
                    if text and len(text) > 20:
                        return text[:1000]
        
        except Exception as e:
            logger.error(f"Error finding section by keywords: {e}")
        
        return ""
