# Enhanced UCI Web Crawler with Python Integration

## Overview

This enhanced web crawler extends the original UCI crawler with improved error handling, better performance, and optional integration with the Python search engine. The system provides a robust, configurable solution for crawling and indexing web content.

## Key Features

### 🚀 Enhanced Performance
- **Better Error Handling**: Comprehensive exception handling throughout the system
- **Quality Control**: Content quality checks and filtering
- **Configurable Limits**: Customizable crawling parameters
- **Statistics Tracking**: Detailed performance metrics

### 🔗 Python Integration
- **Optional Integration**: Seamlessly connect with the Python search engine
- **Real-time Indexing**: Index content as it's crawled
- **Batch Processing**: Efficient batch-based document processing
- **Flexible Output**: Support for JSON and direct indexing formats

### ⚙️ Advanced Configuration
- **Enhanced Config**: Extended configuration options
- **Command Line Controls**: Rich CLI interface
- **Environment Support**: Development and production configurations
- **Legacy Compatibility**: Works with existing crawler infrastructure

## Installation & Setup

### Prerequisites

```bash
# Python dependencies
pip install beautifulsoup4 requests urllib3

# For Python integration (optional)
pip install nltk fastapi pydantic uvicorn
```

### Basic Setup

1. **Configure the Crawler**:
   ```bash
   cd UCI-Web-Crawler-master
   python enhanced_launch.py --help
   ```

2. **Create Configuration**:
   The enhanced configuration file (`enhanced_config.ini`) will be created automatically on first run with sensible defaults.

## Configuration Options

### Basic Crawler Settings
```ini
[CRAWLER]
SEEDURL = https://www.ics.uci.edu,https://www.cs.uci.edu
POLITENESS = 0.5
MAX_PAGES = 10000
RESPECT_ROBOTS_TXT = true
MAX_DEPTH = 20
```

### Python Integration Settings
```ini
[PYTHON_INTEGRATION]
ENABLED = false                    # Enable/disable Python integration
PYTHON_SEARCH_PATH = ../python/src # Path to Python search engine
AUTO_INDEX = false                 # Automatically index crawled content
BATCH_SIZE = 1000                  # Documents per batch
INDEX_FORMAT = json                # Output format (json/direct)
REAL_TIME_INDEXING = false         # Process documents immediately
```

### Quality Control Settings
```ini
[QUALITY_CONTROL]
MIN_CONTENT_LENGTH = 100           # Minimum content length
MAX_CONTENT_LENGTH = 1000000       # Maximum content length
DUPLICATE_DETECTION = true         # Enable duplicate detection
LANGUAGE_FILTER = en               # Language filtering
CONTENT_TYPE_FILTER = text/html,application/xhtml+xml
```

## Usage Examples

### Basic Crawling
```bash
# Start basic crawling
python enhanced_launch.py

# Restart from beginning
python enhanced_launch.py --restart

# Use custom config
python enhanced_launch.py --config_file my_config.ini
```

### With Python Integration
```bash
# Enable Python integration
python enhanced_launch.py --python_integration

# Real-time indexing
# First, edit enhanced_config.ini:
# [PYTHON_INTEGRATION]
# ENABLED = true
# REAL_TIME_INDEXING = true

python enhanced_launch.py
```

### Advanced Usage
```bash
# Debug mode with verbose logging
python enhanced_launch.py --log_level DEBUG

# Dry run (test configuration without crawling)
python enhanced_launch.py --dry_run

# Force disable Python integration
python enhanced_launch.py --disable_python
```

## Python Integration Guide

### Setting Up Integration

1. **Prepare Python Search Engine**:
   ```bash
   cd python/src
   # Ensure all Python search modules are working
   python -c "import indexer, tokenizer, similarity; print('All modules available')"
   ```

2. **Configure Integration**:
   ```ini
   [PYTHON_INTEGRATION]
   ENABLED = true
   PYTHON_SEARCH_PATH = ../python/src
   AUTO_INDEX = true
   BATCH_SIZE = 500
   INDEX_FORMAT = json
   REAL_TIME_INDEXING = false
   ```

3. **Run Integrated Crawler**:
   ```bash
   python enhanced_launch.py --python_integration
   ```

### Integration Modes

#### JSON Mode (Recommended)
- Saves crawled documents as JSON files compatible with Python search engine
- Documents stored in `crawled_data/batch_X/` directories
- Each batch includes a manifest file with metadata

#### Direct Mode
- Directly integrates with Python indexer module
- Creates inverted indexes in real-time
- Stores indexes in Python search engine's index directory

### Output Structure (JSON Mode)
```
crawled_data/
├── batch_0/
│   ├── doc_0_0.json
│   ├── doc_0_1.json
│   └── manifest.json
├── batch_1/
│   ├── doc_1_0.json
│   ├── doc_1_1.json
│   └── manifest.json
```

Each document JSON contains:
```json
{
  "url": "https://example.com/page.html",
  "content": "Page text content...",
  "encoding": "utf-8",
  "metadata": {
    "title": "Page Title",
    "status_code": 200,
    "content_type": "text/html",
    "content_length": 1234,
    "domain": "example.com"
  },
  "crawl_timestamp": "2025-10-09T12:00:00"
}
```

## API Reference

### EnhancedConfig Class
```python
from enhanced_config import EnhancedConfig

config = EnhancedConfig("my_config.ini")
print(config.python_integration_enabled)
config.update_config('PYTHON_INTEGRATION', 'ENABLED', 'true')
```

### PythonSearchConnector Class
```python
from python_connector import PythonSearchConnector

# Initialize connector
python_config = {
    'enabled': True,
    'search_path': '../python/src',
    'batch_size': 1000,
    'index_format': 'json'
}
connector = PythonSearchConnector(python_config)

# Add documents
success = connector.add_document(url, content, metadata)

# Get statistics
stats = connector.get_stats()
print(f"Processed {stats['batches_processed']} batches")

# Finalize
connector.finalize()
```

### EnhancedScraper Class
```python
from enhanced_scraper import EnhancedScraper
from python_connector import PythonSearchConnector

connector = PythonSearchConnector(python_config)
scraper = EnhancedScraper(python_connector=connector)

# Process URL
links = scraper.scrape(url, response, data_extraction, timer)

# Get statistics
stats = scraper.get_stats()
print(f"Success rate: {stats['success_rate']}")
```

## Monitoring & Debugging

### Log Files
- `crawler.log`: Main crawler log with timestamps
- Console output with configurable log levels

### Statistics
The enhanced crawler provides detailed statistics:
- Success/error rates
- Content quality metrics
- Python integration statistics
- Processing performance

### Common Issues

1. **Python Integration Not Working**:
   ```bash
   # Check Python path
   python enhanced_launch.py --dry_run --python_integration
   
   # Verify Python modules
   cd ../python/src
   python -c "import indexer; print('OK')"
   ```

2. **Permission Errors**:
   ```bash
   # Ensure output directories are writable
   chmod 755 crawled_data/
   ```

3. **Memory Issues**:
   ```ini
   # Reduce batch size in config
   [PYTHON_INTEGRATION]
   BATCH_SIZE = 100
   REAL_TIME_INDEXING = true
   ```

## Performance Tuning

### For High-Volume Crawling
```ini
[LOCAL PROPERTIES]
THREADCOUNT = 8

[CRAWLER]
POLITENESS = 0.3
MAX_PAGES = 50000

[PYTHON_INTEGRATION]
BATCH_SIZE = 2000
REAL_TIME_INDEXING = false
```

### For Real-Time Processing
```ini
[PYTHON_INTEGRATION]
BATCH_SIZE = 100
REAL_TIME_INDEXING = true
INDEX_FORMAT = json

[QUALITY_CONTROL]
MIN_CONTENT_LENGTH = 200
```

### For Memory-Constrained Environments
```ini
[LOCAL PROPERTIES]
THREADCOUNT = 2

[PYTHON_INTEGRATION]
BATCH_SIZE = 50
REAL_TIME_INDEXING = true

[CRAWLER]
MAX_PAGES = 5000
```

## Migration from Original Crawler

### Backward Compatibility
The enhanced crawler is fully backward compatible:
```bash
# Old way still works
python launch.py --restart

# Enhanced way with same behavior
python enhanced_launch.py --restart --disable_python
```

### Migrating Configurations
1. Copy your existing `config.ini`
2. Run enhanced launcher - it will create `enhanced_config.ini`
3. Customize enhanced settings as needed
4. Use `enhanced_launch.py` going forward

## Contributing

### Adding New Features
1. Follow the existing error handling patterns
2. Add comprehensive logging
3. Update configuration options in `EnhancedConfig`
4. Add tests and documentation

### Testing
```bash
# Dry run with debug logging
python enhanced_launch.py --dry_run --log_level DEBUG

# Test Python integration
python enhanced_launch.py --python_integration --dry_run
```

## License

This enhanced crawler extends the original UCI crawler and maintains the same license terms.

## Support

For issues and questions:
1. Check the log files for error details
2. Try running with `--dry_run` and `--log_level DEBUG`
3. Verify configuration settings
4. Test Python integration separately if enabled