import streamlit as st
import pandas as pd
from utils.scraper import scrape_google_maps


st.title("Lead Generator")
industry = st.text_input("Industry", "Restaurant")
location = st.text_input("Location", "Pune")
limit = st.slider("Leads", 1, 20, 10)

if st.button("Start"):
    data = scrape_google_maps(industry, location, limit)
    df = pd.DataFrame(data)
    st.dataframe(df)
    df.to_csv("data/leads.csv", index=False)
    st.download_button("Download CSV", data=df.to_csv(), file_name="leads.csv")
