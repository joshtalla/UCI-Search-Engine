# Python Search Engine Connector
import os
import sys
import json
import importlib.util
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
import logging
from pathlib import Path

class PythonSearchConnector:
    """
    Connector class to interface the web crawler with the Python search engine.
    Provides functionality to automatically index crawled content and integrate
    with the existing Python search infrastructure.
    """
    
    def __init__(self, config: Dict[str, Any], logger: Optional[logging.Logger] = None):
        self.config = config
        self.logger = logger or logging.getLogger(__name__)
        self.enabled = config.get('enabled', False)
        self.search_path = config.get('search_path', '../python/src')
        self.auto_index = config.get('auto_index', False)
        self.batch_size = config.get('batch_size', 1000)
        self.index_format = config.get('index_format', 'json')
        self.real_time_indexing = config.get('real_time_indexing', False)
        
        # Document batch for processing
        self.document_batch: List[Dict[str, Any]] = []
        self.batch_counter = 0
        
        # Python modules (loaded dynamically)
        self.indexer = None
        self.tokenizer = None
        self.similarity_detector = None
        
        if self.enabled:
            self._initialize_python_modules()
    
    def _initialize_python_modules(self):
        """Initialize Python search engine modules"""
        try:
            # Add Python search path to sys.path
            abs_search_path = os.path.abspath(self.search_path)
            if abs_search_path not in sys.path:
                sys.path.insert(0, abs_search_path)
            
            # Import required modules
            try:
                import indexer
                import tokenizer
                from similarity import SimilarityDetector
                
                self.indexer_module = indexer
                self.tokenizer_module = tokenizer
                self.similarity_detector = SimilarityDetector()
                
                self.logger.info("Successfully initialized Python search engine modules")
                
            except ImportError as e:
                self.logger.error(f"Failed to import Python modules: {e}")
                self.enabled = False
                
        except Exception as e:
            self.logger.error(f"Error initializing Python modules: {e}")
            self.enabled = False
    
    def add_document(self, url: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Add a document to the indexing queue.
        
        Args:
            url: Document URL
            content: Document content (raw HTML or text)
            metadata: Optional metadata dictionary
            
        Returns:
            bool: True if document was added successfully
        """
        if not self.enabled:
            return False
        
        try:
            # Create document object
            document = {
                'url': url,
                'content': content,
                'metadata': metadata or {},
                'timestamp': datetime.now().isoformat(),
                'processed': False
            }
            
            # Check for duplicates if similarity detection is available
            if self.similarity_detector:
                is_duplicate, reason = self.similarity_detector.is_duplicate_or_similar(url, content)
                if is_duplicate:
                    self.logger.info(f"Skipping duplicate document: {url} - {reason}")
                    return False
            
            # Add to batch
            self.document_batch.append(document)
            
            # Process batch if real-time indexing is enabled or batch is full
            if self.real_time_indexing or len(self.document_batch) >= self.batch_size:
                return self._process_batch()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error adding document {url}: {e}")
            return False
    
    def _process_batch(self) -> bool:
        """Process the current batch of documents"""
        if not self.document_batch:
            return True
        
        try:
            self.logger.info(f"Processing batch of {len(self.document_batch)} documents")
            
            if self.index_format == 'json':
                success = self._save_batch_as_json()
            else:
                success = self._index_batch_directly()
            
            if success:
                self.document_batch.clear()
                self.batch_counter += 1
                self.logger.info(f"Successfully processed batch #{self.batch_counter}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error processing batch: {e}")
            return False
    
    def _save_batch_as_json(self) -> bool:
        """Save current batch as JSON files compatible with the Python search engine"""
        try:
            output_dir = Path(self.search_path).parent / "crawled_data" / f"batch_{self.batch_counter}"
            output_dir.mkdir(parents=True, exist_ok=True)
            
            for i, document in enumerate(self.document_batch):
                filename = f"doc_{self.batch_counter}_{i}.json"
                filepath = output_dir / filename
                
                # Format document for Python search engine compatibility
                formatted_doc = {
                    'url': document['url'],
                    'content': document['content'],
                    'encoding': 'utf-8',
                    'metadata': document['metadata'],
                    'crawl_timestamp': document['timestamp']
                }
                
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(formatted_doc, f, indent=2, ensure_ascii=False)
            
            # Create batch manifest
            manifest = {
                'batch_id': self.batch_counter,
                'document_count': len(self.document_batch),
                'created_at': datetime.now().isoformat(),
                'format_version': '1.0'
            }
            
            manifest_path = output_dir / "manifest.json"
            with open(manifest_path, 'w', encoding='utf-8') as f:
                json.dump(manifest, f, indent=2)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error saving batch as JSON: {e}")
            return False
    
    def _index_batch_directly(self) -> bool:
        """Index documents directly using the Python search engine"""
        try:
            if not self.indexer_module:
                self.logger.error("Indexer module not available")
                return False
            
            # Create inverted index
            inverted_index = self.indexer_module.InvertedIndex()
            
            for document in self.document_batch:
                # Extract text content from HTML if needed
                text_content = self._extract_text_content(document['content'])
                
                if text_content and len(text_content.strip()) > 0:
                    # Add document to index
                    token_count = inverted_index.add_document(text_content)
                    document['token_count'] = token_count
                    document['processed'] = True
            
            # Save the index
            self._save_inverted_index(inverted_index)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error indexing batch directly: {e}")
            return False
    
    def _extract_text_content(self, html_content: str) -> str:
        """Extract text content from HTML"""
        try:
            from bs4 import BeautifulSoup
            
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text
            text = soup.get_text()
            
            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            return text
            
        except Exception as e:
            self.logger.error(f"Error extracting text content: {e}")
            return html_content  # Return original content as fallback
    
    def _save_inverted_index(self, inverted_index):
        """Save the inverted index using the Python search engine's save module"""
        try:
            # Import save module
            save_spec = importlib.util.spec_from_file_location(
                "save", os.path.join(self.search_path, "save.py"))
            save_module = importlib.util.module_from_spec(save_spec)
            save_spec.loader.exec_module(save_module)
            
            # Save index
            output_path = os.path.join(self.search_path, "indexes", f"crawler_batch_{self.batch_counter}.txt")
            save_module.save_inverted_index(inverted_index, output_path)
            
        except Exception as e:
            self.logger.error(f"Error saving inverted index: {e}")
    
    def finalize(self) -> bool:
        """Process any remaining documents and clean up"""
        if not self.enabled:
            return True
        
        try:
            # Process remaining documents
            if self.document_batch:
                success = self._process_batch()
                if not success:
                    return False
            
            self.logger.info(f"Finalized connector. Processed {self.batch_counter} batches total.")
            return True
            
        except Exception as e:
            self.logger.error(f"Error finalizing connector: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get connector statistics"""
        return {
            'enabled': self.enabled,
            'batches_processed': self.batch_counter,
            'current_batch_size': len(self.document_batch),
            'auto_index': self.auto_index,
            'real_time_indexing': self.real_time_indexing
        }
    
    def force_process_batch(self) -> bool:
        """Force process the current batch regardless of size"""
        return self._process_batch()
    
    def clear_batch(self):
        """Clear the current document batch without processing"""
        self.document_batch.clear()
        self.logger.info("Cleared current document batch")
    
    def is_enabled(self) -> bool:
        """Check if Python integration is enabled and working"""
        return self.enabled