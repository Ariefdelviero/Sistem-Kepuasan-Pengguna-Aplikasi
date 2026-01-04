from flask import Flask, render_template, request, redirect, session, send_file, flash
import sqlite3
import pandas as pd
import io

app = Flask(__name__)
app.secret_key = "pjbl_probabilitas"

# ---------------- Database ----------------
def get_db():
    return sqlite3.connect(r"D:\survey_kepuasan_python\survey.db")

with get_db() as conn:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS survei (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kepuasan INTEGER
        )
    """)

# ---------------- Halaman Utama (Survei) ----------------
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        kepuasan = request.form.get("kepuasan")
        if kepuasan:
            with get_db() as conn:
                conn.execute("INSERT INTO survei (kepuasan) VALUES (?)", (kepuasan,))
            session["popup"] = True
            return redirect("/")

    show_popup = session.pop("popup", False)
    return render_template("index.html", show_popup=show_popup)

# ---------------- Login Admin ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if username == "admin" and password == "admin123":
            session["admin"] = True
            return redirect("/admin")
        else:
            error = "Username atau password salah"

    return render_template("login.html", error=error)

# ---------------- Logout ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ---------------- Dashboard Admin ----------------
@app.route("/admin")
def admin():
    if not session.get("admin"):
        return redirect("/login")

    with get_db() as conn:
        cur = conn.cursor()
        cur.execute("SELECT kepuasan FROM survei")
        data = [row[0] for row in cur.fetchall()]

    total = len(data)
    counts = {i: data.count(i) for i in range(1,6)}
    probabilitas = {k: round((v / total)*100,2) if total > 0 else 0 for k,v in counts.items()}

    return render_template(
        "admin.html",
        total=total,
        counts=counts,
        probabilitas=probabilitas
    )

# ---------------- Lihat Data Survei ----------------
@app.route("/data")
def view_data():
    if not session.get("admin"):
        return redirect("/login")

    with get_db() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM survei ORDER BY id ASC")
        data = cur.fetchall()

    return render_template("data.html", data=data)

# ---------------- Download Excel ----------------
@app.route("/download_excel")
def download_excel():
    if not session.get("admin"):
        return redirect("/login")

    with get_db() as conn:
        df = pd.read_sql_query("SELECT * FROM survei ORDER BY id ASC", conn)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Survei')
    output.seek(0)

    return send_file(
        output,
        download_name="data_survei.xlsx",
        as_attachment=True,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

# ---------------- Hapus Data ----------------
@app.route('/hapus/<int:id>', methods=['POST'])
def hapus_data(id):
    if not session.get("admin"):
        return redirect("/login")

    with get_db() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM survei WHERE id = ?", (id,))
        conn.commit()

    flash("Data survei berhasil dihapus", "success")
    return redirect("/data")


if __name__ == "__main__":
    app.run(debug=True)
