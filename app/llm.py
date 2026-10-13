import os
from openai import OpenAI


def get_gemini_client():
    client = OpenAI(
        api_key=os.getenv("GEMINI_API_KEY"),
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    )
    return client


def ask_llm(provider_name, prompt):
    if provider_name == "gemini":
        client = get_gemini_client()
        response = client.chat.completions.create(
            model="gemini-3.8-flash",
            messages=[
                {"role": "system", "content": "You are a helpful assistant that answers from the given context only."},
                {"role": "user", "content": prompt},
            ],
            temperature=0,
        )
        return response.choices[0].message.content
    else:
        raise ValueError("Unknown LLM provider: " + provider_name)