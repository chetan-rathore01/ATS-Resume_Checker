import re
import docx
import pdfplumber
import psycopg2
from flask import Flask, render_template, request

app = Flask(__name__)


db = psycopg2.connect(
    "postgresql://ats_resume_user:yKvRyjtmhjJMVb4gN1ml0S7d29na2aVW@dpg-d7gaiu28qa3s73dmc9ig-a/ats_resume"
)

cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS resume_results (
    id SERIAL PRIMARY KEY,
    email TEXT,
    phone TEXT,
    matched_keywords TEXT,
    missing_keywords TEXT,
    ats_score FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
""")
db.commit()

    #PDF TEXT EXTRACTION 
def extract_text_from_pdf(file):
    text = ""
    with pdfplumber.open(file) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text

#DOCX TEXT EXTRACTION 
def extract_text_from_docx(file):
    doc = docx.Document(file)
    return "\n".join([para.text for para in doc.paragraphs])

# ------------------ EMAIL & PHONE EXTRACTION ------------------
def extract_contact(text):
    email = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    phone = re.findall(r"\+?\d[\d -]{8,12}\d", text)
    return email, phone

# ------------------ KEYWORD MATCHING ------------------
def keyword_match(text, job_desc_keywords):
    found = []
    missing = []

    for word in job_desc_keywords:
        pattern = r"\b" + re.escape(word.strip()) + r"\b"
        if re.search(pattern, text, re.IGNORECASE):
            found.append(word.strip())
        else:
            missing.append(word.strip())

    return found, missing


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        uploaded_file = request.files["resume"]
        keywords = request.form["keywords"].split(",")

        filename = uploaded_file.filename or ""
        if filename.endswith(".pdf"):
            resume_text = extract_text_from_pdf(uploaded_file)
        elif filename.endswith(".docx"):
            resume_text = extract_text_from_docx(uploaded_file)
        else:
            return render_template("index.html", error="Unsupported file format!")

        email, phone = extract_contact(resume_text)
        found, missing = keyword_match(resume_text, keywords)

        # ------------------ ATS SCORE ------------------
       
        score = round((len(found) / len(keywords)) * 100, 2)
       
        # ------------------ STORE IN MYSQL ------------------
        save_option = request.form.get("save_data")
        if save_option == "yes":
            insert_query = """
            INSERT INTO resume_results
            (email, phone, matched_keywords, missing_keywords, ats_score)
            VALUES (%s, %s, %s, %s, %s)
            """

            values = (
                ", ".join(email),
                ", ".join(phone),
                ", ".join(found),
                ", ".join(missing),
                score
            )

            cursor.execute(insert_query, values)
            db.commit()
        return render_template("index.html",
                               email=email,
                               phone=phone,
                               found=found,
                               missing=missing,
                               keywords=keywords,
                               score=score)

    return render_template("index.html")


# ------------------ DASHBOARD ROUTE ------------------
@app.route("/dashboard")
def dashboard():
    cursor.execute("SELECT * FROM resume_results ORDER BY created_at DESC")
    data = cursor.fetchall()
    return render_template("dashboard.html", data=data)


if __name__ == "__main__":
    app.run(debug=True)