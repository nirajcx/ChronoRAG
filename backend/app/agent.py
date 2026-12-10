from fastapi import FastAPI

app = FastAPI(title="ChronoRAG agent service")


@app.get("/health/live")
def live():
    return {"status": "alive", "workflows": []}
