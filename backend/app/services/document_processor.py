import os
import logging
from typing import List, Dict, Any, Optional
from google.cloud import storage
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_google_vertexai import VertexAIEmbeddings
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain.schema import Document
import tempfile
from app.core.config import settings  # Fixed import path
import time

class DocumentProcessor:
    def __init__(self):
        self.gcs_client = None
        self.bucket = None
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
        self.embeddings = None
        self.vector_store = None
        self._initialized = False
        self._documents_loaded = False
        logging.info("Document processor initialized")

    def _lazy_init(self):
        """Initialize components when needed"""
        if self._initialized:
            return

        try:
            # Initialize GCS client
            self.gcs_client = storage.Client(project=settings.google_cloud_project_id)
            self.bucket = self.gcs_client.bucket(settings.gcs_bucket_name)
            logging.info(f"Connected to GCS bucket: {settings.gcs_bucket_name}")

            # Initialize embeddings
            self.embeddings = VertexAIEmbeddings(
                model_name=settings.vertex_ai_embedding_model,
                project=settings.google_cloud_project_id,
                location=settings.vertex_ai_location
            )
            logging.info(f"Initialized embeddings: {settings.vertex_ai_embedding_model}")

            # Initialize vector store
            self._initialize_vector_store()
            self._initialized = True
            logging.info("Document processor fully initialized")

        except Exception as e:
            logging.error(f"Failed to initialize document processor: {e}")
            # Don't raise - allow graceful degradation
            self._initialized = False

    def _initialize_vector_store(self):
        """Initialize or load existing vector store"""
        try:
            persist_directory = "./chroma_db"

            if os.path.exists(persist_directory) and os.listdir(persist_directory):
                try:
                    self.vector_store = Chroma(
                        persist_directory=persist_directory,
                        embedding_function=self.embeddings,
                        collection_name="customer_documents"
                    )

                    # Test if it has documents
                    try:
                        test_results = self.vector_store.similarity_search("customer", k=1)
                        if test_results:
                            self._documents_loaded = True
                            logging.info(f"Loaded existing vector store with documents")
                            return
                    except:
                        pass
                except Exception as e:
                    logging.warning(f"Could not load existing vector store: {e}")

            # Load documents from GCS if no valid vector store exists
            self._load_documents_from_gcs()

        except Exception as e:
            logging.error(f"Failed to initialize vector store: {e}")
            self.vector_store = None

    def _load_documents_from_gcs(self):
        """Load and process documents from GCS"""
        try:
            logging.info("Loading documents from GCS...")
            documents = []

            # List PDF files in bucket
            try:
                blobs = list(self.bucket.list_blobs())
                pdf_blobs = [blob for blob in blobs if blob.name.lower().endswith('.pdf')]

                if not pdf_blobs:
                    logging.warning("No PDF files found in GCS bucket")
                    return

                logging.info(f"Found {len(pdf_blobs)} PDF files")

                # Process each PDF
                for blob in pdf_blobs:
                    try:
                        logging.info(f"Processing {blob.name}...")

                        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
                            blob.download_to_filename(temp_file.name)

                            loader = PyPDFLoader(temp_file.name)
                            pdf_documents = loader.load()

                            chunks = self.text_splitter.split_documents(pdf_documents)

                            for i, chunk in enumerate(chunks):
                                chunk.metadata.update({
                                    'source_file': blob.name,
                                    'chunk_id': f"{blob.name}_{i}",
                                    'file_type': 'pdf'
                                })

                            documents.extend(chunks)
                            logging.info(f"Processed {blob.name}: {len(chunks)} chunks")

                        os.unlink(temp_file.name)

                    except Exception as e:
                        logging.error(f"Failed to process {blob.name}: {e}")
                        continue

                if documents:
                    logging.info(f"Creating vector store with {len(documents)} chunks")

                    # Create vector store in batches
                    batch_size = 50
                    first_batch = documents[:batch_size]

                    self.vector_store = Chroma.from_documents(
                        documents=first_batch,
                        embedding=self.embeddings,
                        persist_directory="./chroma_db",
                        collection_name="customer_documents"
                    )

                    # Add remaining documents
                    for i in range(batch_size, len(documents), batch_size):
                        batch = documents[i:i + batch_size]
                        self.vector_store.add_documents(batch)
                        time.sleep(0.5)  # Rate limiting

                    self.vector_store.persist()
                    self._documents_loaded = True
                    logging.info("Vector store created successfully")

            except Exception as gcs_error:
                logging.error(f"GCS error: {gcs_error}")

        except Exception as e:
            logging.error(f"Failed to load documents from GCS: {e}")

    def get_relevant_documents(self, query: str, k: int = 5) -> List[Document]:
        """Retrieve relevant documents for a query"""
        if not self.is_ready():
            logging.warning("Document processor not ready, attempting initialization...")
            self._lazy_init()

        if not self.is_ready():
            logging.error("Document processor still not ready")
            return []

        try:
            docs = self.vector_store.similarity_search(query, k=k)
            logging.info(f"Retrieved {len(docs)} documents for query: {query[:50]}...")
            return docs
        except Exception as e:
            logging.error(f"Document retrieval failed: {e}")
            return []

    def is_ready(self) -> bool:
        """Check if the system is ready"""
        return (self._initialized and
                self.vector_store is not None and
                self._documents_loaded)

    def get_document_stats(self) -> Dict[str, Any]:
        """Get document statistics"""
        stats = {
            'initialized': self._initialized,
            'documents_loaded': self._documents_loaded,
            'vector_store_ready': self.vector_store is not None,
            'total_documents': 0
        }

        if self.vector_store:
            try:
                # Try to get document count
                test_docs = self.vector_store.similarity_search("test", k=1)
                stats['total_documents'] = len(test_docs) if test_docs else 0
            except:
                stats['total_documents'] = 'unknown'

        return stats

    def force_document_reload(self) -> bool:
        """Force reload of all documents from GCS"""
        try:
            logging.info("FORCE RELOAD: Starting document reload from GCS")

            # Reset state
            self._documents_loaded = False
            self.vector_store = None

            # Reinitialize everything
            self._lazy_init()

            if self.is_ready():
                logging.info("FORCE RELOAD SUCCESS: Documents reloaded successfully")
                return True
            else:
                logging.error("FORCE RELOAD FAILED: Documents not loaded properly")
                return False
        except Exception as e:
            logging.error(f"FORCE RELOAD ERROR: {e}")
            return False
