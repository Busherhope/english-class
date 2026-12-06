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


# ---------- Panel del profesor ----------
def admin_view():
    t = st.tabs(["👩‍🎓 Alumnas", "📚 Clases", "📝 Tareas", "✅ Revisar tareas", "🧪 Exámenes"])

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

    # Exámenes
    with t[4]:
        st.subheader("Nuevo examen")
        with st.form("nuevo_examen"):
            titulo = st.text_input("Título")
            instr = st.text_area("Instrucciones", height=100)
            raw = st.text_area("Preguntas (JSON)", height=250)
            if st.form_submit_button("Guardar examen"):
                try:
                    preguntas = json.loads(raw)
                    assert titulo and isinstance(preguntas, list) and preguntas
                    for p in preguntas:
                        assert p["tipo"] in ("opcion", "completar", "abierta") and p["enunciado"]
                except Exception:
                    st.error("Revisa el título y el JSON de preguntas.")
                else:
                    q(
                        "INSERT INTO examenes (titulo,instrucciones,preguntas) VALUES (%s,%s,%s)",
                        (titulo, instr, Json(preguntas)),
                    )
                    st.success("Examen guardado (sin publicar)")

        st.subheader("Mis exámenes")
        for ex in q("SELECT id, titulo, publicado FROM examenes ORDER BY id DESC"):
            c1, c2, c3 = st.columns([4, 1, 1])
            c1.write(f"**{ex['titulo']}** — {'🟢 publicado' if ex['publicado'] else '⚪ borrador'}")
            if c2.button("Ocultar" if ex["publicado"] else "Publicar", key=f"pub{ex['id']}"):
                q("UPDATE examenes SET publicado=NOT publicado WHERE id=%s", (ex["id"],))
                st.rerun()
            if c3.button("Eliminar", key=f"dex{ex['id']}"):
                q("DELETE FROM examenes WHERE id=%s", (ex["id"],))
                st.rerun()

        st.subheader("Intentos por revisar")
        pend = q(
            """SELECT i.id, i.respuestas, i.auto_score, i.puntos_max, u.nombre, x.titulo, x.preguntas
               FROM intentos i
               JOIN usuarios u ON u.id=i.alumna_id
               JOIN examenes x ON x.id=i.examen_id
               WHERE NOT i.revisado ORDER BY i.fecha"""
        )
        if not pend:
            st.info("Nada pendiente.")
        for i in pend:
            with st.expander(f"{i['nombre']} · {i['titulo']}"):
                abiertas_max = 0.0
                for n, p in enumerate(i["preguntas"]):
                    if p["tipo"] == "abierta":
                        abiertas_max += pts(p)
                        st.markdown(f"**{n + 1}. {p['enunciado']}** ({pts(p):g} pts)")
                        st.write(i["respuestas"].get(str(n)) or "_(vacía)_")
                st.caption(f"Autocalificado: {float(i['auto_score']):g} / {float(i['puntos_max']):g}")
                man = st.number_input(
                    f"Puntos de respuestas abiertas (máx {abiertas_max:g})",
                    0.0, abiertas_max, step=0.5, key=f"man{i['id']}",
                )
                fb = st.text_area("Retroalimentación", key=f"fbi{i['id']}")
                if st.button("Guardar revisión", key=f"rev{i['id']}"):
                    q(
                        "UPDATE intentos SET manual_score=%s, feedback=%s, revisado=true WHERE id=%s",
                        (man, fb, i["id"]),
                    )
                    st.rerun()


# ---------- Panel de la alumna ----------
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


def mostrar_resultado(ex, intento):
    if not intento["revisado"]:
        st.info("Tu examen fue enviado y está en revisión.")
        return
    total = float(intento["auto_score"]) + float(intento["manual_score"])
    st.success(f"Calificación: {total:g} / {float(intento['puntos_max']):g}")
    if intento["feedback"]:
        st.info(intento["feedback"])
    st.markdown("**Revisión de respuestas**")
    for n, p in enumerate(ex["preguntas"]):
        mia = intento["respuestas"].get(str(n)) or "(sin respuesta)"
        if p["tipo"] == "abierta":
            st.write(f"{n + 1}. ✍️ {p['enunciado']}")
        else:
            validas = [norm(x) for x in str(p["respuesta"]).split("|")]
            ok = norm(mia) in validas
            st.write(f"{n + 1}. {'✅' if ok else '❌'} {p['enunciado']} → tu respuesta: **{mia}**")
            if not ok:
                st.caption(f"Respuesta correcta: {str(p['respuesta']).split('|')[0]}")


def alumna_examenes(user):
    exs = q("SELECT * FROM examenes WHERE publicado ORDER BY id DESC")
    if not exs:
        st.info("No hay exámenes disponibles.")
    for ex in exs:
        intento = q(
            "SELECT * FROM intentos WHERE examen_id=%s AND alumna_id=%s",
            (ex["id"], user["id"]), one=True,
        )
        with st.expander(f"{'✅' if intento else '🧪'} {ex['titulo']}", expanded=not intento):
            if intento:
                mostrar_resultado(ex, intento)
                continue
            st.write(ex["instrucciones"])
            with st.form(f"ex{ex['id']}"):
                resp = {}
                for i, p in enumerate(ex["preguntas"]):
                    if p.get("encabezado"):
                        st.subheader(p["encabezado"])
                    if p.get("contexto"):
                        st.info(p["contexto"])
                    st.markdown(f"**{i + 1}. {p['enunciado']}**")
                    k = f"ex{ex['id']}_{i}"
                    if p["tipo"] == "opcion":
                        resp[str(i)] = st.radio(
                            "r", p["opciones"], index=None, key=k, label_visibility="collapsed"
                        )
                    elif p["tipo"] == "completar":
                        resp[str(i)] = st.text_input("r", key=k, label_visibility="collapsed")
                    else:
                        resp[str(i)] = st.text_area("r", key=k, label_visibility="collapsed")
                if st.form_submit_button("Enviar examen"):
                    auto = corregir(ex["preguntas"], resp)
                    total = sum(pts(p) for p in ex["preguntas"])
                    manual_max = sum(pts(p) for p in ex["preguntas"] if p["tipo"] == "abierta")
                    q(
                        """INSERT INTO intentos (examen_id, alumna_id, respuestas, auto_score, puntos_max, revisado)
                           VALUES (%s,%s,%s,%s,%s,%s)""",
                        (ex["id"], user["id"], Json(resp), auto, total, manual_max == 0),
                    )
                    st.rerun()


def alumna_califs(user):
    filas = []
    for r in q(
        """SELECT t.titulo, t.puntos_max, e.calificacion, e.feedback
           FROM entregas e JOIN tareas t ON t.id=e.tarea_id
           WHERE e.alumna_id=%s AND e.calificacion IS NOT NULL""",
        (user["id"],),
    ):
        filas.append({"Tipo": "Tarea", "Nombre": r["titulo"], "Puntos": float(r["calificacion"]),
                      "Máximo": float(r["puntos_max"]), "Comentarios": r["feedback"] or ""})
    for r in q(
        """SELECT x.titulo, i.auto_score, i.manual_score, i.puntos_max, i.feedback
           FROM intentos i JOIN examenes x ON x.id=i.examen_id
           WHERE i.alumna_id=%s AND i.revisado""",
        (user["id"],),
    ):
        filas.append({"Tipo": "Examen", "Nombre": r["titulo"],
                      "Puntos": float(r["auto_score"]) + float(r["manual_score"]),
                      "Máximo": float(r["puntos_max"]), "Comentarios": r["feedback"] or ""})
    if not filas:
        st.info("Todavía no tienes calificaciones.")
        return
    df = pd.DataFrame(filas)
    df["%"] = (df["Puntos"] / df["Máximo"] * 100).round(0)
    st.metric("Promedio general", f"{df['%'].mean():.0f}%")
    st.dataframe(df, hide_index=True)


def alumna_view(user):
    t = st.tabs(["📖 Notas", "📝 Tareas", "🧪 Exámenes", "📊 Calificaciones"])
    with t[0]:
        alumna_notas()
    with t[1]:
        alumna_tareas(user)
    with t[2]:
        alumna_examenes(user)
    with t[3]:
        alumna_califs(user)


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