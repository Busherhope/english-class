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
    t = st.tabs(["👩‍🎓 Alumnas", "📚 Clases", "📝 Tareas", "✅ Revisar tareas"])

    # Alumnas
    with t[0]:
        with st.form("nueva_alumna", clear_on_submit=True):
            nombre = st.text_input("Nombre")
            username = st.text_input("Usuario")
            pw = st.text_input("Contraseña inicial", type="password")
            if st.form_submit_button("Crear alumna"):
                if nombre and username and len(pw) >= 6:
                    try:
                        q(
                            "INSERT INTO usuarios (username,password_hash,nombre,rol) VALUES (%s,%s,%s,'alumna')",
                            (username.strip().lower(), hash_pw(pw), nombre.strip()),
                        )
                        st.success("Alumna creada")
                    except psycopg2.errors.UniqueViolation:
                        st.error("Ese usuario ya existe")
                else:
                    st.warning("Completa todo (contraseña de mínimo 6 caracteres).")
        filas = q("SELECT id, nombre, username FROM usuarios WHERE rol='alumna' ORDER BY id")
        if filas:
            st.dataframe(pd.DataFrame(filas), hide_index=True)

    # Clases y notas
    with t[1]:
        with st.form("nueva_clase", clear_on_submit=True):
            fecha = st.date_input("Fecha", date.today())
            tema = st.text_input("Tema")
            notas = st.text_area("Notas de estudio (acepta Markdown)", height=250)
            if st.form_submit_button("Guardar clase") and tema:
                q("INSERT INTO clases (fecha,tema,notas) VALUES (%s,%s,%s)", (fecha, tema, notas))
                st.success("Clase guardada")
        for c in q("SELECT * FROM clases ORDER BY fecha DESC, id DESC"):
            with st.expander(f"{c['fecha']} · {c['tema']}"):
                st.markdown(c["notas"] or "_Sin notas_")
                if st.button("Eliminar (borra sus tareas)", key=f"delc{c['id']}"):
                    q("DELETE FROM clases WHERE id=%s", (c["id"],))
                    st.rerun()

    # Tareas
    with t[2]:
        clases = q("SELECT id, fecha, tema FROM clases ORDER BY fecha DESC, id DESC")
        if not clases:
            st.info("Primero crea una clase.")
        else:
            nombres = {c["id"]: f"{c['fecha']} · {c['tema']}" for c in clases}
            with st.form("nueva_tarea", clear_on_submit=True):
                clase_id = st.selectbox("Clase", list(nombres), format_func=lambda i: nombres[i])
                titulo = st.text_input("Título")
                instr = st.text_area("Instrucciones / ejercicios", height=220)
                c1, c2 = st.columns(2)
                limite = c1.date_input("Fecha límite", date.today())
                maxp = c2.number_input("Puntos máximos", 1.0, 100.0, 10.0)
                if st.form_submit_button("Publicar tarea") and titulo:
                    q(
                        "INSERT INTO tareas (clase_id,titulo,instrucciones,fecha_limite,puntos_max) VALUES (%s,%s,%s,%s,%s)",
                        (clase_id, titulo, instr, limite, maxp),
                    )
                    st.success("Tarea publicada")
            for tr in q("SELECT * FROM tareas ORDER BY id DESC"):
                with st.expander(f"{tr['titulo']} (límite {tr['fecha_limite']})"):
                    st.write(tr["instrucciones"])
                    if st.button("Eliminar", key=f"delt{tr['id']}"):
                        q("DELETE FROM tareas WHERE id=%s", (tr["id"],))
                        st.rerun()

    # Revisar tareas
    with t[3]:
        pend = q(
            """SELECT e.id, e.respuesta, e.archivo, e.fecha_entrega, t.titulo, t.instrucciones,
                      t.puntos_max, u.nombre
               FROM entregas e
               JOIN tareas t ON t.id=e.tarea_id
               JOIN usuarios u ON u.id=e.alumna_id
               WHERE e.calificacion IS NULL ORDER BY e.fecha_entrega"""
        )
        if not pend:
            st.info("No hay entregas pendientes 🎉")
        for e in pend:
            with st.expander(f"{e['nombre']} · {e['titulo']} · {e['fecha_entrega']:%d/%m %H:%M}"):
                st.markdown("**Instrucciones**")
                st.write(e["instrucciones"])
                st.markdown("**Respuesta**")
                st.write(e["respuesta"] or "_(sin texto)_")
                if e["archivo"]:
                    st.image(bytes(e["archivo"]))
                cal = st.number_input(
                    f"Calificación (máx {float(e['puntos_max']):g})",
                    0.0, float(e["puntos_max"]), step=0.5, key=f"cal{e['id']}",
                )
                fb = st.text_area("Retroalimentación", key=f"fb{e['id']}")
                if st.button("Guardar calificación", key=f"sv{e['id']}"):
                    q("UPDATE entregas SET calificacion=%s, feedback=%s WHERE id=%s", (cal, fb, e["id"]))
                    st.rerun()

def alumna_notas():
    clases = q("SELECT * FROM clases ORDER BY fecha DESC, id DESC")
    if not clases:
        st.info("Aún no hay notas.")
    for c in clases:
        with st.expander(f"{c['fecha']} · {c['tema']}"):
            st.markdown(c["notas"] or "_Sin notas_")


def alumna_tareas(user):
    tareas = q(
        """SELECT t.*, c.tema, e.respuesta AS mi_respuesta, e.calificacion, e.feedback
           FROM tareas t
           JOIN clases c ON c.id=t.clase_id
           LEFT JOIN entregas e ON e.tarea_id=t.id AND e.alumna_id=%s
           ORDER BY t.id DESC""",
        (user["id"],),
    )
    if not tareas:
        st.info("Aún no hay tareas.")
    for t in tareas:
        if t["calificacion"] is not None:
            estado = "✅ Calificada"
        elif t["mi_respuesta"] is not None:
            estado = "⏳ Entregada"
        else:
            estado = "📌 Pendiente"
        with st.expander(f"{estado} · {t['titulo']} (límite {t['fecha_limite']})"):
            st.markdown(f"_Clase: {t['tema']}_")
            st.write(t["instrucciones"])
            if t["calificacion"] is not None:
                st.success(f"Calificación: {float(t['calificacion']):g} / {float(t['puntos_max']):g}")
                if t["feedback"]:
                    st.info(t["feedback"])
            else:
                with st.form(f"tarea{t['id']}"):
                    txt = st.text_area("Tu respuesta", value=t["mi_respuesta"] or "", height=200)
                    img = st.file_uploader("Foto de tu tarea (opcional)", type=["png", "jpg", "jpeg"])
                    if st.form_submit_button("Entregar"):
                        data = psycopg2.Binary(img.getvalue()) if img else None
                        q(
                            """INSERT INTO entregas (tarea_id, alumna_id, respuesta, archivo)
                               VALUES (%s,%s,%s,%s)
                               ON CONFLICT (tarea_id, alumna_id) DO UPDATE
                               SET respuesta=EXCLUDED.respuesta,
                                   archivo=COALESCE(EXCLUDED.archivo, entregas.archivo),
                                   fecha_entrega=now()""",
                            (t["id"], user["id"], txt, data),
                        )
                        st.toast("Tarea entregada ✅")
                        st.rerun()


def alumna_view(user):
    t = st.tabs(["📖 Notas", "📝 Tareas"])
    with t[0]:
        alumna_notas()
    with t[1]:
        alumna_tareas(user)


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