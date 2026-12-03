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
