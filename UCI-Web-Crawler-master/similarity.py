import hashlib
MIN_CONTENT_LENGTH = 500  # Minimum - adjustable
MAX_CONTENT_LENGTH = 1_000_000  # Maximum - adjustable
WORD_NGRAM_SIZE = 2  # Size of word n-grams (bigrams)
WORD_SIMILARITY_THRESHOLD = 0.75  # More lenient for word similarity
SIMHASH_BIT_SIZE = 64 # Size of the simhash in bits

# * Understanding from https://zlib.net/crc_v3.txt, https://en.wikipedia.org/wiki/Cyclic_redundancy_check#CRCs_and_data_integrity
# by treating the data as a large binary number, in crc32, the data is divided by the polynomial (chosen by us/standard) and the remainder is the CRC (for W of 16 bits, 1/2^15 chance of error(a collision by %))
# We perform a divide across the bits of the data, and the remainder is the CRC, which is then XORed with the next byte of data (kinda like subtracting the remainder from the data)
# The polynomial is then XORed with the remainder if the highest bit of the remainder is 1, and the remainder is shifted right by 1 (kinda like dividing by 2)
# The remainder is then masked to the width of the CRC (to prevent overflow), and the process is repeated for each byte of data
# The final remainder is the CRC, which is then returned
def python_crc32(data: str):
    # we use the CRC-32 polynomial for the CRC calculation
    # crc = Width of the CRC (actual position of the highest bit)
    crc32_polynomial = 0x04c11db7
    # crc32_polynomial = 0x04c11db7: 0000 0100 1100 0001 0001 1101 1011 0111
    data = data.encode("utf-8")
    if len(data) < 1024*5:
        print("Warning: Data is too small for CRC32 calculation")
    # crc is masked to 32 bits just incase
    crc = 0x00000000
    # Divide the data by the polynomial and the remainder is the CRC
    for byte in data:
        # Each byte is XORed with the CRC
        crc ^= byte
        for _ in range(8):
            # The polynomial is XORed with the remainder if the highest bit of the remainder is 1 else if 0, the remainder is shifted right by 1
            crc = (crc >> 1) ^ (crc32_polynomial if crc & 1 else 0)
    return crc

def calculate_checksum(text: str) -> int:
    """Simple rolling checksum implementation"""
    checksum = 0
    for i, char in enumerate(text):
        # Use hashlib for each position-weighted character
        hash_input = f"{char}{i}".encode('utf-8')
        char_hash = int(hashlib.md5(hash_input).hexdigest(), 16)
        checksum = (checksum + char_hash) & 0xFFFFFFFF
    return checksum

def generate_word_ngrams(text: str, n: int) -> set[str]:
    """Generate word-level n-grams from text"""
    words = text.split()
    if len(words) < n:
        return set()
    return {' '.join(words[i:i+n]) for i in range(len(words) - n + 1)}

def generate_fingerprint(vector: list[int], bit_size: int = SIMHASH_BIT_SIZE) -> int:
    """Generate a fingerprint from a vector of integers"""
    fingerprint = 0
    for i in range(bit_size):
        if vector[i] > 0:
            fingerprint |= 1 << i
    return fingerprint

def simhash(text: str, bit_size: int = SIMHASH_BIT_SIZE) -> int:
    """Generate simhash signature from text"""
    vector = [0] * bit_size
    ngrams = generate_word_ngrams(text, WORD_NGRAM_SIZE)
    for ngram in ngrams:
        hash_value = int(hashlib.md5(ngram.encode('utf-8')).hexdigest(), 16)
        for i in range(bit_size):
            bit = (hash_value >> i) & 1
            vector[i] += 1 if bit == 1 else -1
    return generate_fingerprint(vector, bit_size)

def hamming_distance(hash1: int, hash2: int) -> int:
    """Calculate Hamming distance between two hashes"""
    return bin(hash1 ^ hash2).count('1')

class SimilarityDetector:
    """
    Detects duplicate or similar pages based on content
    """
    def __init__(self):
        # Storage for checksums and n-grams
        self.seen_checksums = set()
        self.page_simhashes = {}  # url -> set of word n-grams

    def clean_text(self, text: str) -> str:
        """Remove excess whitespace and normalize text"""
        text = ' '.join(text.strip().split())
        return text.lower()

    def calculate_similarity(self, ngrams1: set, ngrams2: set) -> float:
        """Calculate Jaccard similarity between two n-gram sets"""
        if not ngrams1 or not ngrams2:
            return 0.0
        intersection = len(ngrams1 & ngrams2)
        union = len(ngrams1 | ngrams2)
        return intersection / union if union > 0 else 0.0

    def is_duplicate_or_similar(self, url: str, text: str) -> tuple[bool, str]:
        """
        Check if page is duplicate or too similar using word n-grams
        """
        # Clean and check content length
        clean_text = self.clean_text(text)
        if len(clean_text) < MIN_CONTENT_LENGTH:
            return True, "insufficient_content"
        if len(clean_text) > MAX_CONTENT_LENGTH:
            clean_text = clean_text[:MAX_CONTENT_LENGTH]
        # Check exact duplicates using checksum
        checksum = python_crc32(clean_text)
        if checksum in self.seen_checksums:
            return True, "exact_duplicate"
        # Generate simhash signature
        simhash_value = simhash(clean_text)
        # Check word-level similarity
        for page_url, s_hash in self.page_simhashes.items():
            if hamming_distance(simhash_value, s_hash) < 3:
                return True, f"similar: {page_url}"

        # Store new page info
        self.seen_checksums.add(checksum)
        self.page_simhashes[url] = simhash_value
        return False, "unique"
