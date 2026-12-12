import streamlit as st
from pdf2docx import Converter
from docx import Document
from docx.shared import Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
import subprocess
import os

st.set_page_config(page_title="محرر ملفات PDF", layout="wide")
st.title("تعديل ملفات PDF (عربي وإنجليزي) بالكامل")

uploaded_pdf = st.file_uploader("ارفع ملف الـ PDF هنا", type=["pdf"])

if uploaded_pdf:
    with open("input.pdf", "wb") as f:
        f.write(uploaded_pdf.getbuffer())

    if "converted" not in st.session_state:
        cv = Converter("input.pdf")
        cv.convert("editable.docx")
        cv.close()
        st.session_state.converted = True

    doc = Document("editable.docx")

    st.subheader("1. تعديل أو حذف الأسطر الموجودة")
    st.info("يمكنك تعديل أي كلمة أو جملة، أو مسح محتوى السطر بالكامل لحذفه.")

    paragraphs_data = []
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip():
            new_text = st.text_input(f"سطر {i+1}", value=p.text, key=f"p_{i}")
            paragraphs_data.append((p, new_text))

    st.subheader("2. إضافة سطر جديد")
    new_line = st.text_input("اكتب النص الجديد هنا (اتركه فارغاً إذا لم ترد الإضافة)")
    is_arabic = st.checkbox("محاذاة لليمين (للغة العربية)", value=True)

    st.subheader("3. إضافة صورة في نهاية الملف")
    uploaded_img = st.file_uploader("اختر صورة لإضافتها (اختياري)", type=["png", "jpg", "jpeg"])
    img_width = st.slider("عرض الصورة بالبوصة", 1.0, 6.0, 3.0)

    if st.button("حفظ التعديلات وتحميل الـ PDF الجديد"):
        for p, updated_text in paragraphs_data:
            p.text = updated_text

        if new_line.strip():
            added_p = doc.add_paragraph(new_line)
            if is_arabic:
                added_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

        if uploaded_img:
            with open("temp_img.png", "wb") as img_f:
                img_f.write(uploaded_img.getbuffer())
            doc.add_picture("temp_img.png", width=Inches(img_width))

        doc.save("modified.docx")

        subprocess.run(["libreoffice", "--headless", "--convert-to", "pdf", "modified.docx"])

        with open("modified.pdf", "rb") as final_pdf:
            st.success("تم التعديل بنجاح!")
            st.download_button(
                label="تحميل ملف الـ PDF المعدل",
                data=final_pdf,
                file_name="edited_document.pdf",
                mime="application/pdf"
            )
