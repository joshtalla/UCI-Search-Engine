# Constants used across the search engine application
import os

# File paths
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
DEV_PATH = "../developer/DEV"
PHONEBOOK_PATH = os.path.join(SRC_DIR, "phonebook.json")
INDEXES_PATH = os.path.join(SRC_DIR, "indexes")
OUTPUT_DIR = os.path.join(SRC_DIR, "merged_indexes")

# Batch processing
BATCH_SIZE = 5000
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB in bytes

# Similarity detection
WORD_NGRAM_SIZE = 2
WORD_SIMILARITY_THRESHOLD = 0.75
SIMHASH_BIT_SIZE = 64
HAMMING_DISTANCE_THRESHOLD = 3

# Search engine
TOTAL_DOCUMENT_COUNT = 40157  # Replace with the actual total document count
MAX_SEARCH_RESULTS = 5

# File validation
VALID_EXTENSIONS = {".txt", ".html", ".htm", ".md", ".xml", ".xhtml", ".xhtm", ".xht"}
HTML_TAGS = ("html", "body", "meta", "<p", "txt", "text")
IMPORTANT_HTML_TAGS = ['b', 'strong', 'h1', 'h2', 'h3', 'title']
IMPORTANT_TEXT_MULTIPLIER = 5

# API configuration
API_HOST = "127.0.0.1"
API_PORT = 3000

# Logging
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'