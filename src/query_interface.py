import os
import openai
import sys

try:
    from .storage_manager import StorageManager
except ImportError:
    from storage_manager import StorageManager

from langchain.chat_models import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain

class QueryInterface:
    def __init__(self, storage, api_key):
        openai.api_key = api_key
        self.storage = storage
        self.llm = ChatOpenAI(temperature=0, model_name="gpt-3.5-turbo")
        self.query_prompt = PromptTemplate(
            input_variables=["q","ctx","sql","vec"],
            template="""
                        Question: {q}
                        Context: {ctx}
                        SQL Results: {sql}
                        Vector Results: {vec}
                        Answer:
                        """)
        self.sql_prompt = PromptTemplate(
            input_variables=["q","schema"],
            template="Generate SQL for question `{q}` using schema {schema}.")
    def process_query(self, q):
        vec = self.storage.semantic_search(q, n_results=3)
        sql = self._try_sql(q)
        ctx = self._get_ctx()
        resp = LLMChain(llm=self.llm, prompt=self.query_prompt).run(
            q=q, ctx=ctx, sql=sql or "None", vec=vec or "None")
        return {"answer": resp, "sql": sql, "vec": len(vec)}
    def _try_sql(self, q):
        schema = "properties(id,name),units(...),documents(...)"
        sql = LLMChain(llm=self.llm, prompt=self.sql_prompt).run(q=q, schema=schema).strip()
        if not sql or "NO_SQL_NEEDED" in sql: return None
        sql = sql.replace("``````","")
        return self.storage.query_structured_data(sql)
    def _get_ctx(self):
        s = self.storage.get_database_stats()
        return f"P:{s.get('properties',0)} U:{s.get('units',0)} D:{s.get('documents',0)}"
    def get_sample_questions(self):
        return ["Total square feet?","Total rent?","Occupied vs vacant?"]
