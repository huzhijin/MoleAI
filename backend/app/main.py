"""
功能：MoleAI 后端入口
作用：FastAPI 应用初始化、中间件配置、路由挂载
创建时间：2026-02-26
最后修改：2026-02-26
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.models.llm_config import LlmConfig  # noqa: F401 - ensure table creation
from app.routers import experiments, knowledge, llm_configs, plates, primer_design, projects, sequences

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router, prefix="/api/v1/projects", tags=["projects"])
app.include_router(sequences.router, prefix="/api/v1", tags=["sequences"])
app.include_router(primer_design.router, prefix="/api/v1", tags=["primer-design"])
app.include_router(plates.router, prefix="/api/v1", tags=["plates"])
app.include_router(experiments.router, prefix="/api/v1", tags=["experiments"])
app.include_router(knowledge.router, prefix="/api/v1/knowledge", tags=["knowledge"])
app.include_router(llm_configs.router, prefix="/api/v1/llm", tags=["llm"])


@app.get("/api/v1/health")
def health_check():
    return {"status": "ok", "app": settings.app_name}
