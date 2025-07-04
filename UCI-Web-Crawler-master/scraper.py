import re
from urllib import robotparser
from urllib.parse import DefragResult, ParseResult, urlparse, urljoin, urldefrag
from bs4 import BeautifulSoup
from utils.download import download
from utils.response import Response
from data_extraction import DataExtraction
from urllib.parse import urlparse
from politeness import Timer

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


def scraper(url: str, resp: Response, data: DataExtraction, timer: Timer) -> list[str]:
    """
    Scraper algorithm to get the next few links, check if they are valid and then returning them back to the frontier
    """
    links: list[str] = extract_next_links(url, resp, timer)
    if resp.raw_response is None:
        return []
    resp: BeautifulSoup = BeautifulSoup(
        resp.raw_response.content, 'html.parser')
    defragged_url: str = urldefrag(url).url
    data.extract_data(defragged_url, resp)
    data.save_state()
    hostname: str = urlparse(defragged_url).hostname
    robots_url: str = f"http://{hostname}/robots.txt"
    extra_links = data.robots_parser(hostname, robots_url)
    links.extend(extra_links)
    filtered_links: list[str] = filter_links(links, data)
    return filtered_links


def filter_links(links: list[str], data: DataExtraction) -> list[str]:
    """Filterint links based on the fact that it is a trap, has been explored or if it is in robots.txt"""
    filtered: list[str] = []
    for link in links:
        if data.is_trap_url(link):
            continue
        if link not in data.unique_urls:
            if not data.can_fetch(link):
                continue
            filtered.append(link)
    return filtered


def extract_next_links(url: str, resp: Response, timer: Timer) -> list[str]:
    """
    Extract next links via getting all the href tags which link to another page, the case where duplicate links and redirects are also hanndled
    """
    url: str
    resp: Response
    timer.check_and_delay(url)
    if resp.status / 100 == 3:
        return [resp.url]
    if resp.status != 200:
        print(f"Error: {resp.status} for {url} - {resp.error}")
        return []
    extracted_links: set = set()
    try:
        # Parse the content of the page
        soup: BeautifulSoup = BeautifulSoup(
            resp.raw_response.content, 'html.parser')
        # Loop through all anchor tags (<a>) in the page
        for link in soup.find_all('a'):
            # Get the URL from the href attribute
            href: str = link.get('href')
            if href is None:
                continue

            # Get and parse the absolute url: This does handle relative urls & absolute urls!
            # https://docs.python.org/3/library/urllib.parse.html#urllib.parse.urljoin
            abs_url: str = urljoin(resp.url, href)
            defragged_url: DefragResult = urldefrag(abs_url)
            if defragged_url.url == resp.url:
                continue
            if is_valid(defragged_url.url):
                extracted_links.add(str(defragged_url.url))
    except UnicodeDecodeError as e:
        print(f"UnicodeDecodeError: {e} while extracting from {url}")
        return []
    except Exception as e:
        print(f"Error: {e} while extracting from {url}: {dir(e)}")
        return []
    return list(extracted_links)


def is_valid(target_url: str) -> bool:
    """
    A boolean that represents whether or not to crawl the url
    """
    parsed_url: ParseResult = urlparse(target_url)
    try:
        if parsed_url.scheme not in VALID_SCHEMES or not bool(parsed_url.hostname):
            return False
        if not VALID_DOMAINS_RE.search(parsed_url.hostname):
            return False
        return not INVALID_EXTENSIONS_RE.match(parsed_url.path)
    except TypeError:
        print(f"TypeError for {parsed_url}")
        return False
    except Exception as e:
        print(f"Error: {e} for {parsed_url}, returning False")
        return False

