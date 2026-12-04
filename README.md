# V1.2 — Windows installation compatibility

Python 3.15 is not a supported runtime for this release. Install 64-bit Python 3.11 alongside it, then double-click launch_windows.bat. The launcher uses a separate .venv311 environment and installs binary wheels only. It never uses your default Python 3.15. If no compatible wheel is available, installation stops with the package error rather than attempting a source build.

Manual CMD setup (from the extracted folder):

```cmd
py -3.11 -m venv .venv311
.venv311\Scripts\python.exe -m pip install --upgrade pip setuptools wheel --only-binary=:all:
.venv311\Scripts\python.exe -m pip install -r requirements.txt
.venv311\Scripts\python.exe -m pip check
.venv311\Scripts\python.exe -m streamlit run app.py
```

For Streamlit Cloud choose Python 3.11 in deployment settings. Do not upload .venv311. The following original documentation describes application operation; use the V1.2 commands above in place of older setup commands.

# PV String Test Report Generator

Streamlit app for the supplied Virginia Solar V1 Excel template. One PDF page per inverter certificate; 30 reports per block, 21 available string rows per report. The sample Block 9 scan is sideways: default rotation -90 degrees. Change rotation if needed.

## Deploy
1. Create a GitHub repository and upload the contents of this folder (not the ZIP itself), including templates/.
2. On https://share.streamlit.io create an app from that repository, branch main, entrypoint app.py.
3. In Advanced settings / Secrets optionally set `OPENAI_API_KEY = "your-key"`. Alternatively enter a key in the sidebar. Never commit a key. API billing is separate from ChatGPT subscriptions. Model defaults to gpt-4.1; change to an available vision-capable model supporting JSON mode if needed.
4. Deploy. No OS packages needed. Local run: `pip install -r requirements.txt` then `streamlit run app.py`.

## Use
Select block, upload PDF, use included template or upload matching V1 template. Extract all pages using vision API, or enter manually without a key. Review each page beside its original image, correct fields and rows, check review confirmation and save. Unreviewed pages are excluded. Duplicate inverter assignments block export. Missing inverters can be explicitly exported as blank drafts. The ZIP contains exactly 30 XLSX files. Source page and draft status are recorded in each report. Blank cells in partially transcribed rows are yellow. No signatures are copied, no acceptance calculations or inferred PASS values. The original template's static acceptance criteria remain intact, but the validation statement is changed to draft wording. Review is not engineering acceptance.

## Limitations
Handwritten OCR can misread digits and decimal points even when no warning is returned. Verify all entries. Images are sent to OpenAI when extraction is requested; ensure project authorization. The app expects one certificate per page, a consistent page orientation and the supplied 21-row template. Multi-page certificates require manual consolidation outside this version. Session data is temporary; download before closing. API calls run sequentially and can take several minutes. No free local OCR engine is included; manual entry is free. The live API and Streamlit Cloud deployment have not been tested in the build environment.

## V1.1 Windows setup
Install Python 3.11 from python.org. Extract the ZIP and open CMD in the folder containing app.py. Run `py -3.11 -m venv .venv`, then `.venv\Scripts\python.exe -m pip install -r requirements.txt`, then `.venv\Scripts\python.exe -m streamlit run app.py`. Alternatively double-click launch_windows.bat. The app now reads OPENAI_API_KEY from the environment as well as the sidebar and Streamlit secrets. Missing templates show an actionable error. Authentication, permission, missing-model and rate-limit errors stop the batch instead of repeating on every page. Template changes invalidate the previous export and review state. Python 3.11 is recommended for Cloud deployment as well. If deploying an existing repository, replace the source files and reboot the app. Never upload .venv or secrets.

## V1.3 automatic mode
Upload PDF, select block and rotation, enter API key and click Extract, Verify & Generate Reports. Two independent readings per page; a third on disagreement or warning. Exact majority used; unresolved values left blank. Duplicate or missing inverter identities yield blank draft reports. ZIP includes 30 XLSX files and a CSV verification log. AI agreement does not guarantee correct handwriting transcription. API costs increase with repeated readings. No manual approval required for export.

## V1.4 (supersedes previous extraction rules)
All nonblank readings are eligible for export regardless of agreement. Most frequent nonblank reading wins; ties use the latest nonblank reading. Disagreements and candidate values are logged. Block mismatches do not prevent export. Duplicate or unidentified inverter pages are exported as additional workbooks in Unassigned/ rather than discarded or silently assigned to another inverter. Exactly 30 numbered reports are still generated; missing certificates remain blank. No values are invented. Verify every report against its source before acceptance.
