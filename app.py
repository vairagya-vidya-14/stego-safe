from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file
import MySQLdb
import os
from models import User, db
from itsdangerous import URLSafeTimedSerializer
from flask_mail import Mail, Message
from models import User  # your User model
from werkzeug.security import generate_password_hash,check_password_hash



import random
import subprocess
import wave
from werkzeug.utils import secure_filename



from utils.steg import (
    encode_image, decode_image,
    encode_video, decode_video,
    encode_audio, decode_audio,
)






app = Flask(__name__)
app.secret_key = 'secretkey123'
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "output"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# ---------- DATABASE CONNECTION ----------
def get_db_connection():
    return MySQLdb.connect(
        host="localhost",
        user="root",
        passwd="2005",
        db="steganography_db",
        charset='utf8mb4'
    )

# ---------- HOME / LOGIN ----------
@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute(
            "SELECT * FROM users WHERE email=%s AND password=%s",
            (email, password)
        )
        user = cur.fetchone()
        conn.close()

        if user:
            session['user_id'] = user[0]
            session['email'] = user[1]
            flash("Login successful!", "success")
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid email or password!", "danger")

    return render_template('login.html')


# ---------- REGISTER ----------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        phone = request.form.get('phone')

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE email=%s", (email,))
        existing = cur.fetchone()

        if existing:
            flash("Email already exists!", "danger")
        else:
            cur.execute(
                "INSERT INTO users (username, email, password, phone) VALUES (%s, %s, %s, %s)",
                (username, email, password, phone)
            )
            conn.commit()
            flash("Registered successfully!", "success")

        conn.close()
        return redirect(url_for('login'))

    return render_template('register.html')

# ---------- FORGOT PASSWORD ----------
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'vidyavairagya@gmail.com'
app.config['MAIL_PASSWORD'] = 'chwa bhof pugv rxwm'  # NOT your Gmail password
mail = Mail(app)

@app.route('/forgot', methods=['GET', 'POST'])
def forgot():
    if request.method == 'POST':
        email = request.form.get('email')

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cur.fetchone()

        if user:
            otp = random.randint(100000, 999999)

            session['otp'] = str(otp)
            session['reset_email'] = email

            try:
                msg = Message(
                    "Password Reset OTP",
                    sender=app.config['MAIL_USERNAME'],
                    recipients=[email]
                )
                msg.body = f"Your OTP is {otp}"
                mail.send(msg)

                flash("OTP sent to your email!", "success")
                return redirect(url_for('verify_otp'))

            except Exception as e:
                print(e)
                flash("Email failed!", "danger")
        else:
            flash("Email not found!", "danger")

        conn.close()

    return render_template('forgot.html')

# ---------- VERIFY OTP ----------
@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    if request.method == 'POST':
        user_otp = request.form.get('otp')

        if user_otp == session.get('otp'):
            return redirect(url_for('reset_password'))
        else:
            flash("Invalid OTP", "danger")

    return render_template('verify_otp.html')

# ---------- RESET PASSWORD ----------
@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    if request.method == 'POST':
        new_password = request.form.get('password')
        email = session.get('reset_email')

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute(
            "UPDATE users SET password=%s WHERE email=%s",
            (new_password, email)
        )
        conn.commit()
        conn.close()

        session.pop('otp', None)
        session.pop('reset_email', None)

        flash("Password reset successful!", "success")
        return redirect(url_for('login'))

    return render_template('reset_password.html')






# ---------- DASHBOARD ----------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash("Please login first!", "danger")
        return redirect(url_for('login'))
    return render_template('dashboard.html')


# ---------- IMAGE STEGANOGRAPHY ----------
# Image menu (user chooses encrypt or decrypt)
@app.route('/image_steg', methods=['GET'])
def image_steg():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('image_menu.html')


# Encrypt Image
@app.route('/image_steg/encrypt', methods=['GET', 'POST'])
def image_steg_encrypt():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        file = request.files.get('image')
        message = request.form.get('message')
        if not file or not message:
            flash("Please provide both image and message!", "danger")
            return render_template('encrypt_image.html')

        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        output_path = os.path.join(app.config['UPLOAD_FOLDER'], "encrypted_" + filename)
        encode_image(filepath, message, output_path)

        flash("Image encrypted successfully!", "success")
        return send_file(output_path, as_attachment=True)

    return render_template('encrypt_image.html')


# Decrypt Image
@app.route('/image_steg/decrypt', methods=['GET', 'POST'])
def image_steg_decrypt():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    decrypted_msg = None
    if request.method == 'POST':
        file = request.files.get('image')
        if not file:
            flash("Please upload an image!", "danger")
            return render_template('decrypt_image.html')

        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        decrypted_msg = decode_image(filepath)

    return render_template('decrypt_image.html', message=decrypted_msg)


# ---------- VIDEO STEGANOGRAPHY ----------



# ---------- VIDEO MENU ----------
@app.route('/video_steg')
def video_steg():
    return render_template('video_menu.html')


# ---------- VIDEO ENCRYPT ----------





# -------- ENCRYPT --------
def encode_video(video_path, message, output_path):

    with open(video_path, "rb") as f:
        video = f.read()

    with open(output_path, "wb") as f:
        f.write(video)
        f.write(b"\n")
        f.write(message.encode())
        f.write(b"#####")

# -------- DECRYPT --------
def decode_video(video_path):

    with open(video_path, "rb") as f:
        data = f.read()

    marker = b"#####"

    pos = data.rfind(marker)

    if pos == -1:
        return "No hidden message found"

    start = data.rfind(b'\n', 0, pos)

    secret = data[start+1:pos]

    return secret.decode(errors="ignore")




# -------- ENCRYPT ROUTE --------
@app.route("/video_steg/encrypt", methods=["GET","POST"])
def video_encrypt():

    if request.method == "POST":

        video = request.files["video"]
        message = request.form["message"]

        video_path = os.path.join(UPLOAD_FOLDER, video.filename)
        video.save(video_path)

        output_path = os.path.join(OUTPUT_FOLDER, "encrypted_"+video.filename)

        encode_video(video_path, message, output_path)

        return send_file(output_path, as_attachment=True)

    return render_template("encrypt_video.html")


# -------- DECRYPT ROUTE --------
@app.route("/video_steg/decrypt", methods=["GET","POST"])
def video_decrypt():

    message = ""

    if request.method == "POST":

        video = request.files["video"]

        video_path = os.path.join(UPLOAD_FOLDER, video.filename)
        video.save(video_path)

        message = decode_video(video_path)

    return render_template("decrypt_video.html", message=message)





#------audio-------------





@app.route('/audio_steg')
def audio_steg():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('audio_menu.html')

#-----encrypt-------

@app.route('/audio/encrypt', methods=['GET', 'POST'])
def audio_encrypt():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        file = request.files.get('audio')
        message = request.form.get('message')

        if not file or not message:
            flash("Upload WAV file and message", "danger")
            return render_template('encrypt_audio.html')

        if not file.filename.lower().endswith('.wav'):
            flash("Only WAV files allowed", "danger")
            return render_template('encrypt_audio.html')

        filename = secure_filename(file.filename)
        input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        output_path = os.path.join(
            app.config['UPLOAD_FOLDER'], 'encrypted_' + filename
        )

        file.save(input_path)
        encode_audio(input_path, message, output_path)

        return send_file(output_path, as_attachment=True)

    return render_template('encrypt_audio.html')

#----------decrypt---------


@app.route('/audio/decrypt', methods=['GET', 'POST'])
def audio_decrypt():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    message = None

    if request.method == 'POST':
        file = request.files.get('audio')

        if not file or not file.filename.lower().endswith('.wav'):
            flash("Upload encrypted WAV file", "danger")
            return render_template('decrypt_audio.html')

        filename = secure_filename(file.filename)
        path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(path)

        message = decode_audio(path)

    return render_template('decrypt_audio.html', message=message)


# ---------- HISTORY ----------
@app.route('/history')
def history():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT action, filename, created_at FROM history WHERE user_id=%s ORDER BY created_at DESC",
                (session['user_id'],))
    data = cur.fetchall()
    conn.close()
    return render_template('history.html', history=data)


# ---------- PROFILE ----------


@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        flash("Please login first!", "danger")
        return redirect(url_for('login'))

    conn = get_db_connection()
    cur = conn.cursor()

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        phone = request.form.get('phone')

        if not username or not password:
            flash("All fields are required!", "danger")
        else:
            cur.execute(
                "UPDATE users SET username=%s, password=%s WHERE id=%s",
                (username, password, session['user_id'])
            )
            conn.commit()
            flash("Profile updated successfully!", "success")

    cur.execute("SELECT username, email, password, phone FROM users WHERE id=%s",
            (session['user_id'],))
    user = cur.fetchone()

    conn.close()

    return render_template('profile.html', user=user)


# ---------- LOGOUT ----------
@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully!", "info")
    return redirect(url_for('login'))







if __name__ == '__main__':
    app.run(debug=True)



