from __future__ import annotations

import pandas as pd


def parse_excel_bytes(content: bytes) -> list[dict]:
    df = pd.read_excel(pd.io.common.BytesIO(content))
    df = df.fillna("")
    return df.to_dict(orient="records")
