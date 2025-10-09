# Enhanced scraper with improved error handling and Python integration
import re
import logging
from urllib import robotparser
from urllib.parse import DefragResult, ParseResult, urlparse, urljoin, urldefrag
from bs4 import BeautifulSoup
from utils.download import download
from utils.response import Response
from data_extraction import DataExtraction
from politeness import Timer
from typing import List, Optional, Set, Tuple
from python_connector import PythonSearchConnector

# Constants
VALID_SCHEMES: frozenset[str] = frozenset(["http", "https"])
VALID_DOMAINS_RE: re.Pattern[str] = re.compile(
    r"^([^.]+\.)*?(ics|cs|informatics|stat)\.uci\.edu$")
INVALID_EXTENSIONS_RE: re.Pattern[str] = re.compile(
    r".*\.(css|js|bmp|gif|jpe?g|ico"
    r"|png|tiff?|mid|mp2|mp3|mp4"
    r"|wav|avi|mov|mpeg|ram|m4v|mkv|ogg|ogv|pdf"
    r"|ps|eps|tex|ppt|pptx|doc|docx|xls|xlsx|names"
    r"|data|dat|exe|bz2|tar|msi|bin|7z|psd|dmg|iso"
    r"|epub|dll|cnf|tgz|sha1"
    r"|thmx|mso|arff|rtf|jar|csv"
    r"|heic|fpkm|tsv|pps|ppsx|img|db"
    r"|rm|smil|wmv|swf|wma|zip|rar|gz)$", re.IGNORECASE
)

# Content quality thresholds
MIN_CONTENT_LENGTH = 100
MAX_CONTENT_LENGTH = 1000000
MIN_TEXT_RATIO = 0.1  # Minimum ratio of text to HTML


class EnhancedScraper:
    """Enhanced scraper with better error handling and Python integration"""
    
    def __init__(self, python_connector: Optional[PythonSearchConnector] = None, 
                 logger: Optional[logging.Logger] = None):
        self.python_connector = python_connector
        self.logger = logger or logging.getLogger(__name__)
        self.processed_urls: Set[str] = set()
        self.error_count = 0
        self.success_count = 0
    
    def scrape(self, url: str, resp: Response, data: DataExtraction, timer: Timer) -> List[str]:
        """
        Enhanced scraper algorithm with better error handling and optional Python integration
        """
        try:
            # Extract next links
            links = self.extract_next_links(url, resp, timer)
            
            if resp.raw_response is None:
                self.logger.warning(f"No response content for {url}")
                return []
            
            # Parse response content
            soup = BeautifulSoup(resp.raw_response.content, 'html.parser')
            defragged_url = urldefrag(url).url
            
            # Quality check
            if not self._is_quality_content(soup, defragged_url):
                self.logger.info(f"Low quality content detected for {url}")
                return []
            
            # Extract data using existing data extraction
            data.extract_data(defragged_url, soup)
            data.save_state()
            
            # Optional Python integration
            if self.python_connector and self.python_connector.is_enabled():
                self._integrate_with_python(url, soup, resp)
            
            # Handle robots.txt and sitemaps
            hostname = urlparse(defragged_url).hostname
            robots_url = f"http://{hostname}/robots.txt"
            extra_links = data.robots_parser(hostname, robots_url)
            links.extend(extra_links)
            
            # Filter links
            filtered_links = self.filter_links(links, data)
            
            self.success_count += 1
            self.processed_urls.add(defragged_url)
            
            return filtered_links
            
        except Exception as e:
            self.error_count += 1
            self.logger.error(f"Error processing {url}: {e}")
            return []
    
    def _is_quality_content(self, soup: BeautifulSoup, url: str) -> bool:
        """Check if the content meets quality thresholds"""
        try:
            # Get text content
            text_content = soup.get_text()
            html_content = str(soup)
            
            # Check content length
            if len(text_content) < MIN_CONTENT_LENGTH:
                self.logger.debug(f"Content too short for {url}: {len(text_content)} chars")
                return False
            
            if len(html_content) > MAX_CONTENT_LENGTH:
                self.logger.debug(f"Content too long for {url}: {len(html_content)} chars")
                return False
            
            # Check text to HTML ratio
            if len(html_content) > 0:
                text_ratio = len(text_content) / len(html_content)
                if text_ratio < MIN_TEXT_RATIO:
                    self.logger.debug(f"Low text ratio for {url}: {text_ratio:.2f}")
                    return False
            
            # Check for essential HTML structure
            if not (soup.find('title') or soup.find('h1') or soup.find('h2') or soup.find('p')):
                self.logger.debug(f"No essential HTML structure found for {url}")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error checking content quality for {url}: {e}")
            return False
    
    def _integrate_with_python(self, url: str, soup: BeautifulSoup, resp: Response) -> bool:
        """Integrate with Python search engine"""
        try:
            # Extract clean text content
            text_content = soup.get_text()
            
            # Create metadata
            metadata = {
                'title': soup.find('title').get_text() if soup.find('title') else '',
                'status_code': resp.status,
                'content_type': resp.raw_response.headers.get('content-type', '') if resp.raw_response else '',
                'content_length': len(text_content),
                'domain': urlparse(url).netloc
            }
            
            # Add document to Python connector
            success = self.python_connector.add_document(url, text_content, metadata)
            
            if success:
                self.logger.debug(f"Successfully added {url} to Python search index")
            else:
                self.logger.warning(f"Failed to add {url} to Python search index")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error integrating {url} with Python search: {e}")
            return False
    
    def filter_links(self, links: List[str], data: DataExtraction) -> List[str]:
        """Enhanced link filtering with better error handling"""
        filtered = []
        
        for link in links:
            try:
                if data.is_trap_url(link):
                    self.logger.debug(f"Skipping trap URL: {link}")
                    continue
                
                if link in data.unique_urls:
                    self.logger.debug(f"Skipping already processed URL: {link}")
                    continue
                
                if not data.can_fetch(link):
                    self.logger.debug(f"Cannot fetch URL (robots.txt): {link}")
                    continue
                
                if not self.is_valid(link):
                    self.logger.debug(f"Invalid URL: {link}")
                    continue
                
                filtered.append(link)
                
            except Exception as e:
                self.logger.error(f"Error filtering link {link}: {e}")
                continue
        
        return filtered
    
    def extract_next_links(self, url: str, resp: Response, timer: Timer) -> List[str]:
        """Enhanced link extraction with better error handling"""
        try:
            timer.check_and_delay(url)
            
            # Handle redirects
            if resp.status // 100 == 3:
                self.logger.info(f"Redirect detected for {url} -> {resp.url}")
                return [resp.url] if resp.url else []
            
            # Handle non-200 status codes
            if resp.status != 200:
                self.logger.warning(f"HTTP {resp.status} for {url}: {resp.error}")
                return []
            
            if not resp.raw_response or not resp.raw_response.content:
                self.logger.warning(f"No content for {url}")
                return []
            
            extracted_links = set()
            
            # Parse content
            soup = BeautifulSoup(resp.raw_response.content, 'html.parser')
            
            # Extract links from anchor tags
            for link in soup.find_all('a'):
                href = link.get('href')
                if not href:
                    continue
                
                # Resolve relative URLs
                abs_url = urljoin(resp.url, href)
                defragged_url = urldefrag(abs_url)
                
                # Skip self-references
                if defragged_url.url == resp.url:
                    continue
                
                if self.is_valid(defragged_url.url):
                    extracted_links.add(defragged_url.url)
            
            # Also extract from meta refresh tags
            for meta in soup.find_all('meta', attrs={'http-equiv': 'refresh'}):
                content = meta.get('content', '')
                if 'url=' in content.lower():
                    refresh_url = content.split('url=', 1)[1].strip()
                    abs_refresh_url = urljoin(resp.url, refresh_url)
                    if self.is_valid(abs_refresh_url):
                        extracted_links.add(abs_refresh_url)
            
            self.logger.info(f"Extracted {len(extracted_links)} links from {url}")
            return list(extracted_links)
            
        except UnicodeDecodeError as e:
            self.logger.error(f"Unicode decode error for {url}: {e}")
            return []
        except Exception as e:
            self.logger.error(f"Error extracting links from {url}: {e}")
            return []
    
    def is_valid(self, target_url: str) -> bool:
        """Enhanced URL validation with better error handling"""
        try:
            parsed_url = urlparse(target_url)
            
            # Check scheme
            if parsed_url.scheme not in VALID_SCHEMES:
                return False
            
            # Check hostname
            if not parsed_url.hostname:
                return False
            
            # Check domain
            if not VALID_DOMAINS_RE.search(parsed_url.hostname):
                return False
            
            # Check for invalid extensions
            if INVALID_EXTENSIONS_RE.match(parsed_url.path):
                return False
            
            # Additional quality checks
            if len(target_url) > 2000:  # URLs that are too long
                return False
            
            # Check for suspicious patterns
            suspicious_patterns = [
                r'login', r'logout', r'admin', r'private',
                r'cgi-bin', r'\.cgi', r'\.php\?.*=.*&.*=',  # Complex query strings
                r'session', r'token', r'auth'
            ]
            
            for pattern in suspicious_patterns:
                if re.search(pattern, target_url.lower()):
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error validating URL {target_url}: {e}")
            return False
    
    def get_stats(self) -> dict:
        """Get scraper statistics"""
        total_processed = self.success_count + self.error_count
        success_rate = (self.success_count / total_processed * 100) if total_processed > 0 else 0
        
        return {
            'success_count': self.success_count,
            'error_count': self.error_count,
            'total_processed': total_processed,
            'success_rate': f"{success_rate:.2f}%",
            'unique_urls_processed': len(self.processed_urls)
        }


# Backwards compatibility function
def scraper(url: str, resp: Response, data: DataExtraction, timer: Timer) -> List[str]:
    """Legacy scraper function for backwards compatibility"""
    enhanced_scraper = EnhancedScraper()
    return enhanced_scraper.scrape(url, resp, data, timer)


# Enhanced filtering and validation functions
def filter_links(links: List[str], data: DataExtraction) -> List[str]:
    """Enhanced link filtering"""
    enhanced_scraper = EnhancedScraper()
    return enhanced_scraper.filter_links(links, data)


def extract_next_links(url: str, resp: Response, timer: Timer) -> List[str]:
    """Enhanced link extraction"""
    enhanced_scraper = EnhancedScraper()
    return enhanced_scraper.extract_next_links(url, resp, timer)


def is_valid(target_url: str) -> bool:
    """Enhanced URL validation"""
    enhanced_scraper = EnhancedScraper()
    return enhanced_scraper.is_valid(target_url)