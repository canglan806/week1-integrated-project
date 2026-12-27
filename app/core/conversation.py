from typing import List


class ConversationManager:
    """按 session_id 管理的对话历史"""

    def __init__(self, max_history: int = 20):
        self.max_history = max_history
        self._sessions: dict[str, List[dict]] = {}

    def get_history(self, session_id: str) -> List[dict]:
        return self._sessions.get(session_id, [])

    def add_message(self, session_id: str, role: str, content: str):
        history = self._sessions.setdefault(session_id, [])
        history.append({"role": role, "content": content})
        if len(history) > self.max_history:
            self._sessions[session_id] = history[-self.max_history:]

    def clear_session(self, session_id: str):
        self._sessions.pop(session_id, None)
