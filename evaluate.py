import json
import random
import time

import pandas as pd

from rank import ranking
from search import load_catalog, search
from openai import RateLimitError

THRESHOLDS = [30, 40, 55, 70, 85]
ANALOG_COLS = ["analog_1", "analog_2"]
SENT_TO_MODEL = 15  # столько кандидатов уходит в ranking()

# сообщения, которые означают сбой обращения к модели, а не осознанный отказ
OUTAGE_MESSAGES = ("Модель не ответила", "Не удалось разобрать ответ модели",
                   "Не удалось обработать заявку")


def build_pairs(df):
    pairs = []
    for row in df.itertuples():
        for col in ANALOG_COLS:
            code = getattr(row, col)
            if pd.notna(code) and str(code).strip():
                pairs.append((str(code).strip(), row.article, row.category))
    return pairs


def make_card(code, category):
    return {"category": category, "temp_mode": None, "sections": None,
            "model": code}


def evaluate(df, pairs, threshold):
    hits = {1: 0, 3: 0, SENT_TO_MODEL: 0}

    for code, correct, category in pairs:
        card = make_card(code, category)
        found = search(df, card, code, threshold=threshold)["article"].tolist()

        for k in hits:
            if correct in found[:k]:
                hits[k] += 1

    n = len(pairs)
    return {
        "threshold": threshold,
        "top1": hits[1] / n,
        "top3": hits[3] / n,
        "recall": hits[SENT_TO_MODEL] / n,
    }


def is_outage(message):
    return any(m in (message or "") for m in OUTAGE_MESSAGES)


def evaluate_model(df, pairs, n=20, seed=42, threshold=70, pause=3):
    random.seed(seed)
    sample = random.sample(pairs, min(n, len(pairs)))

    hits = {1: 0, 3: 0}
    outages = 0
    misses = []

    for i, (code, correct, category) in enumerate(sample, start=1):
        card = make_card(code, category)
        candidates = search(df, card, code, threshold=threshold)
        try:
            answer = json.loads(ranking(card, candidates))
        except RateLimitError:
            print(f"{i:>3}. дневной лимит исчерпан, остановка")
            sample = sample[:i - 1]
            break

        got = [c.get("article") for c in answer.get("candidates", [])]

        if not got and is_outage(answer.get("message")):
            outages += 1
            print(f"{i:>3}. {code:<20} обрыв")
        else:
            for k in hits:
                if correct in got[:k]:
                    hits[k] += 1
            mark = "+" if got[:1] == [correct] else "-"
            print(f"{i:>3}. {code:<20} {mark} ждали {correct}, "
                  f"получили {got[:3]}")
            if correct not in got[:3]:
                misses.append((code, correct, got[:3]))

        time.sleep(pause)

    answered = len(sample) - outages
    return {
        "sample": len(sample),
        "outages": outages,
        "answered": answered,
        "top1": hits[1] / answered if answered else 0,
        "top3": hits[3] / answered if answered else 0,
        "misses": misses,
    }


if __name__ == "__main__":
    catalog = load_catalog()
    pairs = build_pairs(catalog)
    print(f"Позиций в каталоге: {len(catalog)}")
    print(f"Пар с размеченным аналогом: {len(pairs)}\n")

    print("=== Стадия отбора кандидатов ===")
    print(f"{'порог':>6}{'top-1':>10}{'top-3':>10}{'в кандидатах':>16}")
    for t in THRESHOLDS:
        r = evaluate(catalog, pairs, t)
        print(f"{r['threshold']:>6}"
              f"{r['top1']:>9.1%}"
              f"{r['top3']:>10.1%}"
              f"{r['recall']:>16.1%}")

    print("\n=== Вся цепочка, выборка ===")
    res = evaluate_model(catalog, pairs, n=20)

    print(f"Пар пройдено: {res['sample']} из 20")
    print(f"Обрывов связи с моделью: {res['outages']}")
    print(f"Учтено ответов: {res['answered']}")
    print(f"top-1: {res['top1']:.1%}")
    print(f"top-3: {res['top3']:.1%}")

    if res["misses"]:
        print(f"\nПромахи ({len(res['misses'])}):")
        for code, correct, got in res["misses"]:
            print(f"  {code:<20} ждали {correct}, получили {got}")