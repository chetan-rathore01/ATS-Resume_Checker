import re
import docx
import pdfplumber
from flask import Flask, render_template, request

app = Flask(__name__)

# --- Extract text from PDF ---
def extract_text_from_pdf(file_path):
    text = ""
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text

# --- Extract text from DOCX ---
def extract_text_from_docx(file_path):
    doc = docx.Document(file_path)
    return "\n".join([para.text for para in doc.paragraphs])

# --- Extract email & phone ---
def extract_contact(text):
    email = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}", text)
    phone = re.findall(r"\+?\d[\d -]{8,12}\d", text)
    return email, phone

# --- Keyword matching ---
def keyword_match(text, job_desc_keywords):
    found = [word for word in job_desc_keywords if word.lower() in text.lower()]
    missing = list(set(job_desc_keywords) - set(found))
    return found, missing


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        uploaded_file = request.files["resume"]
        keywords = request.form["keywords"].split(",")

        if uploaded_file.filename.endswith(".pdf"):
            resume_text = extract_text_from_pdf(uploaded_file)
        elif uploaded_file.filename.endswith(".docx"):
            resume_text = extract_text_from_docx(uploaded_file)
        else:
            return render_template("index.html", error="Unsupported file format!")

        email, phone = extract_contact(resume_text)
        found, missing = keyword_match(resume_text, keywords)

        return render_template("index.html",
                               email=email,
                               phone=phone,
                               found=found,
                               missing=missing,
                               keywords=keywords)

    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)
