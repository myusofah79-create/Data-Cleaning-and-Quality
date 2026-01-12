import streamlit as st
import pandas as pd
from io import BytesIO

st.set_page_config(page_title="Data Cleaning App", layout="wide")

st.title("🧼 Data Cleaning App (CSV / Excel)")

# -------------------------
# Helper functions
# -------------------------
def load_file(uploaded_file):
    """Load CSV or Excel into a DataFrame."""
    file_name = uploaded_file.name.lower()

    if file_name.endswith(".csv"):
        return pd.read_csv(uploaded_file)
    elif file_name.endswith(".xlsx") or file_name.endswith(".xls"):
        return pd.read_excel(uploaded_file)  # needs openpyxl
    else:
        return None

def get_download_bytes(df: pd.DataFrame, file_type: str):
    """Convert dataframe to bytes for download (CSV or Excel)."""
    if file_type == "csv":
        return df.to_csv(index=False).encode("utf-8"), "cleaned_data.csv", "text/csv"

    # Excel
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="CleanedData")
    buffer.seek(0)
    return buffer.getvalue(), "cleaned_data.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

def missing_summary(df):
    miss_count = df.isna().sum()
    miss_percent = (miss_count / len(df)) * 100
    summary = pd.DataFrame({
        "Missing Count": miss_count,
        "Missing %": miss_percent.round(2)
    })
    summary = summary[summary["Missing Count"] > 0].sort_values("Missing Count", ascending=False)
    return summary

# -------------------------
# Session state
# -------------------------
if "df" not in st.session_state:
    st.session_state.df = None

# -------------------------
# Upload section
# -------------------------
uploaded_file = st.file_uploader("Upload CSV atau Excel", type=["csv", "xlsx", "xls"])

if uploaded_file:
    df_loaded = load_file(uploaded_file)

    if df_loaded is None:
        st.error("File type tak disokong. Sila upload CSV atau Excel sahaja.")
        st.stop()

    # store original df only once per upload
    st.session_state.df = df_loaded.copy()

if st.session_state.df is None:
    st.info("Sila upload fail untuk mula.")
    st.stop()

df = st.session_state.df

# -------------------------
# Overview / Diagnostics
# -------------------------
st.subheader("📌 Data Preview")
st.dataframe(df.head(20), use_container_width=True)

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Rows", f"{df.shape[0]:,}")
with col2:
    st.metric("Columns", f"{df.shape[1]:,}")
with col3:
    st.metric("Total Missing Cells", f"{int(df.isna().sum().sum()):,}")
with col4:
    st.metric("Duplicate Rows", f"{int(df.duplicated().sum()):,}")

st.divider()

# Missing values details
st.subheader("🕳️ Missing Values (Details)")
miss_table = missing_summary(df)
if miss_table.empty:
    st.success("Tiada missing values 🎉")
else:
    st.dataframe(miss_table, use_container_width=True)

# Duplicate details
st.subheader("🧩 Duplicate Records (Details)")
dup_count = int(df.duplicated().sum())
if dup_count == 0:
    st.success("Tiada duplicate rows 🎉")
else:
    st.warning(f"Ada {dup_count} duplicate rows.")
    with st.expander("Lihat contoh duplicate rows"):
        st.dataframe(df[df.duplicated()].head(50), use_container_width=True)

st.divider()

# -------------------------
# Cleaning actions
# -------------------------
st.subheader("🛠️ Cleaning Actions")

action_col1, action_col2, action_col3 = st.columns(3)

# C) Remove missing values (dropna)
with action_col1:
    st.markdown("### C) Remove Missing")
    drop_mode = st.selectbox(
        "Drop mode",
        ["Drop rows with ANY missing", "Drop rows with ALL missing", "Drop columns with ANY missing"],
        key="drop_mode"
    )

    if st.button("🗑️ Remove Missing Values"):
        before = df.shape

        if drop_mode == "Drop rows with ANY missing":
            df = df.dropna(axis=0, how="any")
        elif drop_mode == "Drop rows with ALL missing":
            df = df.dropna(axis=0, how="all")
        else:
            df = df.dropna(axis=1, how="any")

        st.session_state.df = df
        after = df.shape
        st.success(f"Done! Shape: {before} → {after}")

# D) Handle missing values (impute)
with action_col2:
    st.markdown("### D) Handle Missing (Impute)")

    impute_strategy = st.selectbox(
        "Strategy",
        ["Numeric: mean | Categorical: mode", "Fill ALL with 0", "Fill ALL with 'Unknown'"],
        key="impute_strategy"
    )

    if st.button("🧩 Handle Missing Values"):
        before_missing = int(df.isna().sum().sum())

        if impute_strategy == "Numeric: mean | Categorical: mode":
            # numeric
            num_cols = df.select_dtypes(include="number").columns
            for c in num_cols:
                if df[c].isna().any():
                    df[c] = df[c].fillna(df[c].mean())

            # categorical / object
            cat_cols = df.select_dtypes(exclude="number").columns
            for c in cat_cols:
                if df[c].isna().any():
                    mode_val = df[c].mode(dropna=True)
                    fill_val = mode_val.iloc[0] if len(mode_val) > 0 else "Unknown"
                    df[c] = df[c].fillna(fill_val)

        elif impute_strategy == "Fill ALL with 0":
            df = df.fillna(0)
        else:
            df = df.fillna("Unknown")

        st.session_state.df = df
        after_missing = int(df.isna().sum().sum())
        st.success(f"Done! Missing cells: {before_missing:,} → {after_missing:,}")

# E) Remove duplicates
with action_col3:
    st.markdown("### E) Remove Duplicates")

    keep_option = st.selectbox("Keep", ["first", "last"], key="keep_option")

    if st.button("🧹 Remove Duplicate Rows"):
        before = df.shape[0]
        df = df.drop_duplicates(keep=keep_option)
        st.session_state.df = df
        after = df.shape[0]
        st.success(f"Done! Rows: {before:,} → {after:,} (removed {before-after:,})")

st.divider()

# -------------------------
# Download cleaned file (F)
# -------------------------
st.subheader("⬇️ Download Cleaned File")

download_type = st.radio("Download format", ["csv", "excel"], horizontal=True)

clean_df = st.session_state.df

bytes_data, out_name, mime = get_download_bytes(
    clean_df,
    "csv" if download_type == "csv" else "excel"
)

st.download_button(
    label="✅ Download Cleaned File",
    data=bytes_data,
    file_name=out_name,
    mime=mime
)

# Optional: reset
if st.button("🔄 Reset to Original Upload"):
    # Re-load from uploaded_file if still exists
    if uploaded_file:
        df_loaded = load_file(uploaded_file)
        if df_loaded is not None:
            st.session_state.df = df_loaded.copy()
            st.success("Reset successful!")
            st.rerun()
