"""GateCheck: extract delivery-label evidence and compare it with one selected PO line."""
import os, re, shutil, subprocess, time
from pathlib import Path
from typing import Any

FIELDS = {
    "po": r"^\s*PO(?:\s+NUMBER)?\s*[:=]\s*([A-Z0-9][A-Z0-9-]{1,39})\s*$",
    "item": r"^\s*(?:ITEM|MODEL|SKU)\s*[:=]\s*([A-Z0-9][A-Z0-9-]{1,39})\s*$",
    "quantity": r"^\s*(?:QTY|QUANTITY)\s*[:=]\s*([1-9][0-9]{0,5})\s*$",
    "location": r"^\s*(?:BAY|LOCATION)\s*[:=]\s*([A-Z0-9][A-Z0-9-]{1,39})\s*$",
}

def check_order(order: dict) -> dict:
    if not isinstance(order, dict):
        raise ValueError("Select a valid purchase-order line.")
    out = {}
    for field in FIELDS:
        value = order.get(field)
        if field == "quantity":
            if type(value) is not int or not 1 <= value <= 999999:
                raise ValueError("PO quantity must be a whole number from 1 to 999999.")
        else:
            if not isinstance(value, str) or not re.fullmatch(r"[A-Z0-9][A-Z0-9-]{1,39}", value.strip().upper()):
                raise ValueError(f"PO {field} must be a 2–40 character letters/numbers/hyphens code.")
            value = value.strip().upper()
        out[field] = value
    ref = order.get("line")
    if type(ref) is not int or not 1 <= ref <= 999999:
        raise ValueError("Enter a positive purchase-order line number.")
    out["line"] = ref
    return out

def reconcile(order: dict, lines: list[dict[str, Any]], source: str, elapsed_ms: int = 0) -> dict:
    result = []
    for field, pattern in FIELDS.items():
        candidates = []
        for line in lines:
            match = re.fullmatch(pattern, line["text"], re.I)
            if not match:
                continue
            value = int(match[1]) if field == "quantity" else match[1].upper()
            candidates.append({"value": value, **line})
        distinct = {c["value"] for c in candidates}
        usable = bool(candidates and len(distinct) == 1 and all(c.get("confidence", 0) >= 70 for c in candidates))
        if source=="manual transcription":
            candidates = [{k:v for k,v in c.items() if k!="confidence"} for c in candidates]
        expected = order[field]
        observed = candidates[0]["value"] if usable else None
        status = "unclear" if not usable else ("match" if expected == observed else "mismatch")
        result.append(dict(field=field, expected=expected, observed=observed, status=status, evidence=candidates,
                           confidence=(min(x["confidence"] for x in candidates) if usable and source=="photo OCR" else None)))
    by_field = {x["field"]:x for x in result}
    uncertain = any(x["status"] == "unclear" for x in result)
    different = [x["field"] for x in result if x["status"] == "mismatch"]
    if different:
        decision = "HOLD"
        instruction = "Keep the delivery unsigned and ask the receiving lead to check the discrepant evidence."
        if different == ["quantity"] and not uncertain and by_field["quantity"]["observed"] < order["quantity"]:
            instruction = "Recount before signing: the label declares fewer units than this PO line."
    elif uncertain:
        decision = "REVIEW"
        instruction = "Retake the label photo or verify the missing or conflicting fields by hand."
    else:
        decision = "MATCH"
        instruction = "All visible fields match. Count the physical items before signing."
    return {"decision":decision,"next_action":instruction,"source":source,
            "po_reference":f"{order['po']} / line {order['line']}","checks":result,
            "decision_confidence":(min(c["confidence"] for c in result) if source=="photo OCR" and not uncertain else None),
            "confidence_note":"Lowest OCR word score (0–100), not a calibrated probability; null means unscored or uncertain.",
            "runtime_ms":elapsed_ms,"external_model_cost_usd":0,
            "engine":"Tesseract OCR (English, local)" if source=="photo OCR" else "Manual transcription (no model)"}

def tesseract_binary():
    configured = os.environ.get("TESSERACT_BIN")
    if configured:
        return configured
    installed = shutil.which("tesseract")
    if installed:
        return installed
    if os.name == "nt":
        candidate = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Tesseract-OCR" / "tesseract.exe"
        if candidate.is_file():
            return str(candidate)
    return "tesseract"

def photo_lines(data: bytes) -> list[dict]:
    if len(data)>5_000_000:
        raise ValueError("Photo must be under 5 MB.")
    if not (data.startswith(b"\x89PNG\r\n\x1a\n") or data.startswith(b"\xff\xd8\xff")):
        raise ValueError("Upload a PNG or JPEG photo.")
    try:
        proc = subprocess.run([tesseract_binary(),"stdin","stdout","-l","eng","--psm","6","tsv"],
                              input=data, capture_output=True, timeout=12, check=False)
    except FileNotFoundError:
        raise RuntimeError("Tesseract was not found. Install it or set TESSERACT_BIN.")
    except subprocess.TimeoutExpired:
        raise ValueError("The photo took too long to read. Crop to the label and retry.")
    if proc.returncode:
        raise ValueError("Could not read this photo. Retake it as a clear PNG or JPEG.")
    groups = {}
    for row in proc.stdout.decode("utf-8","replace").splitlines()[1:]:
        cols = row.split("\t",11)
        if len(cols)!=12 or cols[0]!="5" or not cols[11].strip():
            continue
        groups.setdefault(tuple(cols[1:5]), []).append((cols[11].strip(),max(0,float(cols[10])),tuple(map(int,cols[6:10]))))
    def evidence(n, row):
        boxes = [b for _,_,b in row]
        x0 = min(x for x,y,w,h in boxes)
        y0 = min(y for x,y,w,h in boxes)
        x1 = max(x+w for x,y,w,h in boxes)
        y1 = max(y+h for x,y,w,h in boxes)
        return {"line":n,"text":" ".join(w for w,_,_ in row),
                "confidence":round(min(v for _,v,_ in row)),
                "photo_box_px":[x0,y0,x1-x0,y1-y0]}
    return [evidence(n,row) for n,row in enumerate(groups.values(),1)]

def analyze(order: dict, *, photo: bytes | None = None, transcription: str | None = None) -> dict:
    start = time.perf_counter()
    order = check_order(order)
    if (photo is None)==(transcription is None):
        raise ValueError("Provide exactly one photo or a manual transcription.")
    if photo is not None:
        lines = photo_lines(photo)
        source = "photo OCR"
    else:
        if not isinstance(transcription,str) or not 1 <= len(transcription) <= 8000:
            raise ValueError("Enter a manual transcription of up to 8,000 characters.")
        lines = [{"line":i,"text":line,"confidence":100} for i,line in enumerate(transcription.splitlines(),1) if line.strip()]
        source = "manual transcription"
    out = reconcile(order,lines,source)
    out["runtime_ms"] = round(1000*(time.perf_counter()-start))
    return out
