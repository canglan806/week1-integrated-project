from typing import Iterator, List

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI

from app.prompts.system_prompts import SYSTEM_PROMPT


class LangChainChatService:
    """LangChain 对话服务：取历史-调模型-存历史"""

    def __init__(self, api_key, base_url, model, conversation_manager=None, temperature=0.7):
        self.conversation_manager = conversation_manager
        self.llm = ChatOpenAI(
            api_key=api_key,
            base_url=base_url,
            model=model,
            temperature=temperature,
        )
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_PROMPT),
            MessagesPlaceholder("history"),
            ("human", "{question}"),
        ])
        self.parser = StrOutputParser()

    @staticmethod
    def to_lc_messages(history: List[dict]):
        """把 ConversationManager 字典历史转为 LangChain 消息对象"""
        result = []
        for msg in history:
            if msg["role"] == "user":
                result.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                result.append(AIMessage(content=msg["content"]))
        return result

    def chat(self, session_id, message, temperature=None):
        history = self.conversation_manager.get_history(session_id)
        lc_history = self.to_lc_messages(history)

        llm = self.llm.bind(temperature=temperature) if temperature is not None else self.llm
        chain = self.prompt | llm | self.parser

        reply = chain.invoke({
            "history": lc_history,
            "question": message,
        })

        self.conversation_manager.add_message(session_id, "user", message)
        self.conversation_manager.add_message(session_id, "assistant", reply)
        return reply

    def stream_chat(self, session_id, message, temperature=None) -> Iterator[str]:
        history = self.conversation_manager.get_history(session_id)
        lc_history = self.to_lc_messages(history)

        llm = self.llm.bind(temperature=temperature) if temperature is not None else self.llm
        chain = self.prompt | llm | self.parser

        full_reply = ""
        for chunk in chain.stream({
            "history": lc_history,
            "question": message,
        }):
            if chunk:
                full_reply += chunk
                yield chunk

        self.conversation_manager.add_message(session_id, "user", message)
        self.conversation_manager.add_message(session_id, "assistant", full_reply)
