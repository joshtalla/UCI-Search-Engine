import logging
from threading import RLock
from time import sleep, time
from urllib.parse import urlparse
from typing import Optional

UCIDomains = ("ics.uci.edu", "cs.uci.edu",
              "informatics.uci.edu", "stat.uci.edu")


def get_UCIDomain(url: str) -> Optional[str]:
    for domain in UCIDomains:
        if domain in url:
            return domain
    return None


class DomainTimer:
    """Timer for each domain to see if the domain is ready to be hit again"""
    def __init__(self, delay: int):
        self.last_request_time = 0.0
        self.delay = delay

    def ready(self) -> bool:
        return time() - self.last_request_time >= self.delay

    def update(self) -> None:
        self.last_request_time = time()


class Timer:
    def __init__(self, lock: RLock, delay: int = 5):
        """Global timer shared by all threads to see if the domain can be hit yet"""
        self.domain_timers = {domain: DomainTimer(delay) for domain in UCIDomains}
        self.lock = lock
        self.delay = delay

    def check_and_delay(self, url: str):
        try:
            hostname = urlparse(url).hostname
            if domain := get_UCIDomain(hostname):
                with self.lock:
                    timer = self.domain_timers[domain]
                    while not timer.ready():
                        sleep(self.delay)
                    timer.update()
        except Exception as e:
            logging.error(f"Error in check_and_delay for {url}: {e}")