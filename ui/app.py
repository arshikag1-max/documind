import requests
import streamlit as st

st.title("DocuMind: Chat with your documents")
st.write("Ask a question about the sample HR policy document.")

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