import pandas as pd

PATH = "data/catalog.xlsm"
SHEET = "Холодильные столы"

COLS = {
    0: "article",
    2: "analog_1",
    3: "analog_2",
    4: "size",
    7: "volume_l",
    12: "note",
    15: "price",
    22: "temp_mode",
    23: "sections",
    24: "compressor",
    25: "purpose",
    26: "width",
    27: "doors",
}

TEMP_BY_PREFIX = {
    "СХС": "среднетемпературный",
    "НХС": "низкотемпературный",
    "УХС": "универсальный",
    "КХС": "комбинированный",
}

CATEGORIES = {
    "пицц": "Стол для пиццы",
    "кегерат": "Кегератор",
    "мороз": "Холодильно-морозильная тумба",
    "кондитер": "Кондитерский стол",
    "отход": "Стол для отходов",
    "салат": "Стол для салатов",
    "холодиль": "Стол холодильный"
}


def to_category(text):
    if pd.isna(text):
        return "Прочее"
    text = text.lower()
    for k, v in CATEGORIES.items():
        if k in text:
            return v
    return "Прочее"


def build_catalog(path=PATH, sheet=SHEET):
    raw = pd.read_excel(path, sheet_name=sheet, header=None, dtype=str)
    price_num = pd.to_numeric(raw[15], errors="coerce")

    # заголовки секций: текст есть, но ни цены, ни служебных характеристик нет
    is_header = raw[0].notna() & raw[22].isna() & price_num.isna()
    is_header &= ~raw[0].str.strip().str.startswith("(", na=False)
    is_desc = raw[0].str.contains(r"напряжение|рабочая температура|°С", na=False)
    is_header &= ~is_desc
    raw["group_raw"] = raw[0].where(is_header).ffill()

    # позиции: есть наименование и хотя бы цена либо служебные характеристики
    is_item = raw[0].notna() & (raw[22].notna() | price_num.notna())

    df = (raw.loc[is_item, list(COLS) + ["group_raw"]]
          .rename(columns=COLS)
          .reset_index(drop=True))

    df["price"] = pd.to_numeric(df["price"], errors="coerce").round()
    df["volume_l"] = pd.to_numeric(df["volume_l"], errors="coerce")
    df["sections"] = pd.to_numeric(df["sections"], errors="coerce")
    df["width"] = pd.to_numeric(df["width"], errors="coerce")
    size_norm = df["size"].str.replace(r"[*xXхХ]", "x", regex=True)
    dims = size_norm.str.extract(r"(\d+)x(\d+)x(\d+)")
    df[["length", "depth", "height"]] = dims.astype(float)

    df["temp_mode"] = df["temp_mode"].fillna(df["article"].str[:3].map(TEMP_BY_PREFIX))
    df["category"] = df["group_raw"].apply(to_category)
    for c in ["analog_1", "analog_2"]:
        df[c] = df[c].str.strip().replace({"": None, "_": None})
    return df


if __name__ == "__main__":
    df = build_catalog()
    print(df.shape)
    df.to_parquet("data/catalog_clean.parquet")
    print(df.to_string())
    # df.to_csv(path_or_buf="C:/Users/logot/PycharmProjects/PythonProject1/data/catalog_full.csv", index=False, encoding="utf-8-sig")
    # d = {"category": "Стол холодильный", "temp_mode": None, "sections": None, "model": "GNE 11/TN"}
