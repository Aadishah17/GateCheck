# GateCheck
**Kaya AI Grand Challenge · Track 02, Contextual Intelligence**

GateCheck helps a site receiving lead check whether a shipping label matches one purchase-order line before signing. Take or upload a photo of **only the label**, enter the PO line, and get a structured decision with the text read from the photo and the expected PO values. The same engine is available to Amber through MCP.

## Run the web demo locally
1. Install Python 3.10+ and [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html) with English language data. On Windows, the agent detects the standard Program Files installation. For another location, add the executable directory to PATH or set TESSERACT_BIN in the server environment.
2. Open a terminal in this folder and run `python server.py` (or `py server.py` on Windows).
3. Open http://127.0.0.1:8080. Select **Short count**, then **Check delivery**. Try Match, Wrong item and Conflicting quantity. To test a real capture, photograph a printed fictional label with your phone, then transfer and upload the PNG or JPEG. The local server binds only to this computer; it is not a hosted mobile service.
4. Use **Download decision JSON** to see the same decision an agent can consume. A manual transcription exists as a separate fallback, explicitly tagged as such. It is not used in the OCR tests.

## Connect an MCP client
Use a virtual environment if preferred; install the MCP server dependency with `python -m pip install -r requirements.txt`, then configure a local stdio server. For example, in a common MCP configuration format:

```json
{
  "mcpServers": {
    "gatecheck": {
      "command": "python",
      "args": ["/absolute/path/to/gatecheck/mcp_server.py"]
    }
  }
}
```

Use the full Python executable path if the host does not inherit your environment. The tool is `check_delivery_label`. Arguments: `po`, `line`, `item`, `quantity`, `location`, and exactly one of `photo_base64` (PNG/JPEG) or `transcription`. Test an end-to-end call with `python tests/smoke_mcp.py`. No Kaya credentials or access to a live Amber instance were used. The optional browser UI uses the local JSON POST endpoint `/api/check`.

## Decisions and data
- **MATCH:** all four fields match; a person still counts the physical items before signing.
- **HOLD:** at least one field has high-enough OCR evidence that does not match. A short count is a *label discrepancy*, not proof of a physical shortage.
- **REVIEW:** if nothing is clearly wrong but any evidence is missing, conflicting or below the OCR threshold, request a new photo or manual check. No guess is passed off as a match.

Each field reports the expected value, observed value if usable, the label line and text, and OCR scores and photo coordinates (when available). Confidence is the lowest relevant Tesseract word score, not a calibrated probability; unresolved outcomes and manual input are not given a decision score. The prototype expects visibly named fields (`PO:`, `ITEM:`, `QTY:`, `BAY:`), one PO line and Latin-character codes. It is not field-validated on arbitrary real delivery labels.

The PO and four bundled label images are **fictional team-created fixtures**, not manufacturer records or client data. `fixtures/make_labels.py` regenerates them with Pillow and DejaVu Sans Mono. No data, pictures of real people, tracking, cloud model call, or automatic receiving authorization is required. Uploaded photos are processed locally without an application database.

## Models, cost and tests
- Verified on Windows with Tesseract **5.4.0.20240606** and the English model. Field comparison is deterministic. There are **$0 external model fees** per check. Local CPU and equipment costs are excluded.
- A local MCP client uploaded each of the four fictional PNG fixtures. OCR and comparison took **114–125 ms** per image in this run. These timings exclude tool startup and transport. All seven unit tests passed, including the OCR fixture test. Field accuracy on real camera images remains unmeasured.
- Run `python -m unittest discover -s tests -v` and `python tests/smoke_mcp.py`.
- [Watch the demo](submission/GateCheck-demo.mp4) or [open the pitch deck](submission/GateCheck-pitch.pdf).

## Credits and disclosure
Built for the Kaya AI Grand Challenge during the submission window, with AI assistance for the scaffold, implementation and tests. The team should review sources, run and extend the project, and add its real names, affiliations and contribution notes before publishing.
