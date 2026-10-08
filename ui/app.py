import requests
import streamlit as st

st.title("DocuMind: Chat with your documents")

st.subheader("Step 1: Upload a document (optional)")
uploaded_file = st.file_uploader("Upload a .txt or .pdf file", type=["txt", "pdf"])

if uploaded_file is not None:
    if st.button("Process document"):
        files = {"file": (uploaded_file.name, uploaded_file.getvalue())}
        response = requests.post("http://127.0.0.1:8000/upload", files=files)
        data = response.json()
        st.success(f"Processed {data['chunks_created']} chunks from {data['filename']}")

st.subheader("Step 2: Ask a question")
question = st.text_input("Your question:")

if st.button("Ask"):
    if question == "":
        st.warning("Please type a question first.")
    else:
        response = requests.post(
            "http://127.0.0.1:8000/ask",
            json={"question": question},
        )
        data = response.json()

        st.subheader("Answer")
        st.write(data["answer"])

        st.subheader("Sources")
        for source in data["sources"]:
            st.write("-", source)