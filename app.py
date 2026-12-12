import streamlit as st
from streamlit_quill import st_quill
from pdf2docx import Converter
import mammoth
from weasyprint import HTML
from bs4 import BeautifulSoup
import re

st.set_page_config(page_title="محرر PDF المرئي", layout="wide")
st.title("محرر مستندات PDF (واجهة تشبه Word)")

def fix_arabic_line(text):
    # فصل الكلمات العربية الملتصقة ببعضها (مثل: إيصالالتحويل -> إيصال التحويل)
    text = re.sub(r'([ء-ي])(ال[ء-ي]{2,})', r'\1 \2', text)
    text = re.sub(r'(إيصال|تفاصيل|اسم|رقم|حالة|نوع|تاريخ|سبب|مبلغ|اجمالي|العمولة|العملة|البنك|الحساب|المرسل|المستفيد|التحويل|الطلب|الداخلي|المرجعي)([ء-ي])', r'\1 \2', text)
    text = re.sub(r'([ء-ي])(إيصال|تفاصيل|اسم|رقم|حالة|نوع|تاريخ|سبب|مبلغ|اجمالي|العمولة|العملة|البنك|الحساب|المرسل|المستفيد|التحويل|الطلب|الداخلي|المرجعي)', r'\1 \2', text)
    
    # إصلاح ترتيب الجمل العربية المعكوسة (التي كُتبت من اليسار لليمين في الـ PDF)
    words = text.split()
    arabic_words = [w for w in words if re.search(r'[ء-ي]', w)]
    if len(arabic_words) > 1:
        # عكس ترتيب الكلمات العربية فقط مع الإبقاء على الأرقام والإنجليزية في مكانها
        rev_arabic = arabic_words[::-1]
        idx = 0
        fixed_words = []
        for w in words:
            if re.search(r'[ء-ي]', w):
                fixed_words.append(rev_arabic[idx])
                idx += 1
            else:
                fixed_words.append(w)
        return " ".join(fixed_words)
    return text

def clean_html_arabic(html_str):
    soup = BeautifulSoup(html_str, "html.parser")
    for text_node in soup.find_all(string=True):
        if re.search(r'[ء-ي]', text_node):
            fixed = fix_arabic_line(str(text_node))
            text_node.replace_with(fixed)
    return str(soup)

uploaded_pdf = st.file_uploader("ارفع ملف الـ PDF هنا", type=["pdf"])

if uploaded_pdf:
    file_id = f"{uploaded_pdf.name}_{uploaded_pdf.size}"
    
    if st.session_state.get("current_file") != file_id:
        with open("input.pdf", "wb") as f:
            f.write(uploaded_pdf.getbuffer())

        cv = Converter("input.pdf")
        cv.convert("temp.docx")
        cv.close()

        with open("temp.docx", "rb") as docx_file:
            result = mammoth.convert_to_html(docx_file)
            cleaned_html = clean_html_arabic(result.value)
            st.session_state.html_content = cleaned_html
            st.session_state.current_file = file_id

    st.info("عدل النص بحرية تامة أدناه كأنك في برنامج Word:")

    toolbar_options = [
        [{"header": [1, 2, 3, False]}],
        ["bold", "italic", "underline", "strike"],
        [{"color": []}, {"background": []}],
        [{"align": []}, {"direction": "rtl"}],
        [{"list": "ordered"}, {"list": "bullet"}],
        ["image", "clean"]
    ]

    edited_html = st_quill(
        value=st.session_state.html_content,
        html=True,
        toolbar=toolbar_options,
        key="word_like_editor"
    )

    if st.button("حفظ وتحميل الملف بصيغة PDF"):
        full_html = f"""
        <!DOCTYPE html>
        <html dir="rtl" lang="ar">
        <head>
            <meta charset="utf-8">
            <style>
                body {{
                    font-family: 'DejaVu Sans', 'Arial', sans-serif;
                    line-height: 1.6;
                    padding: 20px;
                    direction: rtl;
                    text-align: right;
                }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin-bottom: 15px;
                }}
                td, th {{
                    border: 1px solid #999;
                    padding: 8px;
                }}
                img {{
                    max-width: 100%;
                    height: auto;
                }}
            </style>
        </head>
        <body>
            {edited_html}
        </body>
        </html>
        """

        HTML(string=full_html).write_pdf("final_output.pdf")

        with open("final_output.pdf", "rb") as pdf_out:
            st.success("تم إنشاء ملف الـ PDF الجديد بنجاح!")
            st.download_button(
                label="تحميل ملف الـ PDF المعدل",
                data=pdf_out,
                file_name="edited_document.pdf",
                mime="application/pdf"
            )
