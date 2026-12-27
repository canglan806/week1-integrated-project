from typing import Iterator

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser

from app.config import config
from app.prompts.system_prompts import RAG_SYSTEM_PROMPT
from app.services.langchain_service import LangChainChatService
from app.rag.vector_store import VectorStore


class RagChatService:
    """基于Chroma知识库的RAG对话服务"""

    def __init__(self, llm_service: LangChainChatService, conversation_manager):
        self.llm_service = llm_service
        self.conversation_manager = conversation_manager
        self.top_k = config.RAG_TOP_K

        print("正在初始化RAG知识库（Chroma）...")
        self.rag_enabled = True
        try:
            self.vector_store = VectorStore(collection_name="knowledge")
            if self.vector_store.count() == 0:
                raise RuntimeError("Chroma知识库为空，请先运行 scripts/sync_knowledge.py 构建向量库")
            print(f"知识库加载成功，共 {self.vector_store.count()} 条")
        except Exception as e:
            self.rag_enabled = False
            self.vector_store = None
            print(f"?? 知识库加载失败，将降级为普通对话：{e}")

        self.prompt = ChatPromptTemplate.from_messages([
            ("system", RAG_SYSTEM_PROMPT),
            MessagesPlaceholder("history"),
            ("human", "{question}"),
        ])

    def retrieve(self, query: str) -> list:
        """从Chroma检索最相关的 top_k 条文档"""
        if not self.rag_enabled or not self.vector_store:
            return []
        results = self.vector_store.search(query, top_k=self.top_k)
        return [r["text"] for r in results]

    def _chain(self, temperature: float | None = None):
        llm = self.llm_service.llm
        if temperature is not None:
            llm = llm.bind(temperature=temperature)
        return self.prompt | llm | StrOutputParser()

    def _prepare(self, session_id: str, message: str):
        """组装 prompt 输入：检索知识 + 对话历史"""
        sources = self.retrieve(message)
        context = "\n".join(f"- {doc}" for doc in sources)
        history = self.conversation_manager.get_history(session_id)
        payload = {
            "context": context,
            "history": LangChainChatService.to_lc_messages(history),
            "question": message,
        }
        return payload, sources

    def rag_chat(self, session_id: str, message: str, temperature: float | None = None):
        """同步 RAG 对话，返回 (回复文本, 命中的知识片段)"""
        if not self.rag_enabled:
            answer = self.llm_service.chat(session_id, message, temperature)
            return answer, []
        payload, sources = self._prepare(session_id, message)
        answer = self._chain(temperature).invoke(payload)
        self.conversation_manager.add_message(session_id, "user", message)
        self.conversation_manager.add_message(session_id, "assistant", answer)
        return answer, sources

    def stream_rag_chat(self, session_id: str, message: str, temperature: float | None = None) -> Iterator[str]:
        """流式 RAG 对话，逐段输出文本"""
        if not self.rag_enabled:
            yield from self.llm_service.stream_chat(session_id, message, temperature)
            return
        payload, _ = self._prepare(session_id, message)
        full = ""
        for chunk in self._chain(temperature).stream(payload):
            if chunk:
                full += chunk
                yield chunk
        self.conversation_manager.add_message(session_id, "user", message)
        self.conversation_manager.add_message(session_id, "assistant", full)
