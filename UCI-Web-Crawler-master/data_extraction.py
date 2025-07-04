import os
import math
from typing import Optional
from urllib import robotparser
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from typing import List, Dict, Set
import re
import json
from urllib.robotparser import RobotFileParser
from utils.download import download
from similarity import SimilarityDetector
from threading import RLock

pattern = re.compile(r'[a-zA-Z0-9]+')

CALENDAR_PATTERN = re.compile(
    r".*(calendar|files|pdf|date|event|ical|\d{4}[/-]\d{2}[/-]\d{2}).*")
UCIDomains = ("ics.uci.edu", "cs.uci.edu",
              "informatics.uci.edu", "stat.uci.edu")


def get_UCIDomain(url: str) -> Optional[str]:
    for domain in UCIDomains:
        if domain in url:
            return domain
    return None


def tokenize(page_data: str) -> List[str]:
    tokens = [match.group().lower() for match in pattern.finditer(page_data)]
    return tokens


IGNORED_TOKENS = frozenset(tokenize(open("stopwords.txt").read()))


class DataExtraction:
    def __init__(self, lock, config, logger):  # Accept the lock
        # ? for unique pages since we are considering unique URLS to be unique pages for this assignment
        self.unique_urls: Set[str] = set()
        self.config = config
        self.logger = logger
        self.longest_page_url: Optional[str] = None
        self.longest_page_size: int = 0
        self.lock = lock  # Use the injected lock
        self.calendar_traps: Set[str] = set()
        self.path_scores: Dict[str, Dict[str, int]] = {}  # Track path segment scores
        self.max_path_length: int = 500  # Maximum URL path length
        self.high_link_threshold: int = 400  # Threshold for high link count
        self.word_count: Dict[str, int] = {}
        # * The content of this list should be lines containing URL, number, for example:
        # * http://vision.ics.uci.edu, 10 (not the actual number here)
        self.subdomains: Dict[str, Set[str]] = {
            "ics.uci.edu": set(),
            "cs.uci.edu": set(),
            "informatics.uci.edu": set(),
            "stat.uci.edu": set()
        }
        self.heaps_k = 62.95  # Initialize Heaps' law parameters (taken directly from the textbook)
        self.heaps_beta = 0.455
        self.min_threshold = 0.45  # Minimum threshold for new token ratio
        self.max_threshold = 0.99   # Maximum threshold for new token ratio

        # ! for now we are just storing the robots.txt file for each domain string as a robotsparsers, cached to see if we can fetch the page
        self.robots: Dict[str, RobotFileParser] = {}
        self.similarity_detector = SimilarityDetector()
        self.longest_page_filename = "longest_page.txt"
        self.load_state()

    def robots_parser(self, hostname: str, url: str) -> list[str]:
        """Parses the robots.txt file and returns a list of sitemap URLs."""
        with self.lock:
            # Check if the robots.txt file has already been parsed
            if hostname in self.robots:
                return self.robots[hostname].site_maps() or [f"http://{hostname}/sitemap.xml"]
            try:
                # Else get the robots.txt file and parse it
                # get the sitemap from it as well
                rp = robotparser.RobotFileParser()
                response = download(url, self.config, self.logger)
                if response and response.raw_response:
                    content = response.raw_response.content.decode(
                        "utf-8", errors='ignore')
                    rp.parse(content.splitlines())
                    with self.lock:
                        self.robots[hostname] = rp
                    site_maps = rp.site_maps()
                    if site_maps:
                        return site_maps
                    else:
                        return [f"http://{hostname}/sitemap.xml"]
                else:
                    return [f"http://{hostname}/sitemap.xml"]
            except Exception as e:
                return [f"http://{hostname}/sitemap.xml"]

    def increment_word_count(self, tokenList: List[str]):
        # add non stop words to the word count
        with self.lock:
            for token in tokenList:
                if token in IGNORED_TOKENS:
                    continue
                self.word_count[token] = self.word_count.get(token, 0) + 1

    def check_longest_page(self, defragged_url: str, page_data: str, tokenList: List[str]):
        # check if the page is the longest page and update the longest page
        with self.lock:
            if (len(tokenList) > self.longest_page_size):
                self.longest_page_size = len(tokenList)
                self.longest_page_url = defragged_url
                self.save_longest_page(page_data)

    def save_longest_page(self, page_data: str):
        """Saves the content of the longest page to a separate file."""
        try:
            with open(self.longest_page_filename, "w", encoding="utf-8") as f:
                f.write(page_data)
        except Exception as e:
            print(f"Error saving longest page to file: {e}")

    def load_longest_page(self) -> Optional[str]:
        """Loads the content of the longest page from its file."""
        try:
            with open(self.longest_page_filename, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            return None
        except Exception as e:
            print(f"Error loading longest page from file: {e}")
            return None

    def is_calendar(self, url: str) -> bool:
        return bool(CALENDAR_PATTERN.search(url))

    def update_path_scores(self, url: str, increment: Optional[int]=1):
        # Update path scores based on the URL path, and if it is a trap URL or duplicate
        with self.lock:
            parsed_url = urlparse(url)
            if domain := parsed_url.hostname:
                cumulative_path = "/"
                path_segments = parsed_url.path.split("/")
                for segment in path_segments:
                    if not segment:  # Ignore empty segments
                        continue
                    segment = re.sub(r'\d+', lambda match: '{NUMBER:' + str(len(match.group(0))) + '}', segment)
                    cumulative_path = cumulative_path + segment + "/"
                    if domain not in self.path_scores:
                        self.path_scores[domain]= {}
                    if cumulative_path not in self.path_scores[domain]:
                        self.path_scores[domain][cumulative_path] = 0
                    self.path_scores[domain][cumulative_path] += increment


    def can_fetch(self, url: str) -> bool:
        """
        Checks if the crawler can fetch a given URL based on robots.txt rules.
        """
        parsed_url = urlparse(url)
        if parsed_url.hostname in self.robots and not self.robots[parsed_url.hostname].can_fetch("*", parsed_url.path):
            return False
        if self.is_trap_url(url):
            return False
        return True

    def is_trap_url(self, url: str) -> bool:
        """
        Checks if the URL is a potential crawler trap based on path length and path scores (based on the if we have seen duplicate pages,
          if the page path is too long if the page, if its one of the known crawler traps and so on).
        """
        parsed_url = urlparse(url)
        if domain := parsed_url.hostname:
            path = parsed_url.path
            if len(path) > self.max_path_length:
                print(f"Skipping {url} due to excessive path length.")
                return True
            current_threshold = self.high_link_threshold
            # lower the threshold for calendar pages
            if self.is_calendar(url):
                current_threshold = 250
            cumulative_path = "/"
            segments = path.split("/")
            for segment in segments:
                if not segment:
                    continue
                with self.lock:
                    segment = re.sub(r'\d+', lambda match: '{NUMBER:' + str(len(match.group(0))) + '}', segment)
                    cumulative_path = cumulative_path + segment + "/"
                    if cumulative_path in self.path_scores.get(domain, "") and self.path_scores[domain].get(cumulative_path, 0) > current_threshold:
                        print(
                            f"Skipping {url} due to high-scoring path segment: {cumulative_path}")
                        return True
        return False

    def adjust_new_tokens_ratio_threshold(self):
        """Adjusts the new token ratio threshold based on the number of unique URLs."""
        n = len(self.unique_urls)  # Corpus size (number of unique URLs)
        if n < 200:
            return self.max_threshold # Handle edge case where no URLs have been seen yet
        v_predicted = self.heaps_k * (n ** self.heaps_beta)  # Predicted vocabulary size
        # source https://ciir.cs.umass.edu/downloads/SEIRiP.pdf (wrote the math forumala myself but inspiration)
        threshold = self.max_threshold - (self.max_threshold - self.min_threshold) * (math.log10(v_predicted) if v_predicted > 0 else 0) / 5 # scaling the log to prevent it from reaching 1
        return max(self.min_threshold, min(self.max_threshold, threshold)) # clamp the value to min/max thresholds

    def extract_data(self, defragged_url: str, response: BeautifulSoup):
        """
        Get the text content from the page, decide whether to update the data baded on its values considering if it is suspicious and so on
        """
        page_data = response.get_text()
        # ! Add Tokenized the page data and do the thing for word count & longest page and page_size
        # ? Steps: Tokenize the page data, update word_count, update longest_page & longest_page_size if longest_page_size < current_page_size,
        tokenList: List[str] = tokenize(page_data)
        with self.lock:  # Protect access to unique_urls and subdomains
            is_dup, reason = self.similarity_detector.is_duplicate_or_similar(
                defragged_url, page_data)
            print("IS_DUPL",is_dup)
            if is_dup:
                self.unique_urls.add(defragged_url)
                # If the page is similar increase its linkage by a lot more
                self.update_path_scores(defragged_url, 15)
                print(f"Duplicate page found: {defragged_url} - {reason}")
                return
            else:
                self.update_path_scores(defragged_url, 1)

            # ? counting the page's stop words and seeing how many UNIQUE tokens are there,
            tokenSet = set(tokenList)
            non_stop_words = sum(
                1 for token in tokenSet if token not in IGNORED_TOKENS)
            total_tokens = len(tokenSet)
            if total_tokens > 0:
                non_stopword_ratio = non_stop_words / total_tokens
                # Adjust threshold as needed
                # zipfs law since stop words are more occuring so higher rank so probability fo seeing them more
                if non_stopword_ratio > 0.99:
                    new_tokens = sum(1 for token in tokenSet if token not in self.word_count)
                    new_tokens_ratio = new_tokens / total_tokens
                    adaptive_threshold = self.adjust_new_tokens_ratio_threshold()
                    # heaps law to combat adding suspicous pages since new words should occur this often
                    if new_tokens_ratio > adaptive_threshold:
                        with open("list_of_english_words.txt") as file:
                            words = set(tokenize(file.read()))
                            english_words = sum(1 for token in tokenSet if token in words)
                            token_english_ratio = english_words/total_tokens
                            if (token_english_ratio < 0.7):
                                print(
                                    f"Flagging {defragged_url} as suspicious: High stopword ratio or low token count")
                                return

            self.increment_word_count(tokenList)
            self.check_longest_page(defragged_url, page_data, tokenList)
            self.update_path_scores(defragged_url)
            self.unique_urls.add(defragged_url)
            if subdomain := get_subdomain(defragged_url):
                for domain in self.subdomains:
                    if domain in defragged_url:
                        self.subdomains[domain].add(subdomain)
                        break

    def get_top_50(self):
        with self.lock:
            return sorted(self.word_count.items(), key=lambda x: x[1], reverse=True)[:50]

    def save_state(self):
        """
        Saves the current state of the crawler to a JSON file.
        """
        with self.lock:
            state = {
                "unique_urls": list(self.unique_urls),
                "longest_page_url": self.longest_page_url,
                "longest_page_size": self.longest_page_size,
                "word_count": self.word_count,
                "subdomains": {k: list(v) for k, v in self.subdomains.items()},
                "path_scores": self.path_scores
            }

            with open("crawler_state.json", "w", encoding="utf-8") as f:
                json.dump(state, f, indent=4)

    def load_state(self):
        """
        Loads the crawler state from a JSON file.
        """
        try:
            with open("crawler_state.json", "r", encoding="utf-8") as f:
                state = json.load(f)
            with self.lock:
                self.unique_urls = set(state["unique_urls"])
                self.longest_page_url = state["longest_page_url"]
                self.longest_page_size = state["longest_page_size"]
                self.word_count = state["word_count"]
                self.subdomains = {k: set(v)
                                   for k, v in state["subdomains"].items()}
                self.path_scores = state["path_scores"]

        except FileNotFoundError:
            print("No saved state found.")


def get_subdomain(url: str) -> Optional[str]:
    """
    Extracts the subdomain from a given URL.
    This function parses a URL and extracts the subdomain portion, if it exists.
    The subdomain is defined as all parts of the hostname before the second-level domain (SLD)
    and top-level domain (TLD).
    Examples:
        mail.google.com       -> mail: Subdomain, google: SLD, com: TLD
        www.bbc.co.uk        -> www: Subdomain, bbc: SLD, co: , uk: TLD
        blog.engineering.twitter.com -> blog.engineering
    """
    parsed_url = urlparse(url)
    hostname = parsed_url.hostname
    if not hostname:
        return None
    # There is no subdomain or the URL is doesn't belong to ics.uci.edu
    if hostname:
        parts = hostname.split(".")
        if len(parts) > 2:  # Check if there are at least three parts (subdomain, SLD second level domain , TLD Top Level Domain)
            subdomain = parts[0]
            return subdomain
    return None
