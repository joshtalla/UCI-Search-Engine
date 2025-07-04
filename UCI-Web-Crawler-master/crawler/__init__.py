# filepath: /c:/Users/Priya/Downloads/121/cs121_A2Crawler/crawler/__init__.py
import time
from utils import get_logger
from crawler.frontier import Frontier
from crawler.worker import Worker
from data_extraction import DataExtraction  # Import DataExtraction
import threading
from politeness import Timer


class Crawler(object):
    def __init__(self, config, restart):
        self.config = config
        self.logger = get_logger("CRAWLER")
        self.shared_lock = threading.RLock()  # Create a shared lock, to prevent read and writes overlapping
        self.frontier = Frontier(
            config, restart, self.shared_lock)  # Pass the lock
        # Create DataExtraction with the lock
        self.data_extraction = DataExtraction(self.shared_lock, self.config, self.logger)
        self.workers = list()
        self.timer = Timer(self.shared_lock)
    # Add a shared lock to the constructor of the Crawler class
    def start_async(self):
        for worker_id in range(self.config.threads_count):
            self.workers.append(Worker(worker_id, self.config, self.frontier,
                   self.data_extraction, self.timer))
            time.sleep(1)
        for worker in self.workers:
            worker.start()

    def start(self):
        self.start_async()
        self.join()

    def join(self):
        for worker in self.workers:
            worker.join()
