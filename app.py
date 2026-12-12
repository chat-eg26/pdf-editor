import streamlit as st
from streamlit_quill import st_quill
import fitz  # PyMuPDF
from pdf2docx import Converter
import mammoth
from weasyprint import HTML
import os

st.set_page_config(page_title="محرر PDF المرئي", layout="wide")
st.title("محرر مستندات PDF (واجهة تشبه Word)")

uploaded_pdf = st.file_uploader("ارفع ملف الـ PDF هنا", type=["pdf"])

if uploaded_pdf:
    file_id = f"{uploaded_pdf.name}_{uploaded_pdf.size}"
    
    if st.session_state.get("current_file") != file_id:
        with open("input.pdf", "wb") as f:
            f.write(uploaded_pdf.getbuffer())

        # تحويل PDF إلى Word مع الحفاظ على التنسيق والجداول والصور
        cv = Converter("input.pdf")
        cv.convert("temp.docx")
        cv.close()

        # تحويل Word إلى HTML لعرضه داخل المحرر المرئي
        with open("temp.docx", "rb") as docx_file:
            result = mammoth.convert_to_html(docx_file)
            st.session_state.html_content = result.value
            st.session_state.current_file = file_id

    st.info("عدل النص بحرية تامة أدناه (تغيير الخط، الحجم، الألوان، المسح، الإضافة، أو إدراج صورة) كأنك في برنامج Word:")

    # شريط أدوات متكامل يشبه Word
    toolbar_options = [
        [{"header": [1, 2, 3, False]}],
        ["bold", "italic", "underline", "strike"],
        [{"color": []}, {"background": []}],
        [{"align": []}, {"direction": "rtl"}],
        [{"list": "ordered"}, {"list": "bullet"}],
        ["image", "clean"]
    ]

    # المحرر المرئي المفتوح
    edited_html = st_quill(
        value=st.session_state.html_content,
        html=True,
        toolbar=toolbar_options,
        key="word_like_editor"
    )

    if st.button("حفظ وتحميل الملف بصيغة PDF"):
        # تغليف المحتوى بتنسيق يدعم العربية والإنجليزية والحدود بشكل سليم
        full_html = f"""
        <!DOCTYPE html>
        <html dir="auto">
        <head>
            <meta charset="utf-8">
            <style>
                body {{
                    font-family: 'DejaVu Sans', 'Arial', sans-serif;
                    line-height: 1.6;
                    padding: 20px;
                    direction: auto;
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
