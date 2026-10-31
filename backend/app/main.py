from fastapi import FastAPI

from app.config import Settings

app = FastAPI(title="Tumpak")
app.state.settings = Settings()


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
