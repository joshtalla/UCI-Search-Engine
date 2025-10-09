# Enhanced crawler configuration with Python integration support
import os
from configparser import ConfigParser
from typing import Optional, Dict, Any
import json

class EnhancedConfig:
    """Enhanced configuration class with Python integration support"""
    
    def __init__(self, config_file: str = "enhanced_config.ini"):
        self.config_file = config_file
        self.config = ConfigParser()
        self.config.read(config_file)
        
        # Create default config if it doesn't exist
        if not os.path.exists(config_file):
            self._create_default_config()
        
        self.load_config()
    
    def _create_default_config(self):
        """Create a default configuration file"""
        default_config = {
            'IDENTIFICATION': {
                'USERAGENT': 'Enhanced IR Crawler v2.0'
            },
            'CONNECTION': {
                'HOST': 'styx.ics.uci.edu',
                'PORT': '9000'
            },
            'CRAWLER': {
                'SEEDURL': 'https://www.ics.uci.edu,https://www.cs.uci.edu,https://www.informatics.uci.edu,https://www.stat.uci.edu',
                'POLITENESS': '0.5',
                'MAX_PAGES': '10000',
                'RESPECT_ROBOTS_TXT': 'true',
                'MAX_DEPTH': '20'
            },
            'LOCAL PROPERTIES': {
                'SAVE': 'enhanced_frontier.shelve',
                'THREADCOUNT': '4',
                'OUTPUT_DIR': './crawled_data',
                'LOG_LEVEL': 'INFO'
            },
            'PYTHON_INTEGRATION': {
                'ENABLED': 'false',
                'PYTHON_SEARCH_PATH': '../python/src',
                'AUTO_INDEX': 'false',
                'BATCH_SIZE': '1000',
                'INDEX_FORMAT': 'json',
                'REAL_TIME_INDEXING': 'false'
            },
            'QUALITY_CONTROL': {
                'MIN_CONTENT_LENGTH': '100',
                'MAX_CONTENT_LENGTH': '1000000',
                'DUPLICATE_DETECTION': 'true',
                'LANGUAGE_FILTER': 'en',
                'CONTENT_TYPE_FILTER': 'text/html,application/xhtml+xml'
            }
        }
        
        for section, options in default_config.items():
            self.config.add_section(section)
            for key, value in options.items():
                self.config.set(section, key, value)
        
        with open(self.config_file, 'w') as f:
            self.config.write(f)
    
    def load_config(self):
        """Load configuration values into class attributes"""
        # Basic crawler settings
        self.user_agent = self.config.get('IDENTIFICATION', 'USERAGENT')
        self.host = self.config.get('CONNECTION', 'HOST')
        self.port = self.config.getint('CONNECTION', 'PORT')
        
        # Crawler behavior
        self.seed_urls = [url.strip() for url in self.config.get('CRAWLER', 'SEEDURL').split(',')]
        self.politeness_delay = self.config.getfloat('CRAWLER', 'POLITENESS')
        self.max_pages = self.config.getint('CRAWLER', 'MAX_PAGES')
        self.respect_robots = self.config.getboolean('CRAWLER', 'RESPECT_ROBOTS_TXT')
        self.max_depth = self.config.getint('CRAWLER', 'MAX_DEPTH')
        
        # Local properties
        self.save_file = self.config.get('LOCAL PROPERTIES', 'SAVE')
        self.thread_count = self.config.getint('LOCAL PROPERTIES', 'THREADCOUNT')
        self.output_dir = self.config.get('LOCAL PROPERTIES', 'OUTPUT_DIR')
        self.log_level = self.config.get('LOCAL PROPERTIES', 'LOG_LEVEL')
        
        # Python integration
        self.python_integration_enabled = self.config.getboolean('PYTHON_INTEGRATION', 'ENABLED')
        self.python_search_path = self.config.get('PYTHON_INTEGRATION', 'PYTHON_SEARCH_PATH')
        self.auto_index = self.config.getboolean('PYTHON_INTEGRATION', 'AUTO_INDEX')
        self.batch_size = self.config.getint('PYTHON_INTEGRATION', 'BATCH_SIZE')
        self.index_format = self.config.get('PYTHON_INTEGRATION', 'INDEX_FORMAT')
        self.real_time_indexing = self.config.getboolean('PYTHON_INTEGRATION', 'REAL_TIME_INDEXING')
        
        # Quality control
        self.min_content_length = self.config.getint('QUALITY_CONTROL', 'MIN_CONTENT_LENGTH')
        self.max_content_length = self.config.getint('QUALITY_CONTROL', 'MAX_CONTENT_LENGTH')
        self.duplicate_detection = self.config.getboolean('QUALITY_CONTROL', 'DUPLICATE_DETECTION')
        self.language_filter = self.config.get('QUALITY_CONTROL', 'LANGUAGE_FILTER')
        self.content_type_filter = [ct.strip() for ct in self.config.get('QUALITY_CONTROL', 'CONTENT_TYPE_FILTER').split(',')]
        
        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)
    
    def get_python_config(self) -> Dict[str, Any]:
        """Get Python integration specific configuration"""
        return {
            'enabled': self.python_integration_enabled,
            'search_path': self.python_search_path,
            'auto_index': self.auto_index,
            'batch_size': self.batch_size,
            'index_format': self.index_format,
            'real_time_indexing': self.real_time_indexing
        }
    
    def update_config(self, section: str, key: str, value: str):
        """Update a configuration value"""
        self.config.set(section, key, value)
        with open(self.config_file, 'w') as f:
            self.config.write(f)
        self.load_config()  # Reload to update class attributes
    
    def export_config(self, filename: str):
        """Export current configuration to a JSON file"""
        config_dict = {}
        for section in self.config.sections():
            config_dict[section] = dict(self.config.items(section))
        
        with open(filename, 'w') as f:
            json.dump(config_dict, f, indent=4)