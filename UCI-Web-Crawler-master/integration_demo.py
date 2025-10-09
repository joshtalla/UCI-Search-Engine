# Integration example script - demonstrates crawler to Python search engine workflow
import os
import sys
import json
import logging
from pathlib import Path

# Add paths for imports
sys.path.insert(0, '../python/src')
sys.path.insert(0, '.')

def setup_logging():
    """Set up basic logging"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    return logging.getLogger(__name__)

def test_python_integration():
    """Test if Python search engine modules are available"""
    logger = logging.getLogger(__name__)
    
    try:
        # Test Python module imports
        import indexer
        import tokenizer
        from similarity import SimilarityDetector
        
        logger.info("✓ All Python search engine modules are available")
        
        # Test basic functionality
        tokenizer_instance = tokenizer.Tokenizer()
        tokens = tokenizer_instance.tokenize("This is a test document.")
        logger.info(f"✓ Tokenizer working: {len(tokens)} tokens generated")
        
        # Test indexer
        index = indexer.InvertedIndex()
        token_count = index.add_document("This is a test document for indexing.")
        logger.info(f"✓ Indexer working: {token_count} tokens indexed")
        
        # Test similarity detector
        sim_detector = SimilarityDetector()
        is_dup, reason = sim_detector.is_duplicate_or_similar("test_url", "This is test content.")
        logger.info(f"✓ Similarity detector working: duplicate={is_dup}")
        
        return True
        
    except ImportError as e:
        logger.error(f"✗ Python module import failed: {e}")
        return False
    except Exception as e:
        logger.error(f"✗ Python integration test failed: {e}")
        return False

def test_crawler_config():
    """Test enhanced crawler configuration"""
    logger = logging.getLogger(__name__)
    
    try:
        from enhanced_config import EnhancedConfig
        
        # Test config creation
        config = EnhancedConfig("test_config.ini")
        logger.info("✓ Enhanced configuration created")
        
        # Test Python config
        python_config = config.get_python_config()
        logger.info(f"✓ Python integration config: enabled={python_config['enabled']}")
        
        # Cleanup test config
        if os.path.exists("test_config.ini"):
            os.remove("test_config.ini")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Crawler configuration test failed: {e}")
        return False

def test_python_connector():
    """Test Python search connector"""
    logger = logging.getLogger(__name__)
    
    try:
        from python_connector import PythonSearchConnector
        
        # Test connector creation
        python_config = {
            'enabled': True,
            'search_path': '../python/src',
            'auto_index': True,
            'batch_size': 10,
            'index_format': 'json',
            'real_time_indexing': False
        }
        
        connector = PythonSearchConnector(python_config, logger)
        logger.info(f"✓ Python connector created: enabled={connector.is_enabled()}")
        
        if connector.is_enabled():
            # Test adding a document
            success = connector.add_document(
                "http://test.example.com",
                "This is test content for the search engine integration.",
                {"title": "Test Document", "domain": "test.example.com"}
            )
            logger.info(f"✓ Document added: success={success}")
            
            # Test statistics
            stats = connector.get_stats()
            logger.info(f"✓ Connector stats: {stats}")
            
            # Finalize
            connector.finalize()
            logger.info("✓ Connector finalized")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Python connector test failed: {e}")
        return False

def run_integration_demo():
    """Run a complete integration demonstration"""
    logger = logging.getLogger(__name__)
    
    logger.info("🚀 Starting Enhanced Crawler Integration Demo")
    logger.info("=" * 50)
    
    # Test 1: Python Integration
    logger.info("Test 1: Python Search Engine Integration")
    if test_python_integration():
        logger.info("✅ Python integration test PASSED")
    else:
        logger.error("❌ Python integration test FAILED")
        return False
    
    logger.info("")
    
    # Test 2: Crawler Configuration
    logger.info("Test 2: Enhanced Crawler Configuration")
    if test_crawler_config():
        logger.info("✅ Configuration test PASSED")
    else:
        logger.error("❌ Configuration test FAILED")
        return False
    
    logger.info("")
    
    # Test 3: Python Connector
    logger.info("Test 3: Python Search Connector")
    if test_python_connector():
        logger.info("✅ Connector test PASSED")
    else:
        logger.error("❌ Connector test FAILED")
        return False
    
    logger.info("")
    logger.info("🎉 All integration tests PASSED!")
    logger.info("=" * 50)
    
    # Provide next steps
    logger.info("Next Steps:")
    logger.info("1. Configure enhanced_config.ini for your needs")
    logger.info("2. Enable Python integration: [PYTHON_INTEGRATION] ENABLED = true")
    logger.info("3. Run: python enhanced_launch.py --python_integration")
    logger.info("4. Monitor crawler.log for progress")
    
    return True

def create_sample_config():
    """Create a sample configuration file"""
    logger = logging.getLogger(__name__)
    
    sample_config = """# Sample Enhanced Crawler Configuration
[IDENTIFICATION]
USERAGENT = Enhanced IR Crawler Demo v1.0

[CONNECTION]
HOST = styx.ics.uci.edu
PORT = 9000

[CRAWLER]
SEEDURL = https://www.ics.uci.edu,https://www.cs.uci.edu
POLITENESS = 1.0
MAX_PAGES = 100
RESPECT_ROBOTS_TXT = true
MAX_DEPTH = 5

[LOCAL PROPERTIES]
SAVE = demo_frontier.shelve
THREADCOUNT = 2
OUTPUT_DIR = ./demo_crawled_data
LOG_LEVEL = INFO

[PYTHON_INTEGRATION]
ENABLED = true
PYTHON_SEARCH_PATH = ../python/src
AUTO_INDEX = true
BATCH_SIZE = 50
INDEX_FORMAT = json
REAL_TIME_INDEXING = false

[QUALITY_CONTROL]
MIN_CONTENT_LENGTH = 100
MAX_CONTENT_LENGTH = 100000
DUPLICATE_DETECTION = true
LANGUAGE_FILTER = en
CONTENT_TYPE_FILTER = text/html,application/xhtml+xml
"""
    
    with open("sample_enhanced_config.ini", "w") as f:
        f.write(sample_config)
    
    logger.info("📝 Created sample_enhanced_config.ini")
    logger.info("   You can use this as a starting point for your configuration")

if __name__ == "__main__":
    logger = setup_logging()
    
    print("Enhanced UCI Web Crawler - Integration Demo")
    print("==========================================")
    print()
    
    # Run the demo
    success = run_integration_demo()
    
    if success:
        print()
        create_sample_config()
        print()
        print("Demo completed successfully! 🎉")
        print("Ready to start crawling with Python integration.")
    else:
        print()
        print("Demo failed. Please check the error messages above.")
        print("Make sure all dependencies are installed and paths are correct.")
    
    print()
    print("For more information, see ENHANCED_README.md")