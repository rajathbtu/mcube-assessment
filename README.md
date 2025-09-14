I built a Document Processing System for the MCUBE assessment. It extracts key details like tenant names, unit numbers, and rent amounts from financial rental PDFs, including scanned ones. The data is stored in a database and can be queried in plain English.

The system uses pdfplumber, PyPDF2, and pytesseract for PDF and OCR processing. Extracted data is stored in SQLite, while ChromaDB enables vector search. Queries are handled through a conversational interface built with LangChain and OpenAI.

To use it, you first process documents, then interact with the query interface to ask questions such as rent totals, vacant units, or tenant details. A stats option also shows available data.

The main components are: document parser for extraction, storage manager for the database, and query interface for natural language queries. A CLI built with Click ties everything together.

Key challenges included inconsistent PDF formats, OCR errors, and combining SQL with semantic search. I addressed this by creating a multi-stage parser and blending structured queries with vector search.

Future improvements could include stronger error handling, a web-based UI, better data validation, support for more document types, and enhanced query understanding.

Currently, the system runs well via CLI and demonstrates both data extraction and natural language querying effectively.