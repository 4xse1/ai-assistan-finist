from config import client, MODEL
from search import load_catalog
import json
import re

df = load_catalog()

with open('prompts/extract.txt', encoding='utf-8') as f:
    prompt = f.read()

lst_cats = df["category"].unique().tolist()
lst_temps = df["temp_mode"].unique().tolist()
allowed = {"category": lst_cats, "temp_mode": lst_temps}
model = MODEL

EMPTY_CARD = {"category": None, "temp_mode": None, "sections": None, "model": None,
              "length": None, "depth": None, "height": None, "volume_l": None}


def extraction(text):
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt + '\n' + "Заявка: " + text}],
        temperature=0
    )
    if not response.choices:
        card = dict(EMPTY_CARD)
        card["error"] = True
        return card
    content = response.choices[0].message.content
    try:
        card = json.loads(content)
    except json.JSONDecodeError:
        card = dict(EMPTY_CARD)
        card["error"] = True
    for field, values in allowed.items():
        if card.get(field) not in values:
            card[field] = None
    for i in ['sections', 'length', 'depth', 'volume_l', 'height']:
        value = card.get(i)
        if not isinstance(card.get(i), int) and card.get(i) is not None:
            try:
                card[i] = int(card.get(i))
            except (ValueError, TypeError):
                match = re.search(r"\d+", str(value))
                card[i] = int(match.group()) if match else None

    return card


if __name__ == "__main__":
    zayavka = "Низкотемпературный стол для пиццы GNE 11/TN"
    print(extraction(zayavka))
