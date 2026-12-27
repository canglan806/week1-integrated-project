from modelscope import snapshot_download
model_path = snapshot_download('AI-ModelScope/bge-base-zh-v1.5', cache_dir='./models')
print("模型已下载到：", model_path)
