"""
Chroma向量数据库封装（带 metadata 支持）
"""
import os
from typing import Dict, List

# 模型已缓存时强制离线加载，避免联网检查模型元数据超时
os.environ.setdefault("HF_HUB_OFFLINE", "1")

import chromadb
from chromadb.utils import embedding_functions

from app.config import config


def build_embedding_function(model_name: str):
    """优先绑定 BGE(SentenceTransformer)；若本机缺少依赖则回退到本地离线嵌入以保证可跑。"""
    try:
        ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=model_name)
        ef(["模型加载检查"])
        print(f"[OK] 已绑定BGE模型: {model_name}")
        return ef
    except Exception as e:
        print(f"[WARN] 无法加载BGE模型({e})，回退到本地离线Hash嵌入")
        from app.rag.local_embedding import LocalHashEmbeddingFunction
        return LocalHashEmbeddingFunction()


class VectorStore:
    """Chroma向量数据库（使用BGE模型）"""

    def __init__(self, collection_name: str = "knowledge"):
        self.client = chromadb.PersistentClient(path=config.CHROMA_DB_DIR)
        self.bge_embedding = build_embedding_function(config.EMBEDDING_MODEL)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=self.bge_embedding,
        )
        print(f"[OK] Chroma集合就绪：{collection_name}，{self.collection.count()} 条")

    def add_documents(self, documents: List[str], metadatas: List[Dict] = None):
        """添加文档（自动加序号，可选 metadata）"""
        existing_count = self.collection.count()
        ids = [f"doc_{existing_count + i}" for i in range(len(documents))]
        self.collection.add(documents=documents, ids=ids, metadatas=metadatas)
        print(f"[OK] 已添加 {len(documents)} 条到Chroma")

    def search(self, query: str, top_k: int = 3) -> List[Dict]:
        """检索最相似的k条，返回 text / distance / id / metadata"""
        results = self.collection.query(query_texts=[query], n_results=top_k)
        docs = results["documents"][0]
        metadatas = results.get("metadatas") or [[None] * len(docs)]
        output = []
        for i in range(len(docs)):
            output.append({
                "text": docs[i],
                "distance": results["distances"][0][i],
                "id": results["ids"][0][i],
                "metadata": metadatas[0][i] or {},
            })
        return output

    def clear(self):
        """清空集合"""
        all_ids = self.collection.get()["ids"]
        if all_ids:
            self.collection.delete(ids=all_ids)
            print(f"[OK] 已清空 {len(all_ids)} 条")

    def count(self) -> int:
        return self.collection.count()

    def get_all(self) -> List[str]:
        all_data = self.collection.get()
        return all_data["documents"]
