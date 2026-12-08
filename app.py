import html
import json
from datetime import date
from zoneinfo import ZoneInfo

import bcrypt
import pandas as pd
import psycopg2
import psycopg2.extras
import streamlit as st
from psycopg2.extras import Json

st.set_page_config(page_title="English Class", page_icon="📘", layout="wide")

TZ = ZoneInfo("America/Mexico_City")

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Playfair+Display:wght@600;700&display=swap');

:root{--accent:#8b7bff;--accent2:#22d3ee;--card:rgba(255,255,255,.04);--line:rgba(255,255,255,.09);--muted:#9aa0b8;}

html,body,.stApp,.stMarkdown,p,label,input,textarea,button{font-family:'Inter',sans-serif;}
h1,h2,h3,h4{font-family:'Playfair Display',serif !important;letter-spacing:.3px;}

.stApp{
  background:
    radial-gradient(1100px 560px at 8% -10%, rgba(124,92,255,.20), transparent 60%),
    radial-gradient(900px 500px at 100% 0%, rgba(34,211,238,.12), transparent 55%),
    #0b0c1a;
  background-attachment:fixed;
}
header[data-testid="stHeader"]{background:transparent;}
#MainMenu,footer{visibility:hidden;}
.block-container{max-width:1100px;padding-top:2.2rem;}

@keyframes fadeUp{from{opacity:0;transform:translateY(16px);}to{opacity:1;transform:none;}}
@keyframes slideIn{from{opacity:0;transform:translateX(-18px);}to{opacity:1;transform:none;}}
@keyframes floaty{0%,100%{transform:translateY(0);}50%{transform:translateY(-8px);}}

/* ---------- Hero ---------- */
.hero{position:relative;overflow:hidden;padding:1.7rem 1.9rem;margin-bottom:1.5rem;border-radius:22px;
  border:1px solid var(--line);background:linear-gradient(135deg,rgba(124,92,255,.24),rgba(34,211,238,.10));
  animation:fadeUp .6s ease both;}
.hero::after{content:"";position:absolute;top:-70%;right:-8%;width:340px;height:340px;border-radius:50%;
  background:radial-gradient(circle,rgba(139,123,255,.38),transparent 70%);animation:floaty 6s ease-in-out infinite;}
.hero h1{margin:0;font-size:2.1rem !important;background:linear-gradient(90deg,#fff,#c9c3ff 55%,#7ae7f5);
  -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.hero p{margin:.4rem 0 0;color:var(--muted);}

/* ---------- Tarjetas de estadística ---------- */
.stat{display:flex;gap:14px;align-items:center;padding:18px 20px;border-radius:18px;background:var(--card);
  border:1px solid var(--line);backdrop-filter:blur(10px);animation:fadeUp .6s ease both;
  transition:transform .3s ease,box-shadow .3s ease,border-color .3s ease;}
.stat:hover{transform:translateY(-6px) scale(1.02);border-color:rgba(139,123,255,.6);
  box-shadow:0 18px 40px rgba(0,0,0,.4),0 0 30px rgba(124,92,255,.25);}
.stat .ico{font-size:1.7rem;width:54px;height:54px;display:grid;place-items:center;border-radius:14px;
  background:linear-gradient(135deg,rgba(124,92,255,.35),rgba(34,211,238,.2));}
.stat .lbl{color:var(--muted);font-size:.74rem;text-transform:uppercase;letter-spacing:.08em;}
.stat .val{font-size:1.75rem;font-weight:700;line-height:1.1;}
div[data-testid="column"]:nth-child(2) .stat,div[data-testid="stColumn"]:nth-child(2) .stat{animation-delay:.1s;}
div[data-testid="column"]:nth-child(3) .stat,div[data-testid="stColumn"]:nth-child(3) .stat{animation-delay:.2s;}
div[data-testid="column"]:nth-child(4) .stat,div[data-testid="stColumn"]:nth-child(4) .stat{animation-delay:.3s;}

/* ---------- Pills, respuestas y datos ---------- */
.pill{display:inline-block;padding:3px 10px;border-radius:999px;font-size:.74rem;font-weight:600;
  border:1px solid var(--line);margin-right:6px;vertical-align:middle;}
.pill.ok{background:rgba(52,211,153,.15);color:#6ee7b7;border-color:rgba(52,211,153,.4);}
.pill.wait{background:rgba(251,191,36,.12);color:#fcd34d;border-color:rgba(251,191,36,.4);}
.pill.todo{background:rgba(248,113,113,.12);color:#fca5a5;border-color:rgba(248,113,113,.4);}
.pill.info{background:rgba(139,123,255,.15);color:#c4bcff;border-color:rgba(139,123,255,.4);}
.q{font-weight:600;margin:1rem 0 .35rem;}
.answer{padding:10px 14px;border-radius:12px;background:rgba(255,255,255,.04);border-left:3px solid var(--accent);margin:.2rem 0 .5rem;}
.answer.ok{border-left-color:#34d399;}
.answer.bad{border-left-color:#f87171;}
.meta{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:.4rem 0 1rem;}
.meta div{padding:10px 12px;border-radius:12px;background:rgba(255,255,255,.04);border:1px solid var(--line);font-size:.92rem;
  transition:transform .25s ease,border-color .25s ease;}
.meta div:hover{transform:translateY(-3px);border-color:rgba(139,123,255,.5);}
.meta small{display:block;color:var(--muted);font-size:.68rem;text-transform:uppercase;letter-spacing:.08em;}

/* ---------- Barra lateral ---------- */
[data-testid="stSidebar"]{background:linear-gradient(180deg,#12132a 0%,#0d0e20 100%);border-right:1px solid var(--line);}
[data-testid="stSidebar"]>div:first-child{animation:slideIn .5s ease both;}
.brand{font-family:'Playfair Display',serif;font-size:1.65rem;font-weight:700;padding:.3rem .2rem 1rem;}
.brand span{margin-left:.35rem;background:linear-gradient(90deg,#8b7bff,#22d3ee);
  -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.chip{display:flex;flex-direction:column;padding:12px 14px;border-radius:14px;margin-bottom:1rem;
  background:rgba(255,255,255,.04);border:1px solid var(--line);animation:fadeUp .5s ease both;}
.chip small{color:var(--muted);}
[data-testid="stSidebar"] div[role="radiogroup"]{gap:7px;}
[data-testid="stSidebar"] div[role="radiogroup"]>label{
  width:100%;margin:0;padding:11px 14px;border-radius:12px;cursor:pointer;
  background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.06);
  transition:all .25s ease;animation:slideIn .5s ease both;}
[data-testid="stSidebar"] div[role="radiogroup"]>label:hover{
  transform:translateX(7px);background:rgba(124,92,255,.15);border-color:rgba(139,123,255,.5);}
[data-testid="stSidebar"] div[role="radiogroup"]>label:has(input:checked){
  background:linear-gradient(90deg,rgba(124,92,255,.38),rgba(34,211,238,.16));
  border-color:rgba(139,123,255,.75);box-shadow:0 6px 24px rgba(124,92,255,.28);}
[data-testid="stSidebar"] div[role="radiogroup"]>label>div:first-child{display:none;}
[data-testid="stSidebar"] div[role="radiogroup"]>label:nth-child(1){animation-delay:.05s;}
[data-testid="stSidebar"] div[role="radiogroup"]>label:nth-child(2){animation-delay:.10s;}
[data-testid="stSidebar"] div[role="radiogroup"]>label:nth-child(3){animation-delay:.15s;}
[data-testid="stSidebar"] div[role="radiogroup"]>label:nth-child(4){animation-delay:.20s;}
[data-testid="stSidebar"] div[role="radiogroup"]>label:nth-child(5){animation-delay:.25s;}
[data-testid="stSidebar"] div[role="radiogroup"]>label:nth-child(6){animation-delay:.30s;}
[data-testid="stSidebar"] div[role="radiogroup"]>label:nth-child(7){animation-delay:.35s;}
[data-testid="stSidebar"] div[role="radiogroup"]>label:nth-child(8){animation-delay:.40s;}
[data-testid="stSidebar"] .stButton>button{width:100%;}

/* ---------- Componentes de Streamlit ---------- */
div[role="radiogroup"]>label{border-radius:10px;transition:background .2s ease,transform .2s ease;}
div[role="radiogroup"]>label:hover{background:rgba(139,123,255,.12);transform:translateX(4px);}

[data-testid="stExpander"]{border:1px solid var(--line) !important;border-radius:16px !important;
  background:var(--card);backdrop-filter:blur(10px);animation:fadeUp .5s ease both;
  transition:box-shadow .3s ease,border-color .3s ease;}
[data-testid="stExpander"]:hover{border-color:rgba(139,123,255,.55) !important;
  box-shadow:0 14px 40px rgba(0,0,0,.35),0 0 24px rgba(124,92,255,.15);}
[data-testid="stExpander"] summary{transition:padding-left .25s ease,color .25s ease;}
[data-testid="stExpander"] summary:hover{padding-left:1.2rem;color:#c9c3ff;}

[data-testid="stForm"]{border:1px solid var(--line) !important;border-radius:18px !important;
  background:var(--card);padding:1.2rem;animation:fadeUp .6s ease both;transition:box-shadow .3s ease,border-color .3s ease;}
[data-testid="stForm"]:hover{border-color:rgba(139,123,255,.4) !important;box-shadow:0 10px 36px rgba(124,92,255,.14);}

.stButton>button,[data-testid="stFormSubmitButton"]>button{
  border-radius:12px;border:1px solid rgba(139,123,255,.55);color:#fff;font-weight:600;padding:.55rem 1.3rem;
  background:linear-gradient(135deg,#7c5cff,#5b8cff 60%,#22d3ee);box-shadow:0 6px 18px rgba(124,92,255,.35);
  transition:all .25s ease;}
.stButton>button:hover,[data-testid="stFormSubmitButton"]>button:hover{
  transform:translateY(-3px) scale(1.03);box-shadow:0 14px 30px rgba(124,92,255,.55);filter:brightness(1.12);color:#fff;
  border-color:rgba(255,255,255,.5);}
.stButton>button:active,[data-testid="stFormSubmitButton"]>button:active{transform:scale(.97);}

div[data-baseweb="input"],div[data-baseweb="textarea"],div[data-baseweb="select"]>div{
  background:rgba(255,255,255,.05) !important;border-radius:12px !important;
  border:1px solid rgba(255,255,255,.10) !important;transition:border-color .25s ease,box-shadow .25s ease;}
div[data-baseweb="input"]:focus-within,div[data-baseweb="textarea"]:focus-within,div[data-baseweb="select"]>div:focus-within{
  border-color:#8b7bff !important;box-shadow:0 0 0 3px rgba(139,123,255,.25);}

.stTabs [data-baseweb="tab-list"]{gap:6px;}
.stTabs [data-baseweb="tab"]{border-radius:10px 10px 0 0;transition:background .25s ease,transform .25s ease;}
.stTabs [data-baseweb="tab"]:hover{background:rgba(139,123,255,.12);transform:translateY(-2px);}

[data-testid="stMetric"]{padding:16px 18px;border-radius:16px;background:var(--card);border:1px solid var(--line);
  transition:transform .3s ease,box-shadow .3s ease;}
[data-testid="stMetric"]:hover{transform:translateY(-4px);box-shadow:0 14px 30px rgba(0,0,0,.35);}
[data-testid="stDataFrame"]{border-radius:14px;overflow:hidden;border:1px solid var(--line);}
.stAlert{border-radius:14px;}

/* ---------- Login ---------- */
.login-hero{text-align:center;margin:3rem 0 1.5rem;animation:fadeUp .7s ease both;}
.login-hero .logo{font-size:3.6rem;animation:floaty 4s ease-in-out infinite;}
.login-hero h1{margin:.2rem 0 0;font-size:2.6rem !important;background:linear-gradient(90deg,#fff,#c9c3ff 55%,#7ae7f5);
  -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.login-hero p{color:var(--muted);margin-top:.3rem;}

::-webkit-scrollbar{width:10px;height:10px;}
::-webkit-scrollbar-thumb{background:rgba(139,123,255,.35);border-radius:10px;}
::-webkit-scrollbar-thumb:hover{background:rgba(139,123,255,.6);}
"""


def inject_css():
    st.markdown("<style>" + CSS + "</style>", unsafe_allow_html=True)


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


def esc(s):
    return html.escape(str(s if s is not None else ""))


def fmt_dt(dt):
    if not dt:
        return "—"
    return dt.astimezone(TZ).strftime("%d/%m/%Y %H:%M")


def hero(titulo, sub=""):
    st.markdown(
        f'<div class="hero"><h1>{esc(titulo)}</h1><p>{esc(sub)}</p></div>',
        unsafe_allow_html=True,
    )


def stat(icono, etiqueta, valor):
    return (
        f'<div class="stat"><div class="ico">{icono}</div>'
        f'<div><div class="lbl">{esc(etiqueta)}</div><div class="val">{esc(valor)}</div></div></div>'
    )


def pill(texto, tipo="info"):
    return f'<span class="pill {tipo}">{esc(texto)}</span>'


def meta(items):
    cuerpo = "".join(f"<div><small>{esc(a)}</small>{esc(b)}</div>" for a, b in items)
    st.markdown(f'<div class="meta">{cuerpo}</div>', unsafe_allow_html=True)


def caja(texto, clase=""):
    t = esc(texto).replace("\n", "<br>")
    st.markdown(f'<div class="answer {clase}">{t}</div>', unsafe_allow_html=True)


def corregir(preguntas, resp):
    auto = 0.0
    for i, p in enumerate(preguntas):
        if p["tipo"] in ("opcion", "completar"):
            validas = [norm(x) for x in str(p["respuesta"]).split("|")]
            if norm(resp.get(str(i))) in validas:
                auto += pts(p)
    return auto


def desglose(preguntas, resp):
    secciones, actual = [], None
    for i, p in enumerate(preguntas):
        if p.get("encabezado") or actual is None:
            actual = {"Sección": p.get("encabezado") or "General", "obt": 0.0, "auto_max": 0.0, "ab_max": 0.0}
            secciones.append(actual)
        if p["tipo"] == "abierta":
            actual["ab_max"] += pts(p)
        else:
            actual["auto_max"] += pts(p)
            validas = [norm(x) for x in str(p["respuesta"]).split("|")]
            if norm(resp.get(str(i))) in validas:
                actual["obt"] += pts(p)
    filas = []
    for s in secciones:
        if s["auto_max"] == 0:
            res = f"Revisión manual ({s['ab_max']:g} pts)"
        else:
            res = f"{s['obt']:g} / {s['auto_max']:g}"
            if s["ab_max"]:
                res += f"  + {s['ab_max']:g} pts abiertos"
        filas.append({"Sección": s["Sección"], "Resultado": res})
    return filas


def render_intento(preguntas, respuestas):
    for n, p in enumerate(preguntas):
        if p.get("encabezado"):
            st.markdown(f"#### {p['encabezado']}")
        if p.get("contexto"):
            st.caption(p["contexto"])
        mia = respuestas.get(str(n))
        mia_txt = mia if mia else "(sin respuesta)"
        enun = esc(p["enunciado"])
        if p["tipo"] == "abierta":
            etiqueta = pill(f"✍️ abierta · {pts(p):g} pts")
            st.markdown(f'<div class="q">{n + 1}. {enun} {etiqueta}</div>', unsafe_allow_html=True)
            caja(mia_txt)
        else:
            validas = [norm(x) for x in str(p["respuesta"]).split("|")]
            ok = norm(mia) in validas
            ganados = pts(p) if ok else 0.0
            marca = pill(f"✅ {ganados:g}/{pts(p):g}", "ok") if ok else pill(f"❌ {ganados:g}/{pts(p):g}", "todo")
            st.markdown(f'<div class="q">{n + 1}. {enun} {marca}</div>', unsafe_allow_html=True)
            caja(mia_txt, "ok" if ok else "bad")
            if not ok:
                st.caption(f"Respuesta correcta: {str(p['respuesta']).split('|')[0]}")


def califs_rows(uid):
    filas = []
    for r in q(
        """SELECT t.titulo, t.puntos_max, e.calificacion, e.feedback
           FROM entregas e JOIN tareas t ON t.id=e.tarea_id
           WHERE e.alumna_id=%s AND e.calificacion IS NOT NULL""",
        (uid,),
    ):
        filas.append({"Tipo": "Tarea", "Nombre": r["titulo"], "Puntos": float(r["calificacion"]),
                      "Máximo": float(r["puntos_max"]), "Comentarios": r["feedback"] or ""})
    for r in q(
        """SELECT x.titulo, i.auto_score, i.manual_score, i.puntos_max, i.feedback
           FROM intentos i JOIN examenes x ON x.id=i.examen_id
           WHERE i.alumna_id=%s AND i.revisado""",
        (uid,),
    ):
        filas.append({"Tipo": "Examen", "Nombre": r["titulo"],
                      "Puntos": float(r["auto_score"]) + float(r["manual_score"]),
                      "Máximo": float(r["puntos_max"]), "Comentarios": r["feedback"] or ""})
    return filas


def promedio(filas):
    vals = [f["Puntos"] / f["Máximo"] * 100 for f in filas if f["Máximo"]]
    return sum(vals) / len(vals) if vals else None


# ---------- Configuración inicial y login ----------
def setup_view():
    st.markdown(
        '<div class="login-hero"><div class="logo">🛠️</div><h1>Configuración inicial</h1>'
        "<p>Crea tu cuenta de administrador (profesor)</p></div>",
        unsafe_allow_html=True,
    )
    _, c, _ = st.columns([1, 1.2, 1])
    with c:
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
    st.markdown(
        '<div class="login-hero"><div class="logo">📘</div><h1>English Class</h1>'
        "<p>Tu espacio para aprender inglés</p></div>",
        unsafe_allow_html=True,
    )
    _, c, _ = st.columns([1, 1.2, 1])
    with c:
        t1, t2 = st.tabs(["Entrar", "Crear cuenta"])

        with t1:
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

        with t2:
            with st.form("registro"):
                nombre = st.text_input("Tu nombre")
                username = st.text_input("Elige un usuario (sin espacios)")
                pw = st.text_input("Contraseña (mínimo 6 caracteres)", type="password")
                pw2 = st.text_input("Repite la contraseña", type="password")
                codigo = st.text_input("Código de invitación")
                reg = st.form_submit_button("Crear cuenta")
            if reg:
                esperado = str(st.secrets.get("CODIGO_INVITACION", ""))
                if not esperado:
                    st.error("El registro no está habilitado.")
                elif codigo.strip() != esperado:
                    st.error("Código de invitación incorrecto.")
                elif not nombre.strip() or not username.strip():
                    st.warning("Completa tu nombre y tu usuario.")
                elif " " in username.strip():
                    st.warning("El usuario no puede tener espacios.")
                elif len(pw) < 6:
                    st.warning("La contraseña debe tener al menos 6 caracteres.")
                elif pw != pw2:
                    st.error("Las contraseñas no coinciden.")
                else:
                    try:
                        q(
                            "INSERT INTO usuarios (username,password_hash,nombre,rol) VALUES (%s,%s,%s,'alumna')",
                            (username.strip().lower(), hash_pw(pw), nombre.strip()),
                        )
                        st.success("Cuenta creada. Ya puedes entrar desde la pestaña «Entrar».")
                    except psycopg2.errors.UniqueViolation:
                        st.error("Ese usuario ya existe, elige otro.")


# ---------- Páginas del profesor ----------
def admin_inicio(user):
    hero(f"Hola, {user['nombre'].split()[0]} 👋", "Este es el resumen de tus clases")
    n_al = q("SELECT COUNT(*) AS n FROM usuarios WHERE rol='alumna'", one=True)["n"]
    n_cl = q("SELECT COUNT(*) AS n FROM clases", one=True)["n"]
    n_pt = q("SELECT COUNT(*) AS n FROM entregas WHERE calificacion IS NULL", one=True)["n"]
    n_pe = q("SELECT COUNT(*) AS n FROM intentos WHERE NOT revisado", one=True)["n"]
    c = st.columns(4)
    c[0].markdown(stat("👩‍🎓", "Alumnas", n_al), unsafe_allow_html=True)
    c[1].markdown(stat("📚", "Clases", n_cl), unsafe_allow_html=True)
    c[2].markdown(stat("📝", "Tareas por calificar", n_pt), unsafe_allow_html=True)
    c[3].markdown(stat("🧪", "Exámenes por revisar", n_pe), unsafe_allow_html=True)

    st.subheader("Últimos movimientos")
    movs = q(
        """SELECT * FROM (
             SELECT e.fecha_entrega AS fecha, 'Tarea' AS tipo, t.titulo AS detalle, u.nombre AS alumna
             FROM entregas e JOIN tareas t ON t.id=e.tarea_id JOIN usuarios u ON u.id=e.alumna_id
             UNION ALL
             SELECT i.fecha, 'Examen', x.titulo, u.nombre
             FROM intentos i JOIN examenes x ON x.id=i.examen_id JOIN usuarios u ON u.id=i.alumna_id
           ) m ORDER BY fecha DESC LIMIT 8"""
    )
    if not movs:
        st.info("Todavía no hay entregas ni exámenes resueltos.")
    else:
        df = pd.DataFrame(
            [{"Fecha": fmt_dt(m["fecha"]), "Tipo": m["tipo"], "Detalle": m["detalle"], "Alumna": m["alumna"]} for m in movs]
        )
        st.dataframe(df, hide_index=True)


def admin_alumnas(user):
    hero("Alumnas", "Crea cuentas, edita sus datos y administra su acceso")

    al = q("SELECT id, nombre, username FROM usuarios WHERE rol='alumna' ORDER BY nombre")

    with st.expander("➕ Nueva alumna", expanded=not al):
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
                        st.toast("Alumna creada ✅")
                        st.rerun()
                    except psycopg2.errors.UniqueViolation:
                        st.error("Ese usuario ya existe")
                else:
                    st.warning("Completa todo (contraseña de mínimo 6 caracteres).")

    if not al:
        st.info("Aún no hay alumnas. Crea la primera arriba.")
    else:
        filas = []
        for x in al:
            ne = q("SELECT COUNT(*) AS n FROM entregas WHERE alumna_id=%s", (x["id"],), one=True)["n"]
            ni = q("SELECT COUNT(*) AS n FROM intentos WHERE alumna_id=%s", (x["id"],), one=True)["n"]
            p = promedio(califs_rows(x["id"]))
            filas.append({
                "Nombre": x["nombre"],
                "Usuario": x["username"],
                "Tareas entregadas": ne,
                "Exámenes": ni,
                "Promedio": f"{p:.0f}%" if p is not None else "—",
            })
        st.dataframe(pd.DataFrame(filas), hide_index=True)

        st.subheader("Administrar alumna")
        ids = {x["id"]: x for x in al}
        aid = st.selectbox(
            "Selecciona una alumna",
            list(ids),
            format_func=lambda i: f"{ids[i]['nombre']} (@{ids[i]['username']})",
        )
        a = ids[aid]
        t1, t2, t3 = st.tabs(["✏️ Datos", "🔑 Contraseña", "🗑️ Eliminar"])

        with t1:
            with st.form(f"datos{aid}"):
                nn = st.text_input("Nombre", value=a["nombre"])
                nu = st.text_input("Usuario", value=a["username"])
                if st.form_submit_button("Guardar cambios"):
                    if nn.strip() and nu.strip():
                        try:
                            q(
                                "UPDATE usuarios SET nombre=%s, username=%s WHERE id=%s AND rol='alumna'",
                                (nn.strip(), nu.strip().lower(), aid),
                            )
                            st.toast("Datos actualizados ✅")
                            st.rerun()
                        except psycopg2.errors.UniqueViolation:
                            st.error("Ese usuario ya existe")
                    else:
                        st.warning("Nombre y usuario no pueden quedar vacíos.")

        with t2:
            with st.form(f"pw{aid}", clear_on_submit=True):
                npw = st.text_input("Nueva contraseña", type="password")
                if st.form_submit_button("Cambiar contraseña"):
                    if len(npw) >= 6:
                        q("UPDATE usuarios SET password_hash=%s WHERE id=%s", (hash_pw(npw), aid))
                        st.success("Contraseña actualizada")
                    else:
                        st.warning("Mínimo 6 caracteres.")

        with t3:
            n_ent = q("SELECT COUNT(*) AS n FROM entregas WHERE alumna_id=%s", (aid,), one=True)["n"]
            n_int = q("SELECT COUNT(*) AS n FROM intentos WHERE alumna_id=%s", (aid,), one=True)["n"]
            st.warning(
                f"Se borrarán la cuenta de {a['nombre']}, sus {n_ent} entrega(s) y sus {n_int} "
                "examen(es). Esto no se puede deshacer."
            )
            with st.form(f"del{aid}"):
                conf = st.text_input(f"Para confirmar, escribe su usuario: {a['username']}")
                if st.form_submit_button("Eliminar alumna"):
                    if conf.strip().lower() == a["username"]:
                        q("DELETE FROM usuarios WHERE id=%s AND rol='alumna'", (aid,))
                        st.toast("Alumna eliminada")
                        st.rerun()
                    else:
                        st.error("El usuario no coincide.")

    st.subheader("Mi cuenta")
    with st.expander("👤 Cambiar mi nombre o mi contraseña"):
        with st.form("mi_cuenta"):
            mn = st.text_input("Nombre", value=user["nombre"])
            actual = st.text_input("Contraseña actual", type="password")
            nueva = st.text_input("Nueva contraseña (déjala vacía si no quieres cambiarla)", type="password")
            if st.form_submit_button("Guardar"):
                fila = q("SELECT password_hash FROM usuarios WHERE id=%s", (user["id"],), one=True)
                if not bcrypt.checkpw(actual.encode(), fila["password_hash"].encode()):
                    st.error("La contraseña actual no es correcta.")
                elif not mn.strip():
                    st.warning("El nombre no puede quedar vacío.")
                elif nueva and len(nueva) < 8:
                    st.warning("La nueva contraseña debe tener al menos 8 caracteres.")
                else:
                    if nueva:
                        q(
                            "UPDATE usuarios SET nombre=%s, password_hash=%s WHERE id=%s",
                            (mn.strip(), hash_pw(nueva), user["id"]),
                        )
                    else:
                        q("UPDATE usuarios SET nombre=%s WHERE id=%s", (mn.strip(), user["id"]))
                    st.session_state.user["nombre"] = mn.strip()
                    st.toast("Cuenta actualizada ✅")
                    st.rerun()

def admin_clases(user):
    hero("Clases y notas", "Lo que se vio en cada clase, para que ella estudie")
    with st.form("nueva_clase", clear_on_submit=True):
        fecha = st.date_input("Fecha", date.today())
        tema = st.text_input("Tema")
        notas = st.text_area("Notas de estudio (acepta Markdown)", height=250)
        if st.form_submit_button("Guardar clase") and tema:
            q("INSERT INTO clases (fecha,tema,notas) VALUES (%s,%s,%s)", (fecha, tema, notas))
            st.success("Clase guardada")
    for c in q("SELECT * FROM clases ORDER BY fecha DESC, id DESC"):
        with st.expander(f"📚 {c['fecha']} · {c['tema']}"):
            st.markdown(c["notas"] or "_Sin notas_")
            if st.button("Eliminar (borra sus tareas)", key=f"delc{c['id']}"):
                q("DELETE FROM clases WHERE id=%s", (c["id"],))
                st.rerun()


def admin_tareas(user):
    hero("Tareas", "Publica la tarea después de cada clase")
    clases = q("SELECT id, fecha, tema FROM clases ORDER BY fecha DESC, id DESC")
    if not clases:
        st.info("Primero crea una clase.")
        return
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
        with st.expander(f"📝 {tr['titulo']} (límite {tr['fecha_limite']})"):
            st.write(tr["instrucciones"])
            if st.button("Eliminar", key=f"delt{tr['id']}"):
                q("DELETE FROM tareas WHERE id=%s", (tr["id"],))
                st.rerun()


def admin_revisar(user):
    hero("Revisar tareas", "Entregas que esperan calificación")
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
        with st.expander(f"⏳ {e['nombre']} · {e['titulo']} · {fmt_dt(e['fecha_entrega'])}"):
            st.markdown("**Instrucciones**")
            caja(e["instrucciones"] or "—")
            st.markdown("**Respuesta**")
            caja(e["respuesta"] or "(sin texto)")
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


def estado_tarea(r):
    if r["entrega_id"] is None:
        return "📌", "Sin entregar"
    if r["calificacion"] is None:
        return "⏳", "Por calificar"
    return "✅", "Calificadas"


def admin_hist_tareas(user):
    hero("Historial de tareas", "Todo lo asignado y entregado, con el detalle completo")
    alumnas = q("SELECT id, nombre FROM usuarios WHERE rol='alumna' ORDER BY nombre")
    if not alumnas:
        st.info("Aún no hay alumnas registradas.")
        return
    nombres = {a["id"]: a["nombre"] for a in alumnas}
    c1, c2 = st.columns(2)
    sel = c1.selectbox("Alumna", [0] + list(nombres), format_func=lambda i: "Todas" if i == 0 else nombres[i])
    est_sel = c2.selectbox("Estado", ["Todos", "Sin entregar", "Por calificar", "Calificadas"])

    rows = q(
        """SELECT u.id AS alumna_id, u.nombre, t.id AS tarea_id, t.titulo, t.instrucciones,
                  t.puntos_max, t.fecha_limite, c.tema, c.fecha AS fecha_clase,
                  e.id AS entrega_id, e.respuesta, e.archivo, e.fecha_entrega,
                  e.calificacion, e.feedback
           FROM usuarios u
           CROSS JOIN tareas t
           JOIN clases c ON c.id=t.clase_id
           LEFT JOIN entregas e ON e.tarea_id=t.id AND e.alumna_id=u.id
           WHERE u.rol='alumna'
           ORDER BY t.id DESC, u.nombre"""
    )
    filtradas = [
        r for r in rows
        if (sel == 0 or r["alumna_id"] == sel) and (est_sel == "Todos" or estado_tarea(r)[1] == est_sel)
    ]
    st.caption(f"{len(filtradas)} registro(s)")
    if not filtradas:
        st.info("No hay registros con esos filtros.")

    for r in filtradas:
        ico, _ = estado_tarea(r)
        k = f"{r['tarea_id']}_{r['alumna_id']}"
        with st.expander(f"{ico} {r['nombre']} · {r['titulo']}"):
            meta([
                ("Alumna", r["nombre"]),
                ("Clase", f"{r['tema']} ({r['fecha_clase']:%d/%m/%Y})"),
                ("Fecha límite", f"{r['fecha_limite']:%d/%m/%Y}" if r["fecha_limite"] else "—"),
                ("Entregada", fmt_dt(r["fecha_entrega"])),
                ("Puntos máx.", f"{float(r['puntos_max']):g}"),
                ("Calificación", f"{float(r['calificacion']):g}" if r["calificacion"] is not None else "—"),
            ])
            tarde = (
                r["fecha_entrega"] and r["fecha_limite"]
                and r["fecha_entrega"].astimezone(TZ).date() > r["fecha_limite"]
            )
            if tarde:
                st.markdown(pill("⏰ Entregada tarde", "todo"), unsafe_allow_html=True)
            st.markdown("**Instrucciones**")
            caja(r["instrucciones"] or "—")
            if r["entrega_id"] is None:
                st.caption("Aún no hay entrega de esta alumna.")
                continue
            st.markdown("**Respuesta de la alumna**")
            caja(r["respuesta"] or "(sin texto)")
            if r["archivo"]:
                st.image(bytes(r["archivo"]))
            cal = st.number_input(
                "Calificación", 0.0, float(r["puntos_max"]),
                value=float(r["calificacion"] or 0), step=0.5, key=f"hc{k}",
            )
            fb = st.text_area("Retroalimentación", value=r["feedback"] or "", key=f"hf{k}")
            if st.button("Guardar calificación", key=f"hs{k}"):
                q("UPDATE entregas SET calificacion=%s, feedback=%s WHERE id=%s", (cal, fb, r["entrega_id"]))
                st.rerun()


def admin_examenes(user):
    hero("Exámenes", "Crea, publica y administra tus evaluaciones")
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
    exs = q("SELECT id, titulo, publicado, preguntas FROM examenes ORDER BY id DESC")
    if not exs:
        st.info("Aún no has creado exámenes.")
    for ex in exs:
        c1, c2, c3 = st.columns([4, 1, 1])
        estado = pill("Publicado", "ok") if ex["publicado"] else pill("Borrador", "wait")
        c1.markdown(
            f"**{esc(ex['titulo'])}** &nbsp; {estado} <small>{len(ex['preguntas'])} preguntas</small>",
            unsafe_allow_html=True,
        )
        if c2.button("Ocultar" if ex["publicado"] else "Publicar", key=f"pub{ex['id']}"):
            q("UPDATE examenes SET publicado=NOT publicado WHERE id=%s", (ex["id"],))
            st.rerun()
        if c3.button("Eliminar", key=f"dex{ex['id']}"):
            q("DELETE FROM examenes WHERE id=%s", (ex["id"],))
            st.rerun()

    n = q("SELECT COUNT(*) AS n FROM intentos WHERE NOT revisado", one=True)["n"]
    if n:
        st.info(f"Tienes {n} intento(s) por revisar en **Historial de exámenes**.")


def admin_hist_examenes(user):
    hero("Historial de exámenes", "Cada intento con todas las respuestas, correcciones y desglose")
    rows = q(
        """SELECT i.id, i.respuestas, i.auto_score, i.manual_score, i.puntos_max, i.revisado,
                  i.feedback, i.fecha, u.nombre, x.titulo, x.preguntas
           FROM intentos i
           JOIN usuarios u ON u.id=i.alumna_id
           JOIN examenes x ON x.id=i.examen_id
           ORDER BY i.fecha DESC"""
    )
    if not rows:
        st.info("Todavía no hay exámenes resueltos.")
        return
    titulos = sorted({r["titulo"] for r in rows})
    alumnas = sorted({r["nombre"] for r in rows})
    c1, c2, c3 = st.columns(3)
    f_ex = c1.selectbox("Examen", ["Todos"] + titulos)
    f_al = c2.selectbox("Alumna", ["Todas"] + alumnas)
    f_es = c3.selectbox("Estado", ["Todos", "Por revisar", "Revisados"])
    filtradas = [
        r for r in rows
        if (f_ex == "Todos" or r["titulo"] == f_ex)
        and (f_al == "Todas" or r["nombre"] == f_al)
        and (f_es == "Todos" or (f_es == "Por revisar") == (not r["revisado"]))
    ]
    st.caption(f"{len(filtradas)} intento(s)")

    for r in filtradas:
        auto = float(r["auto_score"])
        manual = float(r["manual_score"])
        maxp = float(r["puntos_max"])
        abiertas_max = sum(pts(p) for p in r["preguntas"] if p["tipo"] == "abierta")
        total = auto + manual
        ico = "✅" if r["revisado"] else "⏳"
        with st.expander(f"{ico} {r['titulo']} · {r['nombre']} · {fmt_dt(r['fecha'])}"):
            t1, t2, t3 = st.tabs(["📋 Resumen", "🔎 Respuestas completas", "✏️ Revisión"])
            with t1:
                meta([
                    ("Alumna", r["nombre"]),
                    ("Examen", r["titulo"]),
                    ("Fecha", fmt_dt(r["fecha"])),
                    ("Automático", f"{auto:g} / {maxp - abiertas_max:g}"),
                    ("Preguntas abiertas", f"{manual:g} / {abiertas_max:g}" if r["revisado"] else "Sin revisar"),
                    ("Total", f"{total:g} / {maxp:g} ({total / maxp * 100:.0f}%)" if r["revisado"] else "En revisión"),
                ])
                st.markdown("**Desglose por sección**")
                st.dataframe(pd.DataFrame(desglose(r["preguntas"], r["respuestas"])), hide_index=True)
                if r["feedback"]:
                    st.markdown("**Retroalimentación**")
                    caja(r["feedback"])
            with t2:
                render_intento(r["preguntas"], r["respuestas"])
            with t3:
                if abiertas_max > 0:
                    man = st.number_input(
                        f"Puntos de respuestas abiertas (máx {abiertas_max:g})",
                        0.0, abiertas_max, value=min(manual, abiertas_max), step=0.5, key=f"hm{r['id']}",
                    )
                else:
                    st.caption("Este examen se calificó por completo de forma automática.")
                    man = 0.0
                fb = st.text_area("Retroalimentación", value=r["feedback"] or "", key=f"hfb{r['id']}")
                if st.button("Guardar revisión", key=f"hr{r['id']}"):
                    q(
                        "UPDATE intentos SET manual_score=%s, feedback=%s, revisado=true WHERE id=%s",
                        (man, fb, r["id"]),
                    )
                    st.rerun()


# ---------- Páginas de la alumna ----------
def alumna_inicio(user):
    hero(f"Hola, {user['nombre'].split()[0]} 👋", "Este es tu progreso")
    prom = promedio(califs_rows(user["id"]))
    pend_t = q(
        """SELECT COUNT(*) AS n FROM tareas t
           WHERE NOT EXISTS (SELECT 1 FROM entregas e WHERE e.tarea_id=t.id AND e.alumna_id=%s)""",
        (user["id"],), one=True,
    )["n"]
    pend_e = q(
        """SELECT COUNT(*) AS n FROM examenes x
           WHERE x.publicado AND NOT EXISTS
                 (SELECT 1 FROM intentos i WHERE i.examen_id=x.id AND i.alumna_id=%s)""",
        (user["id"],), one=True,
    )["n"]
    c = st.columns(3)
    c[0].markdown(stat("📊", "Promedio", f"{prom:.0f}%" if prom is not None else "—"), unsafe_allow_html=True)
    c[1].markdown(stat("📌", "Tareas pendientes", pend_t), unsafe_allow_html=True)
    c[2].markdown(stat("🧪", "Exámenes por hacer", pend_e), unsafe_allow_html=True)
    prox = q(
        """SELECT titulo, fecha_limite FROM tareas t
           WHERE fecha_limite IS NOT NULL
             AND NOT EXISTS (SELECT 1 FROM entregas e WHERE e.tarea_id=t.id AND e.alumna_id=%s)
           ORDER BY fecha_limite LIMIT 1""",
        (user["id"],), one=True,
    )
    if prox:
        st.info(f"📌 Próxima entrega: **{prox['titulo']}** — {prox['fecha_limite']:%d/%m/%Y}")


def alumna_notas(user):
    hero("Mis notas", "Repasa lo que vimos en cada clase")
    clases = q("SELECT * FROM clases ORDER BY fecha DESC, id DESC")
    if not clases:
        st.info("Aún no hay notas.")
    for c in clases:
        with st.expander(f"📖 {c['fecha']} · {c['tema']}"):
            st.markdown(c["notas"] or "_Sin notas_")


def alumna_tareas(user):
    hero("Mis tareas", "Entrega tu tarea y consulta tu calificación")
    tareas = q(
        """SELECT t.*, c.tema, e.respuesta AS mi_respuesta, e.archivo AS mi_archivo,
                  e.calificacion, e.feedback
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
            caja(t["instrucciones"] or "—")
            if t["calificacion"] is not None:
                st.success(f"Calificación: {float(t['calificacion']):g} / {float(t['puntos_max']):g}")
                if t["feedback"]:
                    st.info(t["feedback"])
                st.markdown("**Tu respuesta**")
                caja(t["mi_respuesta"] or "(sin texto)")
                if t["mi_archivo"]:
                    st.image(bytes(t["mi_archivo"]))
            else:
                with st.form(f"tarea{t['id']}"):
                    txt = st.text_area("Tu respuesta", value=t["mi_respuesta"] or "", height=200)
                    if t["mi_archivo"]:
                        st.caption("Ya subiste una foto. Si subes otra, la reemplaza.")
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
    render_intento(ex["preguntas"], intento["respuestas"])


def alumna_examenes(user):
    hero("Mis exámenes", "Resuélvelos con calma y revisa tus resultados")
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
                    st.markdown(f'<div class="q">{i + 1}. {esc(p["enunciado"])}</div>', unsafe_allow_html=True)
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
    hero("Mis calificaciones", "Todas tus notas en un solo lugar")
    filas = califs_rows(user["id"])
    if not filas:
        st.info("Todavía no tienes calificaciones.")
        return
    df = pd.DataFrame(filas)
    df["%"] = (df["Puntos"] / df["Máximo"] * 100).round(0)
    st.metric("Promedio general", f"{df['%'].mean():.0f}%")
    st.dataframe(df, hide_index=True)


ADMIN = {
    "🏠 Inicio": admin_inicio,
    "👩‍🎓 Alumnas": admin_alumnas,
    "📚 Clases": admin_clases,
    "📝 Tareas": admin_tareas,
    "✅ Revisar tareas": admin_revisar,
    "🗂️ Historial de tareas": admin_hist_tareas,
    "🧪 Exámenes": admin_examenes,
    "📜 Historial de exámenes": admin_hist_examenes,
}

ALUMNA = {
    "🏠 Inicio": alumna_inicio,
    "📖 Notas": alumna_notas,
    "📝 Tareas": alumna_tareas,
    "🧪 Exámenes": alumna_examenes,
    "📊 Calificaciones": alumna_califs,
}


# ---------- Main ----------
def main():
    inject_css()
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
    paginas = ADMIN if user["rol"] == "admin" else ALUMNA
    with st.sidebar:
        st.markdown('<div class="brand">📘 English<span>Class</span></div>', unsafe_allow_html=True)
        rol = "Profesor" if user["rol"] == "admin" else "Alumna"
        st.markdown(
            f'<div class="chip"><b>{esc(user["nombre"])}</b><small>{rol}</small></div>',
            unsafe_allow_html=True,
        )
        seleccion = st.radio("Menú", list(paginas), label_visibility="collapsed", key="menu")
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Cerrar sesión"):
            st.session_state.clear()
            st.rerun()
    paginas[seleccion](user)


main()
