
import streamlit as st
import certifi
from pymongo import MongoClient

try:
    uri = st.secrets["MONGODB_URI"]

    client = MongoClient(
        uri,
        tlsCAFile=certifi.where(),
        serverSelectionTimeoutMS=15000
    )

    client.admin.command("ping")

    print("SUCCESS: MongoDB Connected!")

except Exception as e:
    print("CONNECTION FAILED:")
    print(type(e).__name__)
    print(str(e))
