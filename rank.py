from config import client, MODEL
import pandas as pd
import json
import time

model = MODEL
with open('prompts/rank.txt', encoding='utf-8') as f:
    prompt = f.read()


def ranking(card_info, df_candidates):
    if card_info.get("error"):
        return json.dumps({"candidates": [], "message": "Не удалось обработать заявку, попробуйте ещё раз"},
                          ensure_ascii=False)
    if df_candidates.empty:
        return json.dumps({"candidates": [],
                           "message": "Запрошенное оборудование не относится к товарной группе Холодильные столы. Проверьте другие разделы каталога."},
                          ensure_ascii=False)
    df_candidates = df_candidates[
        ["article", "size", "depth", "volume_l", "note", "price", "temp_mode", "sections", "doors", "analog_1",
         "analog_2"]]
    df_candidates = df_candidates.where(pd.notnull(df_candidates), None)
    d = df_candidates.head(15).to_dict(orient="records")
    json_string = json.dumps(d, ensure_ascii=False)
    json_card = json.dumps(card_info, ensure_ascii=False)
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user",
                   "content": f"{prompt}\nКарточка с информацией: {json_card}\nКарточки кандидатов: {json_string}"}],
        temperature=0
    )
    if not response.choices:
        return json.dumps({"candidates": [], "message": "Модель не ответила, попробуйте ещё раз"}, ensure_ascii=False)
    content = response.choices[0].message.content
    try:
        answer = json.loads(content)
    except json.JSONDecodeError:
        return json.dumps({"candidates": [], "message": "Не удалось разобрать ответ модели"}, ensure_ascii=False)
    allowed = set(c["article"] for c in d)
    answer["candidates"] = [c for c in answer.get("candidates", []) if c.get("article") in allowed]
    if not answer["candidates"] and not answer.get("message"):
        answer["message"] = "Подходящий аналог не найден"
    return json.dumps(answer, ensure_ascii=False)


if __name__ == "__main__":
    from search import load_catalog, search
    from extract import extraction

    df = load_catalog()
    # tests = [
    #     "Нужен стол холодильный 1400х700х850, среднетемпературный",
    #     "Морозильный стол на 3 двери",
    #     "Ледогенератор чешуйчатого льда 200 кг/сутки",
    #     "Добрый день, клиенту нужен стол типа GNE 11/TN, только подешевле, срочно",
    #     "Стол холодильный Gastrorag SNACK 2100, 1810х700х850, среднетемпературный",
    #     "Стол холодильный GNE 11/TN",
    #     "Стол холодильный HICOLD SN 2/TN",
    # ]
    tests = [
        "Стол холодильный GNE 11/TN",
    ]
    for number, text in enumerate(tests, start=1):
        print(f"===Тест{number}: {text}===")
        card = extraction(text)
        print("Карточка:", card)
        candidates = search(df, card, card.get("model"))
        print(ranking(card, candidates))
        print()
        time.sleep(3)
