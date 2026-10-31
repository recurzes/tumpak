from fastapi import FastAPI

from app.config import Settings
from app.extraction import get_extractor

app = FastAPI(title="Tumpak")
app.state.settings = Settings()
app.state.extractor = get_extractor(app.state.settings)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
