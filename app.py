import re
import json
import streamlit as st
import numpy_financial as npf

st.set_page_config(page_title="LoanTruth", page_icon="💡", layout="wide")

st.title("💡 LoanTruth")
st.subheader("Understand the real cost of a loan — before you accept it.")
st.caption("No Gemini key. No cloud AI. Files are processed locally on your computer.")

def money_num(value):
    if value is None:
        return None
    s = str(value).replace(",", "").replace("₹", "").replace("Rs.", "").replace("INR", "")
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    return float(m.group()) if m else None

def find_value(patterns, text):
    for pattern in patterns:
        m = re.search(pattern, text, re.I)
        if m:
            return m.group(1).replace(",", "").strip()
    return None

def extract_fields(text):
    patterns = {
        "loan_amount": [
            r"(?:loan amount|principal amount|amount borrowed|loan principal)[^\d₹]{0,30}(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)",
            r"(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d+)?)\s*(?:loan amount|principal)"
        ],
        "interest_rate": [
            r"(?:interest rate|rate of interest|roi|annual interest)[^\d]{0,25}([\d.]+)\s*%?",
            r"([\d.]+)\s*%\s*(?:per annum|p\.a\.|annual)"
        ],
        "tenure_months": [
            r"(?:tenure|loan term|duration|repayment period)[^\d]{0,25}(\d+)\s*(months?|mos?)",
            r"(\d+)\s*(months?|mos?)\s*(?:tenure|loan term)"
        ],
        "processing_fee": [
            r"(?:processing fee|processing charges)[^\d₹]{0,25}(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)"
        ],
        "other_fee": [
            r"(?:other charges|additional fee|documentation fee|platform fee)[^\d₹]{0,25}(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)"
        ],
        "emi": [
            r"(?:emi|monthly instalment|monthly installment)[^\d₹]{0,25}(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)"
        ]
    }
    return {key: find_value(value, text) for key, value in patterns.items()}

def read_upload(uploaded):
    name = uploaded.name.lower()
    raw = uploaded.getvalue()
    if name.endswith((".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp")):
        try:
            from PIL import Image
            import pytesseract
            import io
            img = Image.open(io.BytesIO(raw))
            return pytesseract.image_to_string(img)
        except ImportError:
            raise RuntimeError("Image OCR packages are missing. Run: pip install Pillow pytesseract")
        except Exception as e:
            raise RuntimeError(f"Could not OCR this image. Check that Tesseract OCR is installed. Details: {e}")
    if name.endswith(".pdf"):
        try:
            import fitz
            import io
            doc = fitz.open(stream=raw, filetype="pdf")
            chunks = []
            for page in doc:
                page_text = page.get_text("text").strip()
                if page_text:
                    chunks.append(page_text)
                else:
                    # Scanned page: render locally and run OCR.
                    try:
                        from PIL import Image
                        import pytesseract
                        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                        img = Image.open(io.BytesIO(pix.tobytes("png")))
                        chunks.append(pytesseract.image_to_string(img))
                    except ImportError:
                        chunks.append("")
            return "\n".join(chunks)
        except ImportError:
            raise RuntimeError("PDF package missing. Run: pip install PyMuPDF")
    raise RuntimeError("Unsupported file type. Upload PDF, PNG, JPG or JPEG.")

st.markdown("### 1. Upload your loan offer")
st.write("Upload a PDF, a screenshot, or a photo of the loan offer. Text extraction and OCR run locally.")
uploaded = st.file_uploader("Choose a loan document or image", type=["pdf", "png", "jpg", "jpeg"])

if uploaded:
    st.info(f"Selected: {uploaded.name}")
    if st.button("Read loan offer", type="primary"):
        with st.spinner("Reading your document locally..."):
            try:
                extracted_text = read_upload(uploaded)
                st.session_state["loan_text"] = extracted_text
                st.session_state["loan_fields"] = extract_fields(extracted_text)
                st.success("Document read. Please review the detected values below.")
                if not extracted_text.strip():
                    st.warning("No readable text was found. This may be a low-quality scan. You can enter the values manually below.")
            except Exception as e:
                st.error(str(e))

if "loan_text" in st.session_state and st.session_state["loan_text"].strip():
    with st.expander("View extracted document text"):
        st.text(st.session_state["loan_text"][:12000])

st.markdown("### 2. Confirm the loan details")
detected = st.session_state.get("loan_fields", {})
def default_num(key, fallback):
    v = money_num(detected.get(key))
    return float(v) if v is not None else fallback

c1, c2 = st.columns(2)
with c1:
    principal = st.number_input("Loan amount (₹)", min_value=0.0, value=default_num("loan_amount", 50000.0), step=1000.0)
    annual_rate = st.number_input("Annual interest rate (%)", min_value=0.0, value=default_num("interest_rate", 18.0), step=0.5)
    months = st.number_input("Tenure (months)", min_value=1, max_value=600, value=int(default_num("tenure_months", 12)), step=1)
with c2:
    processing_fee = st.number_input("Processing fee (₹)", min_value=0.0, value=default_num("processing_fee", 0.0), step=100.0)
    other_fee = st.number_input("Other upfront fees (₹)", min_value=0.0, value=default_num("other_fee", 0.0), step=100.0)
    interest_type = st.selectbox("Interest method", ["Reducing balance", "Flat interest"])

if st.button("Calculate true loan cost", type="primary"):
    if principal <= 0:
        st.error("Enter a loan amount greater than zero.")
    else:
        monthly_rate = annual_rate / 1200
        if interest_type == "Reducing balance":
            emi = principal / months if monthly_rate == 0 else principal * monthly_rate * (1 + monthly_rate)**months / ((1 + monthly_rate)**months - 1)
            total_interest = emi * months - principal
        else:
            total_interest = principal * (annual_rate / 100) * (months / 12)
            emi = (principal + total_interest) / months
        total_repayment = emi * months
        net_received = principal - processing_fee - other_fee
        cashflows = [net_received] + [-emi] * int(months)
        monthly_irr = npf.irr(cashflows)
        apr = ((1 + monthly_irr)**12 - 1) * 100 if monthly_irr is not None and monthly_irr > -1 else None
        st.markdown("### Your loan summary")
        a, b, c = st.columns(3)
        a.metric("You receive", f"₹{net_received:,.2f}")
        b.metric("Monthly EMI (estimate)", f"₹{emi:,.2f}")
        c.metric("Total repayment", f"₹{total_repayment:,.2f}")
        d, e, f = st.columns(3)
        d.metric("Total interest", f"₹{total_interest:,.2f}")
        e.metric("Upfront fees", f"₹{processing_fee + other_fee:,.2f}")
        f.metric("Estimated effective APR", f"{apr:.2f}%" if apr is not None else "Could not calculate")
        if processing_fee + other_fee > 0:
            st.warning("Fees reduce the money you actually receive. Compare the amount received with the total repayment, not just the advertised interest rate.")
        st.caption("APR is an estimate based on the entered cash flows and equal monthly repayments. Verify all values against the lender's official schedule.")
        st.download_button("Download summary as JSON", data=json.dumps({
            "loan_amount": principal, "annual_interest_rate_percent": annual_rate,
            "tenure_months": int(months), "processing_fee": processing_fee,
            "other_upfront_fees": other_fee, "amount_received": net_received,
            "estimated_emi": emi, "total_repayment": total_repayment,
            "estimated_effective_apr_percent": apr
        }, indent=2), file_name="loantruth_summary.json", mime="application/json")

st.divider()
st.caption("LoanTruth is an educational tool, not financial or legal advice. OCR can misread numbers. Always check and correct extracted details before relying on a calculation.")
