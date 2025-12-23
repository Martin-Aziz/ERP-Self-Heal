from __future__ import annotations

import xml.etree.ElementTree as ET


def parse_xml_bytes(content: bytes) -> list[dict]:
    root = ET.fromstring(content)
    items: list[dict] = []

    # MVP: treat any repeated child nodes as records.
    # <invoices><invoice>...</invoice></invoices> => list of invoice dicts
    # <items><item>...</item></items> => list of item dicts
    children = list(root)
    if not children:
        return items

    # If root has a single wrapper child which has many children, use that.
    if len(children) == 1 and len(list(children[0])) > 0:
        children = list(children[0])

    for child in children:
        record: dict[str, str] = {}
        for el in list(child):
            record[el.tag] = (el.text or "").strip()
        if record:
            items.append(record)
    return items
