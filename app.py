import json
import re

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
from search import load_catalog, search
from extract import extraction
from rank import ranking

app = FastAPI(title="Подбор аналогов FINIST")
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")
CATALOG = load_catalog()

# справочник для дополнения ответа модели ценой и габаритами
INFO = (CATALOG.drop_duplicates(subset="article")
        .set_index("article")[["size", "price", "temp_mode", "note"]]
        .to_dict(orient="index"))

EXAMPLES = [
    "Нужен стол холодильный 1400х700х850, среднетемпературный",
    "Морозильный стол на 3 двери",
    "Ледогенератор чешуйчатого льда 200 кг/сутки",
    "Добрый день, клиенту нужен стол типа GNE 11/TN, только подешевле, срочно",
    "Стол холодильный Gastrorag SNACK 2100, 1810х700х850, среднетемпературный",
    "Стол холодильный GNE 11/TN",
    "Стол холодильный HICOLD SN 2/TN",
]


class Query(BaseModel):
    text: str


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        request, "index.html", {"examples": EXAMPLES}
    )


@app.post("/api/search")
def api_search(q: Query):
    card = extraction(q.text)
    candidates = search(CATALOG, card, card.get("model"))
    answer = json.loads(ranking(card, candidates))

    for c in answer.get("candidates", []):
        row = INFO.get(c.get("article"), {})
        size = row.get("size")
        c["size"] = re.sub(r"[*xXхХ]", "x", str(size)) if size else None
        c["price"] = row.get("price")
        c["temp_mode"] = row.get("temp_mode")

    return {"card": card, "answer": answer}
