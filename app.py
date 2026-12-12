import streamlit as st
from streamlit_quill import st_quill
import fitz  # PyMuPDF
import pytesseract
from PIL import Image
from weasyprint import HTML
import io
import base64

st.set_page_config(page_title="محرر PDF المرئي", layout="wide")
st.title("محرر مستندات PDF (قراءة ذكية وتعديل حر)")

def extract_clean_content(pdf_bytes):
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    html_parts = []
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        
        # 1. استخراج الصور الموجودة في الصفحة (مثل الشعارات والأختام)
        for img_info in page.get_images(full=True):
            xref = img_info[0]
            base_image = doc.extract_image(xref)
            img_bytes = base_image["image"]
            img_ext = base_image["ext"]
            # تجاهل الخلفيات الكبيرة جداً والتركيز على الشعارات والأيقونات
            if base_image["width"] < 1000 and base_image["height"] < 1000:
                b64_img = base64.b64encode(img_bytes).decode()
                html_parts.append(f'<p style="text-align: center;"><img src="data:image/{img_ext};base64,{b64_img}" style="max-width: 180px;"/></p>')
        
        # 2. تحويل الصفحة إلى صورة عالية الدقة وقراءتها بصرياً (OCR) لمنع تلاصق أو عكس الحروف العربية
        pix = page.get_pixmap(dpi=300)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        
        # قراءة العربي والإنجليزي معاً بدقة عالية
        text = pytesseract.image_to_string(img, lang="ara+eng", config="--psm 6")
        
        for line in text.split("\n"):
            clean_line = line.strip()
            if clean_line:
                html_parts.append(f'<p dir="auto">{clean_line}</p>')
                
    return "".join(html_parts)

uploaded_pdf = st.file_uploader("ارفع ملف الـ PDF هنا", type=["pdf"])

if uploaded_pdf:
    file_id = f"{uploaded_pdf.name}_{uploaded_pdf.size}"
    
    if st.session_state.get("current_file") != file_id:
        with st.spinner("جاري قراءة الملف وضبط النصوص العربية والإنجليزية بدقة..."):
            st.session_state.html_content = extract_clean_content(uploaded_pdf.read())
            st.session_state.current_file = file_id

    st.info("عدل، امسح، أو أضف أي نص أو صورة بحرية تامة أدناه:")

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
                    line-height: 1.7;
                    padding: 25px;
                    direction: rtl;
                    text-align: right;
                    font-size: 14px;
                }}
                p {{
                    margin: 6px 0;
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
