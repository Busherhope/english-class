import json
from datetime import date

import bcrypt
import pandas as pd
import psycopg2
import psycopg2.extras
import streamlit as st
from psycopg2.extras import Json

st.set_page_config(page_title="English Class", page_icon="📘", layout="wide")


# ---------- Base de datos ----------
def get_conn():
    conn = st.session_state.get("conn")
    if conn is None or conn.closed:
        conn = psycopg2.connect(st.secrets["DB_URL"])
        conn.autocommit = True
        st.session_state.conn = conn
    return conn


def q(sql, params=None, one=False):
    try:
        with get_conn().cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params or ())
            if cur.description is None:
                return None
            return cur.fetchone() if one else cur.fetchall()
    except psycopg2.OperationalError:
        st.session_state.pop("conn", None)
        raise


# ---------- Utilidades ----------
def hash_pw(p):
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()


def norm(s):
    return " ".join(str(s or "").lower().replace("’", "'").split())


def pts(p):
    return float(p.get("puntos", 1))


def corregir(preguntas, resp):
    auto = 0.0
    for i, p in enumerate(preguntas):
        if p["tipo"] in ("opcion", "completar"):
            validas = [norm(x) for x in str(p["respuesta"]).split("|")]
            if norm(resp.get(str(i))) in validas:
                auto += pts(p)
    return auto


# ---------- Configuración inicial y login ----------
def setup_view():
    st.title("Configuración inicial")
    st.info("Crea tu cuenta de administrador (profesor).")
    with st.form("setup"):
        nombre = st.text_input("Tu nombre")
        username = st.text_input("Usuario")
        pw = st.text_input("Contraseña (mínimo 8 caracteres)", type="password")
        if st.form_submit_button("Crear administrador"):
            if nombre and username and len(pw) >= 8:
                q(
                    "INSERT INTO usuarios (username,password_hash,nombre,rol) VALUES (%s,%s,%s,'admin')",
                    (username.strip().lower(), hash_pw(pw), nombre.strip()),
                )
                st.success("Listo. Recarga la página para entrar.")
            else:
                st.warning("Completa todo (contraseña de al menos 8 caracteres).")


def login_view():
    st.title("📘 English Class")
    with st.form("login"):
        u = st.text_input("Usuario")
        p = st.text_input("Contraseña", type="password")
        ok = st.form_submit_button("Entrar")
    if ok:
        user = q("SELECT * FROM usuarios WHERE username=%s", (u.strip().lower(),), one=True)
        if user and bcrypt.checkpw(p.encode(), user["password_hash"].encode()):
            user = dict(user)
            user.pop("password_hash")
            st.session_state.user = user
            st.rerun()
        else:
            st.error("Usuario o contraseña incorrectos")


# ---------- Paneles (los llenamos en los siguientes pasos) ----------
def admin_view():
    st.header("Panel del profesor")
    st.info("En construcción.")


def alumna_view(user):
    st.header("Panel de la alumna")
    st.info("En construcción.")


# ---------- Main ----------
def main():
    try:
        n = q("SELECT COUNT(*) AS n FROM usuarios", one=True)["n"]
    except Exception as e:
        st.error(f"No se pudo conectar a la base de datos: {e}")
        st.stop()
    if n == 0:
        setup_view()
        return
    user = st.session_state.get("user")
    if not user:
        login_view()
        return
    with st.sidebar:
        st.write(f"👤 {user['nombre']}")
        if st.button("Cerrar sesión"):
            st.session_state.clear()
            st.rerun()
    if user["rol"] == "admin":
        admin_view()
    else:
        alumna_view(user)


main()