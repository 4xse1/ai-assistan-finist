import pandas as pd
from rapidfuzz import process

PATH = "data/catalog_clean.parquet"


def load_catalog(path=PATH):
    return pd.read_parquet(path)


def prefilter(df, temp_mode=None, category=None, sections=None):
    mask = pd.Series(True, index=df.index)
    if temp_mode is not None:
        mask &= df["temp_mode"] == temp_mode
    if category is not None:
        mask &= df["category"] == category
    if sections is not None:
        mask &= df["sections"] == sections
    return df[mask]


def fuzzy_rank(text, dframe, limit=20, threshold=70):
    parts = []
    for col in ["analog_1", "analog_2"]:
        matches = process.extract(text, dframe[col], limit=limit)
        idx = [m[2] for m in matches]
        part = dframe.loc[idx].copy()
        part["score"] = [m[1] for m in matches]
        parts.append(part)

    combined = pd.concat(parts)
    sorted_df = combined.sort_values('score', ascending=False)
    result = sorted_df[~sorted_df.index.duplicated(keep="first")]
    result = result[result["score"] >= threshold]
    return result


FILTER_FIELDS = ["category", "temp_mode", "sections"]
SIZE_FIELDS = ["length", "depth", "height"]

def search(catalog, params, query, threshold=70):
    filter_params = {k: v for k, v in params.items() if k in FILTER_FIELDS}
    if params.get("category") is None:
        return catalog.iloc[0:0]
    filtered_df = prefilter(catalog, **filter_params)
    if filtered_df.empty:
        for key in ["sections", "temp_mode"]:
            filter_params = {k: v for k, v in filter_params.items() if k != key}
            filtered_df = prefilter(catalog, **filter_params)
            if not filtered_df.empty:
                break
    if query:
        fuzzy_df = fuzzy_rank(query, filtered_df, threshold=threshold)
        if not fuzzy_df.empty:
            return fuzzy_df
    final_df = size_rank(filtered_df, params)
    return final_df


def size_rank(filt_df, p):
    present = [f for f in SIZE_FIELDS if p.get(f) is not None]
    if present:
        diff = pd.Series(0, index=filt_df.index)
        for f in present:
            diff += (filt_df[f].fillna(0) - p[f]).abs()
        filtered_df = filt_df.assign(size_diff=diff).sort_values(["size_diff", "price"])
    else:
        filtered_df = filt_df.sort_values("price")
    return filtered_df.head(15)


if __name__ == "__main__":
    df = load_catalog()
    params = {"category": "Стол холодильный", "temp_mode": "среднетемпературный",
              "length": 1400, "depth": 700, "height": 850}
    print(search(df, params, None).head())
    print(search(df, params, "SLE2-222GN").head())
