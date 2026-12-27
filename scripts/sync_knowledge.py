"""
同步知识库到 Chroma：清空 -> 加载 knowledge_base -> 写入向量库（带metadata）
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.rag.knowledge_base import KnowledgeBase
from app.rag.vector_store import VectorStore


def main():
    kb = KnowledgeBase()
    kb.load_from_directory()
    print(f"知识库加载完成，共 {kb.size()} 条")

    vs = VectorStore(collection_name="knowledge")
    vs.clear()
    metadatas = [{"source": "knowledge_base", "type": "faq"} for _ in kb.get_all()]
    vs.add_documents(kb.get_all(), metadatas=metadatas)
    print(f"同步完成，Chroma count = {vs.count()}")

    # 简单检索验证
    for q in ["怎么退货？", "发货要多久？"]:
        res = vs.search(q, top_k=2)
        print(f"\n查询: {q}")
        for r in res:
            print(f"  - ({r['distance']:.3f}) {r['text'][:60]} | {r['metadata']}")


if __name__ == "__main__":
    main()
