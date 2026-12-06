"""Amber-facing GateCheck MCP server over stdio."""
import base64
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel
from typing import Any
from agent import analyze

mcp = FastMCP("GateCheck")

class Decision(BaseModel):
    decision: str
    next_action: str
    source: str
    po_reference: str
    checks: list[dict[str, Any]]
    decision_confidence: int | None
    confidence_note: str
    runtime_ms: int
    external_model_cost_usd: int
    engine: str

@mcp.tool()
def check_delivery_label(
    po: str, line: int, item: str, quantity: int, location: str,
    photo_base64: str | None = None, transcription: str | None = None,
) -> Decision:
    """Compare one purchased item with a label photo or manual transcription.

    Supply exactly one of photo_base64 (PNG/JPEG encoded as standard base64, max
    5 MB decoded) or transcription (PO:, ITEM:, QTY: and BAY: lines). Returns
    MATCH, HOLD or REVIEW with evidence and a human next action; never signs off.
    """
    if photo_base64 is not None and len(photo_base64) > 6_666_668:
        raise ValueError("Photo must be under 5 MB.")
    photo = base64.b64decode(photo_base64,validate=True) if photo_base64 is not None else None
    return Decision(**analyze(dict(po=po,line=line,item=item,quantity=quantity,location=location),
                              photo=photo,transcription=transcription))

if __name__ == "__main__":
    mcp.run(transport="stdio")
