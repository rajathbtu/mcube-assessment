import os
import sys
import click
from pathlib import Path
from dotenv import load_dotenv
from tabulate import tabulate

load_dotenv()

from document_parser import DocumentParser
from storage_manager import StorageManager
from query_interface import QueryInterface

class DocumentProcessingSystem:
    def __init__(self, api_key):
        self.parser = DocumentParser()
        self.storage = StorageManager()
        self.query = QueryInterface(self.storage, api_key)

    def process(self, path, scanned):
        text = self.parser.extract_text_from_pdf(str(path), scanned)
        if not text.strip():
            return False
        self.storage.store_document_content(Path(path).name, text, "pdf")
        records = self.parser.extract_structured_data(text, Path(path).name)
        if not records:
            return False
        name = records[0].get("property_name", Path(path).stem)
        return self.storage.store_structured_data(records, name)

@click.group()
def cli():
    pass

@cli.command()
@click.argument("file_path")
@click.option("--scanned", is_flag=True)
def process(file_path, scanned):
    key = os.getenv("OPENAI_API_KEY")
    sys.exit(0 if DocumentProcessingSystem(key).process(file_path, scanned) else 1)

@cli.command()
def stats():
    stats = StorageManager().get_database_stats()
    rows = [
        ["Properties", stats.get("properties", 0)],
        ["Units", stats.get("units", 0)],
        ["Documents", stats.get("documents", 0)],
        ["Embeddings", stats.get("vector_collection_count", 0)],
    ]
    print(tabulate(rows, headers=["Metric", "Count"], tablefmt="grid"))
    occ = stats.get("occupancy", {})
    if occ:
        print(tabulate(occ.items(), headers=["Status", "Count"], tablefmt="grid"))

@cli.command()
def query():
    key = os.getenv("OPENAI_API_KEY")
    sys_obj = DocumentProcessingSystem(key)
    for i, q in enumerate(sys_obj.query.get_sample_questions(), 1):
        print(f"{i}. {q}")
    while True:
        q = input("Question (or 'quit'): ").strip()
        if q.lower() in ("quit", "exit"):
            break
        if not q:
            continue
        res = sys_obj.query.process_query(q)
        print(res["answer"])
        if res.get("sql_results"):
            print(f"DB rows: {len(res['sql_results'])}")
        if res.get("vector_results"):
            print(f"Docs: {res['vector_results']}")

@cli.command()
@click.option("--dir", default="data")
def demo(dir):
    key = os.getenv("OPENAI_API_KEY")
    runner = DocumentProcessingSystem(key)
    files = list(Path(dir).glob("*.pdf"))
    for f in files:
        runner.process(str(f), "scanned" in f.name.lower())
    print()
    stats()
    print()
    for q in ["Total square feet?", "Total rent?", "Occupied vs vacant?"]:
        print("Q:", q)
        print("A:", runner.query.process_query(q)["answer"])

if __name__ == "__main__":
    cli()
