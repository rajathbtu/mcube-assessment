#!/usr/bin/env python3
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
sys.path.append("src")

from document_parser import DocumentParser
from storage_manager import StorageManager
from query_interface import QueryInterface

class SimpleRunner:
    def __init__(self):
        key = os.getenv("OPENAI_API_KEY")
        if not key:
            print("Missing OPENAI_API_KEY")
            sys.exit(1)
        self.parser = DocumentParser()
        self.storage = StorageManager()
        self.query = QueryInterface(self.storage, key)

    def process_all_pdfs(self):
        files = list(Path("data").glob("*.pdf"))
        count = 0
        for f in files:
            scanned = "scanned" in f.name.lower()
            text = self.parser.extract_text_from_pdf(str(f), scanned)
            if not text.strip():
                continue
            self.storage.store_document_content(f.name, text, "pdf")
            recs = self.parser.extract_structured_data(text, f.name)
            if not recs:
                continue
            prop = recs[0].get("property_name", f.stem)
            if self.storage.store_structured_data(recs, prop):
                count += 1
        print(f"{count}/{len(files)} processed")
        return count > 0

    def show_stats(self):
        print("Stats:", self.storage.get_database_stats())

    def run_sample_queries(self):
        for q in ["Total square feet?", "Total rent?", "Occupied vs vacant?"]:
            res = self.query.process_query(q)
            print(q, "->", res["answer"])

    def interactive(self):
        while True:
            q = input("Question (quit to exit): ").strip()
            if q.lower() in ("quit", "exit"):
                break
            if not q:
                continue
            print(self.query.process_query(q)["answer"])

    def run(self):
        if not self.process_all_pdfs():
            return
        self.show_stats()
        self.run_sample_queries()
        self.interactive()

if __name__ == "__main__":
    SimpleRunner().run()
