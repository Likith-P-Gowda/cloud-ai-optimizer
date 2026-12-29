"""Small display helpers used by dashboard pages."""

import streamlit as st


def metric_row(items):
    columns = st.columns(len(items))
    for column, (label, value, detail) in zip(columns, items):
        column.metric(label, value, detail)
