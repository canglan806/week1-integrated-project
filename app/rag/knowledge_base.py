from pathlib import Path

import docx
import fitz  # PyMuPDF

from app.config import config


class KnowledgeBase:
    """从知识库目录加载 txt / pdf / docx，每个非空行为一条知识"""

    def __init__(self, directory: str | None = None):
        self.directory = Path(directory) if directory else Path(config.KNOWLEDGE_BASE_DIR)
        self.documents: list[str] = []

    def load_from_directory(self) -> list[str]:
        self.documents = []
        if not self.directory.exists():
            return self.documents
        for path in sorted(self.directory.iterdir()):
            suffix = path.suffix.lower()
            if suffix == ".txt":
                text = path.read_text(encoding="utf-8")
            elif suffix == ".pdf":
                doc = fitz.open(path)
                text = "\n".join(page.get_text() for page in doc)
                doc.close()
            elif suffix == ".docx":
                d = docx.Document(str(path))
                text = "\n".join(p.text for p in d.paragraphs)
            else:
                continue
            for line in text.splitlines():
                line = line.strip()
                if line:
                    self.documents.append(line)
        return self.documents

    def get_all(self) -> list[str]:
        return self.documents

    def size(self) -> int:
        return len(self.documents)
