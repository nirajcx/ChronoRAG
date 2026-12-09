from fastapi import FastAPI

from chronorag_models.registry import Registry

app = FastAPI(title="ChronoRAG native model registry")


@app.get("/registry")
def registry():
    return Registry().model_dump()
