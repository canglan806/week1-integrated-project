# 智能客服系统（Week1 初期项目整合）

基于 FastAPI + DeepSeek + LangChain + Chroma + Streamlit 的智能客服系统（本地RAG）。

## 目录
- `app/`：后端（FastAPI、对话管理、LangChain、RAG/Chroma）
- `frontend/`：Streamlit 前端（聊天页 + embedding_metadata 数据查看页）
- `knowledge_base/`：知识库源文件
- `scripts/sync_knowledge.py`：知识库同步到Chroma脚本
- `chroma_db/`：向量库持久化目录（运行同步脚本后生成，不提交）

## 运行
1. 安装依赖
```bash
pip install -r requirements.txt
```
2. 配置环境变量
```bash
copy .env.example .env
# 编辑 .env 填入 DEEPSEEK_API_KEY
```
3. 构建向量库
```bash
python scripts/sync_knowledge.py
```
4. 启动后端
```bash
uvicorn app.main:app --reload --port 8000
```
5. 启动前端
```bash
cd frontend
streamlit run streamlit_app.py
```

## 接口
- `GET /health`
- `POST /api/chat`（同步，含RAG）
- `POST /api/chat/stream`（SSE流式，含RAG）
- `POST /api/chat/reset`
