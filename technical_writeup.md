I developed an Intelligent Document Processing System with a modular architecture consisting of three parts: a document parser, a storage manager, and a query interface. The parser extracts structured data from PDFs using pdfplumber/PyPDF2 for digital files and pytesseract with OpenCV for OCR.

Data is stored in SQLite for structured records and ChromaDB for semantic embeddings generated with SentenceTransformers. The query interface uses LangChain with GPT-3.5-turbo to enable natural language queries and combine SQL with vector search for accurate responses.

The CLI is built with Click, providing a clean command-line workflow. Parsing challenges like inconsistent tables, varied date formats, and detecting vacant units were solved using regex fallbacks, preprocessing, and flexible validation rules.

Trade-offs were made between accuracy and speed, opting for OCR preprocessing for better results at some cost to runtime. SQLite was chosen for simplicity over more complex databases, and lightweight embeddings (all-MiniLM-L6-v2) were used for efficiency.

Future improvements include enhancing OCR with document-specific preprocessing, adding query classification and multi-step reasoning, improving financial data validation, and building a web-based interface. Other planned features are batch document processing, CSV/Excel export, caching, and fine-tuning embeddings for financial data.

The system currently runs fully locally, prioritizing privacy and portability while sacrificing some scalability, but it demonstrates robust PDF processing and natural language querying for financial documents.