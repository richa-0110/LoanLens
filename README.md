# LoanTruth — No API, PDF + Image Version

LoanTruth helps users understand the real cost of a loan. It accepts PDF, PNG, JPG and JPEG uploads, extracts text locally, detects common loan fields, and lets the user correct them before calculating an estimated effective APR.

## Requirements
- Python 3.10+
- Tesseract OCR installed on the computer for image OCR and scanned-PDF OCR.
- No Gemini API key or cloud AI account is required.

## Install and run (Mac)
Open Terminal in this folder, then run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
brew install tesseract
streamlit run app.py
```

If Homebrew is not installed, install it from https://brew.sh and then run `brew install tesseract`.

## Supported uploads
- Text-based PDF: local text extraction.
- Scanned PDF: local OCR using Tesseract.
- PNG/JPG/JPEG: local OCR using Tesseract.

OCR may make mistakes, especially on blurry images or unusual layouts. Review and correct every detected value before calculating. The calculator assumes equal monthly repayments and gives an estimate, not a lender-certified APR.

## Important
This is an educational prototype. It does not connect to lenders and does not provide financial advice.
