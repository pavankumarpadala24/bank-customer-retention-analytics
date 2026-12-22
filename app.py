"""Local Streamlit entry point. Run streamlit run app.py."""
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

root = Path(__file__).resolve().parent
st.set_page_config(page_title='Customer retention | Simulation', layout='wide')
components.html((root/'Retention_Dashboard.html').read_text(encoding='utf8'),
                height=1060, scrolling=True)
with st.expander('Download analysis tables'):
    for name in ['04_experiment', '02_cohorts', '03_segments', 'economics', 'calibration']:
        st.download_button(name.replace('_',' ').title(), (root/'results'/(name+'.csv')).read_bytes(),
                           name+'.csv', 'text/csv')
