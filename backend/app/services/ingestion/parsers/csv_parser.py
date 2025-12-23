from __future__ import annotations

import pandas as pd


def parse_csv_bytes(content: bytes) -> list[dict]:
    df = pd.read_csv(pd.io.common.BytesIO(content))
    df = df.fillna("")
    return df.to_dict(orient="records")
