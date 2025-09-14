import sqlite3
import os
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

# Vector database imports
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

class StorageManager:
    """Manages both structured data storage and vector embeddings"""

    def __init__(self, db_path: str = "financial_data.db", vector_db_path: str = "./chroma_db"):
        self.db_path = db_path
        self.vector_db_path = vector_db_path
        self.logger = logging.getLogger(__name__)

        # Initialize SQLite database
        self._init_sql_database()

        # Initialize Chroma vector database
        self._init_vector_database()

        # Initialize sentence transformer for embeddings
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

    def _init_sql_database(self):
        """Initialize SQLite database with proper schema"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Create properties table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS properties (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Create units table - main data storage
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS units (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        property_id INTEGER,
                        unit_number TEXT NOT NULL,
                        unit_type TEXT,
                        area_sqft INTEGER,
                        tenant_name TEXT,
                        rent REAL,
                        total_amount REAL,
                        lease_start_date DATE,
                        lease_end_date DATE,
                        move_in_date DATE,
                        move_out_date DATE,
                        occupancy_status TEXT,
                        source_file TEXT,
                        extracted_at TIMESTAMP,
                        FOREIGN KEY (property_id) REFERENCES properties (id)
                    )
                """)

                # Create documents table for full text storage
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS documents (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        filename TEXT UNIQUE NOT NULL,
                        content TEXT,
                        document_type TEXT,
                        processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                conn.commit()
                self.logger.info("SQL database initialized successfully")

        except Exception as e:
            self.logger.error(f"Failed to initialize SQL database: {str(e)}")
            raise

    def _init_vector_database(self):
        """Initialize Chroma vector database"""
        try:
            # Create chroma client with persistent storage
            self.chroma_client = chromadb.PersistentClient(path=self.vector_db_path)

            # Create collection for document embeddings
            self.collection = self.chroma_client.get_or_create_collection(
                name="financial_documents",
                metadata={"hnsw:space": "cosine"}  # Use cosine similarity
            )

            self.logger.info("Vector database initialized successfully")

        except Exception as e:
            self.logger.error(f"Failed to initialize vector database: {str(e)}")
            raise

    def store_structured_data(self, records: List[Dict[str, Any]], property_name: str) -> bool:
        """Store extracted structured data in SQLite"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Insert or get property
                cursor.execute("INSERT OR IGNORE INTO properties (name) VALUES (?)", (property_name,))
                cursor.execute("SELECT id FROM properties WHERE name = ?", (property_name,))
                property_id = cursor.fetchone()[0]

                # Insert unit records
                for record in records:
                    # Determine occupancy status from data
                    occupancy = "Vacant" if "vacant" in (record.get('tenant_name', '')).lower() else "Occupied"

                    cursor.execute("""
                        INSERT OR REPLACE INTO units (
                            property_id, unit_number, unit_type, area_sqft, tenant_name,
                            rent, total_amount, lease_start_date, lease_end_date,
                            move_in_date, move_out_date, occupancy_status, source_file, extracted_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        property_id, record.get('unit'), record.get('unit_type'),
                        record.get('area_sqft'), record.get('tenant_name'),
                        record.get('rent'), record.get('total_amount'),
                        record.get('lease_start'), record.get('lease_end'),
                        record.get('move_in_date'), record.get('move_out_date'),
                        occupancy, record.get('source_file'), record.get('extracted_at')
                    ))

                conn.commit()
                self.logger.info(f"Stored {len(records)} records successfully")
                return True

        except Exception as e:
            self.logger.error(f"Failed to store structured data: {str(e)}")
            return False

    def store_document_content(self, filename: str, content: str, doc_type: str = "pdf"):
        """Store full document content for vector embedding"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO documents (filename, content, document_type)
                    VALUES (?, ?, ?)
                """, (filename, content, doc_type))
                conn.commit()

            # Create embeddings and store in vector database
            self._create_and_store_embeddings(filename, content)

        except Exception as e:
            self.logger.error(f"Failed to store document content: {str(e)}")

    def _create_and_store_embeddings(self, filename: str, content: str):
        """Create embeddings and store in Chroma"""
        try:
            # Split content into chunks for better embedding
            chunks = self._chunk_content(content)

            # Generate embeddings
            embeddings = self.embedding_model.encode(chunks)

            # Store in Chroma with metadata
            ids = [f"{filename}_{i}" for i in range(len(chunks))]
            metadatas = [{"filename": filename, "chunk_id": i} for i in range(len(chunks))]

            self.collection.add(
                embeddings=embeddings.tolist(),
                documents=chunks,
                metadatas=metadatas,
                ids=ids
            )

            self.logger.info(f"Created and stored {len(chunks)} embeddings for {filename}")

        except Exception as e:
            self.logger.error(f"Failed to create embeddings: {str(e)}")

    def _chunk_content(self, content: str, chunk_size: int = 500) -> List[str]:
        """Split content into chunks for embedding"""
        words = content.split()
        chunks = []

        for i in range(0, len(words), chunk_size):
            chunk = ' '.join(words[i:i + chunk_size])
            chunks.append(chunk)

        return chunks if chunks else [content]  # Return original if chunking fails

    def query_structured_data(self, query: str) -> List[Dict[str, Any]]:
        """Query structured data using SQL"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row  # Enable dict-like access
                cursor = conn.cursor()

                # Execute query and return results as list of dicts
                cursor.execute(query)
                rows = cursor.fetchall()
                return [dict(row) for row in rows]

        except Exception as e:
            self.logger.error(f"SQL query failed: {str(e)}")
            return []

    def semantic_search(self, query: str, n_results: int = 5) -> List[Dict[str, Any]]:
        """Perform semantic search using vector embeddings"""
        try:
            # Generate query embedding
            query_embedding = self.embedding_model.encode([query])

            # Search in Chroma
            results = self.collection.query(
                query_embeddings=query_embedding.tolist(),
                n_results=n_results
            )

            # Format results
            formatted_results = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    formatted_results.append({
                        'content': doc,
                        'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                        'distance': results['distances'][0][i] if results['distances'] else None
                    })

            return formatted_results

        except Exception as e:
            self.logger.error(f"Semantic search failed: {str(e)}")
            return []

    def get_database_stats(self) -> Dict[str, Any]:
        """Get statistics about stored data"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Count properties and units
                cursor.execute("SELECT COUNT(*) FROM properties")
                property_count = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) FROM units")
                unit_count = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) FROM documents")
                document_count = cursor.fetchone()[0]

                # Get occupancy stats
                cursor.execute("""
                    SELECT occupancy_status, COUNT(*) as count 
                    FROM units 
                    GROUP BY occupancy_status
                """)
                occupancy_stats = dict(cursor.fetchall())

                return {
                    'properties': property_count,
                    'units': unit_count,
                    'documents': document_count,
                    'occupancy': occupancy_stats,
                    'vector_collection_count': self.collection.count()
                }

        except Exception as e:
            self.logger.error(f"Failed to get database stats: {str(e)}")
            return {}
