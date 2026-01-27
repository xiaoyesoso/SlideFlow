import os
import json
import logging
import asyncio
from typing import List, Dict, Any
from openai import AsyncOpenAI
from pymilvus import MilvusClient
import tiktoken
import fitz

# Setup logging
logger = logging.getLogger("vector_utils")
logger.setLevel(logging.INFO)

class VectorSearchManager:
    def __init__(self, db_path: str = "milvus_demo.db"):
        # Load config for OpenAI SDK
        ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        config_path = os.path.join(ROOT_DIR, 'config', 'config.json')
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = json.load(f)
        
        self.client = AsyncOpenAI(
            api_key=self.config.get("emb_api_key", self.config.get("api_key")),
            base_url=self.config.get("emb_base_url", self.config.get("base_url"))
        )
        self.embedding_model = self.config.get("embedding_model", "text-embedding-3-small")
        self.dimension = None
        
        # Initialize Milvus Lite
        self.milvus_client = MilvusClient(db_path)
        self.collection_name = "pdf_chunks"
        
        # We'll detect dimension lazily when we first get an embedding
        self.dimension = None
        
        if self.milvus_client.has_collection(self.collection_name):
            logger.info(f"Using existing collection: {self.collection_name}")
        else:
            logger.info(f"Collection {self.collection_name} will be created upon first insertion.")

    async def get_embedding(self, text: str) -> List[float]:
        """Get embedding using OpenAI SDK."""
        text = text.replace("\n", " ")
        try:
            response = await self.client.embeddings.create(
                input=[text],
                model=self.embedding_model
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Error getting embedding: {e}")
            # Fallback or re-raise
            raise e

    def chunk_text(self, text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> List[str]:
        """Split text into chunks."""
        tokenizer = tiktoken.get_encoding("cl100k_base")
        tokens = tokenizer.encode(text)
        
        chunks = []
        for i in range(0, len(tokens), chunk_size - chunk_overlap):
            chunk_tokens = tokens[i : i + chunk_size]
            chunks.append(tokenizer.decode(chunk_tokens))
            if i + chunk_size >= len(tokens):
                break
        return chunks

    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text from a PDF file."""
        if not os.path.exists(pdf_path):
            logger.error(f"PDF file not found at {pdf_path}")
            return ""
        
        try:
            doc = fitz.open(pdf_path)
            text = ""
            for page in doc:
                text += page.get_text()
            doc.close()
            return text
        except Exception as e:
            logger.error(f"Error extracting text from PDF {pdf_path}: {e}")
            return ""

    async def add_pdf(self, pdf_path: str):
        """Extract text from PDF and add to vector store."""
        filename = os.path.basename(pdf_path)
        logger.info(f"Processing PDF: {filename}")
        
        text = self.extract_text_from_pdf(pdf_path)
        if not text:
            logger.warning(f"No text extracted from {filename}")
            return
        
        await self.add_pdf_content(text, filename)

    async def add_pdf_content(self, text: str, filename: str):
        """Chunk text, embed, and add to Milvus."""
        chunks = self.chunk_text(text)
        logger.info(f"Split {filename} into {len(chunks)} chunks")
        
        # 并发获取 Embedding
        tasks = [self.get_embedding(chunk) for chunk in chunks]
        vectors = await asyncio.gather(*tasks)
        
        if not vectors:
            return

        # 动态检测并调整维度
        if self.dimension is None:
            self.dimension = len(vectors[0])
            logger.info(f"Detected embedding dimension: {self.dimension}")
            
            # 如果集合已存在但维度不符，可能需要处理（这里简单处理：如果维度不符就报错或重新创建）
            if self.milvus_client.has_collection(self.collection_name):
                # 检查现有集合的维度
                # Milvus Client for Python 2.x doesn't have a direct way to check dimension of existing collection easily without describe
                # We can just try to insert and catch error, or recreate if it's empty
                pass
            else:
                self.milvus_client.create_collection(
                    collection_name=self.collection_name,
                    dimension=self.dimension,
                    auto_id=True
                )
        
        data = []
        for i, (chunk, vector) in enumerate(zip(chunks, vectors)):
            data.append({
                "vector": vector,
                "text": chunk,
                "metadata": {"filename": filename, "chunk_index": i}
            })
        
        try:
            self.milvus_client.insert(collection_name=self.collection_name, data=data)
            self.milvus_client.flush(collection_name=self.collection_name)
            logger.info(f"Inserted {len(data)} vectors into Milvus and flushed")
        except Exception as e:
            logger.error(f"Failed to insert into Milvus: {e}")
            # 如果是维度不匹配错误，尝试重新创建集合
            if "dimension" in str(e).lower() or "length" in str(e).lower():
                logger.warning("Dimension mismatch detected. Recreating collection...")
                self.milvus_client.drop_collection(self.collection_name)
                self.milvus_client.create_collection(
                    collection_name=self.collection_name,
                    dimension=self.dimension,
                    auto_id=True
                )
                self.milvus_client.insert(collection_name=self.collection_name, data=data)
                self.milvus_client.flush(self.collection_name)
                logger.info("Re-inserted data after recreating collection.")
            else:
                raise e

    async def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search for relevant chunks."""
        logger.info(f"Searching for: {query}")
        query_vector = await self.get_embedding(query)
        
        results = self.milvus_client.search(
            collection_name=self.collection_name,
            data=[query_vector],
            limit=top_k,
            output_fields=["text", "metadata"]
        )
        
        formatted_results = []
        for hit in results[0]:
            formatted_results.append({
                "text": hit["entity"]["text"],
                "score": hit["distance"],
                "metadata": hit["entity"]["metadata"]
            })
        logger.info(f"Found {len(formatted_results)} results for query: {query}")
        return formatted_results

    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the collection."""
        try:
            stats = self.milvus_client.get_collection_stats(collection_name=self.collection_name)
            logger.info(f"Collection stats: {stats}")
            return stats
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {"error": str(e)}

    async def reset(self):
        """Drop the collection to clear data."""
        if self.milvus_client.has_collection(self.collection_name):
            self.milvus_client.drop_collection(self.collection_name)
            
        if not self.dimension:
            # detect dimension
            sample_embedding = await self.get_embedding("sample text")
            self.dimension = len(sample_embedding)
            
        self.milvus_client.create_collection(
            collection_name=self.collection_name,
            dimension=self.dimension,
            auto_id=True
        )
        logger.info("Reset Milvus collection")
