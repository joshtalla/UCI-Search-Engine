# Enhanced crawler launcher with Python integration
import sys
import os
import logging
from argparse import ArgumentParser
from configparser import ConfigParser
from typing import Optional

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from enhanced_config import EnhancedConfig
from python_connector import PythonSearchConnector
from utils.server_registration import get_cache_server
from utils.config import Config
from crawler import Crawler


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """Set up logging configuration"""
    level = getattr(logging, log_level.upper(), logging.INFO)
    
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('crawler.log', encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    return logging.getLogger(__name__)


def create_python_connector(config: EnhancedConfig, logger: logging.Logger) -> Optional[PythonSearchConnector]:
    """Create Python search connector if enabled"""
    python_config = config.get_python_config()
    
    if not python_config['enabled']:
        logger.info("Python integration is disabled")
        return None
    
    try:
        connector = PythonSearchConnector(python_config, logger)
        if connector.is_enabled():
            logger.info("Python search connector initialized successfully")
            return connector
        else:
            logger.warning("Python search connector failed to initialize")
            return None
    except Exception as e:
        logger.error(f"Error creating Python connector: {e}")
        return None


def main():
    """Enhanced main function with improved configuration and Python integration"""
    parser = ArgumentParser(description="Enhanced UCI Web Crawler with Python Integration")
    parser.add_argument("--restart", action="store_true", default=False,
                       help="Restart crawler from beginning")
    parser.add_argument("--config_file", type=str, default="enhanced_config.ini",
                       help="Path to configuration file")
    parser.add_argument("--log_level", type=str, default="INFO",
                       choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                       help="Logging level")
    parser.add_argument("--python_integration", action="store_true", default=False,
                       help="Force enable Python integration")
    parser.add_argument("--disable_python", action="store_true", default=False,
                       help="Force disable Python integration")
    parser.add_argument("--dry_run", action="store_true", default=False,
                       help="Run in dry-run mode (no actual crawling)")
    
    args = parser.parse_args()
    
    # Set up logging
    logger = setup_logging(args.log_level)
    logger.info("Starting Enhanced UCI Web Crawler")
    
    try:
        # Load enhanced configuration
        enhanced_config = EnhancedConfig(args.config_file)
        
        # Override Python integration settings from command line
        if args.python_integration:
            enhanced_config.update_config('PYTHON_INTEGRATION', 'ENABLED', 'true')
        elif args.disable_python:
            enhanced_config.update_config('PYTHON_INTEGRATION', 'ENABLED', 'false')
        
        # Display configuration summary
        logger.info("Configuration Summary:")
        logger.info(f"  Max pages: {enhanced_config.max_pages}")
        logger.info(f"  Thread count: {enhanced_config.thread_count}")
        logger.info(f"  Politeness delay: {enhanced_config.politeness_delay}s")
        logger.info(f"  Python integration: {enhanced_config.python_integration_enabled}")
        logger.info(f"  Output directory: {enhanced_config.output_dir}")
        
        if args.dry_run:
            logger.info("DRY RUN MODE - No actual crawling will be performed")
            return
        
        # Create Python connector
        python_connector = create_python_connector(enhanced_config, logger)
        
        # Create legacy config for compatibility with existing crawler
        legacy_config = create_legacy_config(enhanced_config)
        cache_server = get_cache_server(legacy_config, args.restart)
        legacy_config.cache_server = cache_server
        
        # Store Python connector in config for access by workers
        legacy_config.python_connector = python_connector
        
        # Create and start crawler
        crawler = Crawler(legacy_config, args.restart)
        
        logger.info("Starting crawler...")
        crawler.start()
        
        # Finalize Python connector
        if python_connector:
            logger.info("Finalizing Python integration...")
            python_connector.finalize()
            stats = python_connector.get_stats()
            logger.info(f"Python integration stats: {stats}")
        
        logger.info("Crawler completed successfully")
        
    except KeyboardInterrupt:
        logger.info("Crawler interrupted by user")
        if python_connector:
            python_connector.finalize()
    except Exception as e:
        logger.error(f"Error running crawler: {e}")
        if python_connector:
            python_connector.finalize()
        raise


def create_legacy_config(enhanced_config: EnhancedConfig) -> Config:
    """Create legacy config object for compatibility"""
    # Create a temporary config parser with legacy format
    legacy_parser = ConfigParser()
    
    # Add sections
    legacy_parser.add_section('IDENTIFICATION')
    legacy_parser.set('IDENTIFICATION', 'USERAGENT', enhanced_config.user_agent)
    
    legacy_parser.add_section('CONNECTION')
    legacy_parser.set('CONNECTION', 'HOST', enhanced_config.host)
    legacy_parser.set('CONNECTION', 'PORT', str(enhanced_config.port))
    
    legacy_parser.add_section('CRAWLER')
    legacy_parser.set('CRAWLER', 'SEEDURL', ','.join(enhanced_config.seed_urls))
    legacy_parser.set('CRAWLER', 'POLITENESS', str(enhanced_config.politeness_delay))
    
    legacy_parser.add_section('LOCAL PROPERTIES')
    legacy_parser.set('LOCAL PROPERTIES', 'SAVE', enhanced_config.save_file)
    legacy_parser.set('LOCAL PROPERTIES', 'THREADCOUNT', str(enhanced_config.thread_count))
    
    # Create legacy config
    legacy_config = Config(legacy_parser)
    
    # Add enhanced config reference
    legacy_config.enhanced_config = enhanced_config
    
    return legacy_config


if __name__ == "__main__":
    main()