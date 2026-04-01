import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime

# --- CONFIG ---
st.set_page_config(page_title="Bengkel Ukur Poli", layout="wide")

def get_db():
    conn = sqlite3.connect('bengkel_poli.db', check_same_thread=False)
    return conn

# --- INIT DATABASE ---
def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS tools (id TEXT PRIMARY KEY, category TEXT, status TEXT)')
    c.execute('''CREATE TABLE IF NOT EXISTS loans 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, ketua TEXT, no_tel TEXT, sem TEXT, 
                  kelas TEXT, lect TEXT, items TEXT, 
                  date_borrow TEXT, time_borrow TEXT, 
                  date_return TEXT, time_return TEXT, status TEXT)''')
    
    c.execute("SELECT COUNT(*) FROM tools")
    if c.fetchone()[0] == 0:
        # Senarai penuh alat awak
        alat_list = [
            ('TS-471', 'Total Station'), ('TS-141', 'Total Station'), ('TS-140', 'Total Station'),
            ('ES-430', 'ES Series'), ('ES-230', 'ES Series'), ('LEICA-109', 'Leica'),
            ('TRIPOD-100', 'Tripod'), ('TRIPOD-180', 'Tripod'), ('TRIPOD-37(1)', 'Tripod'),
            ('PRISM-NO-2', 'Prism'), ('PRISM-NO-3', 'Prism'), ('PRISM-NO-6', 'Prism'),
            ('JK-L', 'Jaket'), ('JK-M', 'Jaket'), ('BOOT-SZ8', 'Kasut Boot'), 
            ('STAFF-3', 'Staff'), ('STAFF-4', 'Staff'), ('PITA UKUR', 'Tape')
        ]
        for aid, cat in alat_list:
            c.execute("INSERT INTO tools VALUES (?,?,?)", (aid, cat, 'Available'))
    conn.commit()

init_db()

st.title("⚒️ Sistem Pengurusan Bengkel Ukur")

tab1, tab2 = st.tabs(["📝 Borang Pinjaman", "📋 Rekod & Data Pinjaman"])

# --- TAB 1: BORANG PINJAMAN & STATUS ALAT ---
with tab1:
    st.subheader("Isi Maklumat Pinjaman")
    with st.form("form_pinjaman", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            nama_ketua = st.text_input("Nama Ketua Kumpulan")
            no_tel = st.text_input("No. Telefon")
        with col2:
            sem = st.selectbox("Semester", ["1", "2", "3", "4", "5", "6"])
            kelas = st.selectbox("Kelas Padang", ["Basic Survey", "Cadastral 1", "Cadastral 2", "Engineering 1", "Engineering 2", "Engineering 3", "Astronomy"])
        
        lecturer = st.selectbox("Pensyarah Pembimbing", 
                                ["Puan Norizawaty", "Puan Naza", "Puan Siti Kamisah", "Puan Sharifah Lailaton", 
                                 "Puan Lailatul Rahmah", "Encik Omar", "Encik Syed", "Encik Asri", "Encik Zahiruddin"])
        
        conn = get_db()
        available_tools = [row[0] for row in conn.execute("SELECT id FROM tools WHERE status='Available'").fetchall()]
        selected_tools = st.multiselect("Pilih Alat-alat", available_tools)
        submit = st.form_submit_button("Hantar Pinjaman")

    if submit:
        if nama_ketua and selected_tools:
            conn = get_db()
            c = conn.cursor()
            date_now = datetime.now().strftime("%d/%m/%Y")
            time_now = datetime.now().strftime("%I:%M %p")
            c.execute('''INSERT INTO loans (ketua, no_tel, sem, kelas, lect, items, date_borrow, time_borrow, status) 
                         VALUES (?,?,?,?,?,?,?,?,?)''',
                      (nama_ketua, no_tel, sem, kelas, lecturer, ", ".join(selected_tools), date_now, time_now, 'In Use'))
            for t in selected_tools:
                c.execute("UPDATE tools SET status='In Use' WHERE id=?", (t,))
            conn.commit()
            st.success(f"Berjaya direkodkan!")
            st.rerun()

    st.divider()
    st.subheader("📍 Status & Tindakan Alat")
    
    # --- TABLE UNTUK STATUS ALAT ---
    conn = get_db()
    all_tools = conn.execute("SELECT id, category, status FROM tools").fetchall()
    
    # Header Table
    h_col1, h_col2, h_col3, h_col4 = st.columns([2, 2, 2, 2])
    h_col1.write("**ID Alat**")
    h_col2.write("**Kategori**")
    h_col3.write("**Status**")
    h_col4.write("**Tindakan**")
    st.write("---")

    for aid, cat, stat in all_tools:
        r_col1, r_col2, r_col3, r_col4 = st.columns([2, 2, 2, 2])
        r_col1.write(aid)
        r_col2.write(cat)
        
        # Warna Status
        if stat == 'Available':
            r_col3.success(stat)
        else:
            r_col3.error(stat)
        
        # Butang Pulangkan
        if stat == 'In Use':
            if r_col4.button("Pulangkan", key=f"btn_{aid}"):
                conn.execute("UPDATE tools SET status='Available' WHERE id=?", (aid,))
                date_ret = datetime.now().strftime("%d/%m/%Y")
                time_ret = datetime.now().strftime("%I:%M %p")
                conn.execute('''UPDATE loans SET status='Returned', date_return=?, time_return=? 
                             WHERE items LIKE ? AND status='In Use' ''', (date_ret, time_ret, f"%{aid}%"))
                conn.commit()
                st.rerun()
        else:
            r_col4.write("-")

# --- TAB 2: DATA PINJAMAN (REKOD) ---
with tab2:
    st.subheader("Senarai Rekod Pinjaman Keseluruhan")
    conn = get_db()
    
    # Ambil data
    query = """SELECT ketua, no_tel, sem, kelas, lect, items, 
                      date_borrow, time_borrow, 
                      date_return, time_return, status FROM loans ORDER BY id DESC"""
    df = pd.read_sql_query(query, conn)
    
    if not df.empty:
        # Susun semula nama column untuk jadual
        df.columns = ["Ketua", "No Tel", "Sem", "Kelas", "Pensyarah", "Alat", 
                      "Tarikh Ambil", "Masa Ambil", "Tarikh Pulang", "Masa Pulang", "Status"]
        
        # --- BUTANG DOWNLOAD (Letak kat atas jadual) ---
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Download Rekod Pinjaman (CSV/Excel)",
            data=csv,
            file_name=f"rekod_bengkel_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
        )
        
        st.write("") # Jarak sikit
        
        # Paparkan jadual
        st.dataframe(df, use_container_width=True)
    else:
        st.info("Tiada rekod pinjaman buat masa ini.")