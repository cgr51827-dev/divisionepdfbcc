import io
import re
import zipfile

import fitz  # PyMuPDF
import streamlit as st

APP_USERNAME = "RECAP"
APP_PASSWORD = "Recap26@"

st.set_page_config(page_title="RECAP - Split PDF Pratiche", page_icon="📄", layout="centered")


def init_session():
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False


def login_view():
    st.title("RECAP - Accesso")
    st.write("Inserisci le credenziali per usare l'app.")
    with st.form("login_form", clear_on_submit=False):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Accedi", use_container_width=True)

    if submitted:
        if username == APP_USERNAME and password == APP_PASSWORD:
            st.session_state.authenticated = True
            st.success("Accesso effettuato.")
            st.rerun()
        else:
            st.error("Credenziali non valide.")


def extract_practice_number(text):
    patterns = [
        r"AFFIDAMENTO\s+PRATICA\s*N[°\.\:\-]?\s*(\d{6,})",
        r"AFFIDAMENTO\s+PRATICA\s*N\s*°\s*(\d{6,})",
        r"AFFIDAMENTO\s+PRATICA\s*N\s*\.\s*(\d{6,})",
    ]
    normalized = " ".join(text.replace("\n", " ").split())
    for pattern in patterns:
        match = re.search(pattern, normalized, flags=re.IGNORECASE)
        if match:
            return match.group(1)
    return None


def split_pdf_every_two_pages(pdf_bytes):
    source_doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    total_pages = len(source_doc)

    if total_pages == 0:
        raise ValueError("Il PDF è vuoto.")

    zip_buffer = io.BytesIO()
    created_files = []
    errors = []

    with zipfile.ZipFile(zip_buffer, "w", compression=zipfile.ZIP_DEFLATED) as zip_file:
        for start_page in range(0, total_pages, 2):
            end_page = min(start_page + 1, total_pages - 1)

            first_page_text = source_doc[start_page].get_text("text")
            practice_number = extract_practice_number(first_page_text)

            if not practice_number:
                errors.append(f"Numero pratica non trovato alla pagina {start_page + 1}.")
                continue

            chunk_doc = fitz.open()
            chunk_doc.insert_pdf(source_doc, from_page=start_page, to_page=end_page)

            pdf_output = io.BytesIO()
            chunk_doc.save(pdf_output)
            chunk_doc.close()

            filename = f"{practice_number}.pdf"
            zip_file.writestr(filename, pdf_output.getvalue())
            created_files.append(filename)

    source_doc.close()
    zip_buffer.seek(0)
    return zip_buffer.getvalue(), created_files, errors


def app_view():
    col1, col2 = st.columns([4, 1])
    with col1:
        st.title("📄 RECAP - Split PDF Pratiche")
    with col2:
        if st.button("Logout", use_container_width=True):
            st.session_state.authenticated = False
            st.rerun()

    st.write(
        "Carica un PDF. L'app dividerà il file ogni 2 pagine, "
        "leggerà il numero dopo AFFIDAMENTO PRATICA N° "
        "nella prima pagina di ogni blocco e creerà uno ZIP con i PDF rinominati."
    )

    uploaded_file = st.file_uploader("Carica il PDF", type=["pdf"])

    if uploaded_file:
        st.info(f"File caricato: {uploaded_file.name}")
        if st.button("Elabora PDF", type="primary", use_container_width=True):
            try:
                with st.spinner("Elaborazione in corso..."):
                    zip_bytes, created_files, errors = split_pdf_every_two_pages(uploaded_file.read())

                if created_files:
                    st.success(f"Elaborazione completata. File creati: {len(created_files)}")
                    st.download_button(
                        label="Scarica ZIP",
                        data=zip_bytes,
                        file_name="pratiche.zip",
                        mime="application/zip",
                        use_container_width=True,
                    )
                    with st.expander("Mostra file creati"):
                        for name in created_files:
                            st.write(f"- {name}")

                if errors:
                    st.warning("Alcuni blocchi non sono stati elaborati:")
                    for err in errors:
                        st.write(f"- {err}")

                if not created_files and errors:
                    st.error("Nessun file creato. Controlla il formato del PDF.")
            except Exception as e:
                st.error(f"Errore durante l'elaborazione: {e}")


init_session()
if not st.session_state.authenticated:
    login_view()
else:
    app_view()