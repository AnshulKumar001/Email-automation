from flask import Flask, request, jsonify, render_template
import smtplib
import threading
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
import os
import time

app = Flask(__name__)

# Global status tracker
status = {
    "running": False,
    "total": 0,
    "sent": 0,
    "failed": 0,
    "log": []
}

def send_emails_thread(sender_email, app_password, hr_emails, subject, body, resume_path, delay, name, phone, linkedin, github):
    global status
    status["running"] = True
    status["total"]   = len(hr_emails)
    status["sent"]    = 0
    status["failed"]  = 0
    status["log"]     = []

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, app_password)
    except Exception as e:
        status["log"].append({"email": "—", "status": "error", "msg": f"Login failed: {str(e)}"})
        status["running"] = False
        return

    for hr_email in hr_emails:
        msg = MIMEMultipart()
        msg['From']    = sender_email
        msg['To']      = hr_email
        msg['Subject'] = subject

        msg.attach(MIMEText(body, 'plain'))

        # Attach resume if path exists
        if resume_path and os.path.exists(resume_path):
            with open(resume_path, "rb") as f:
                part = MIMEApplication(f.read(), Name="resume.pdf")
                part['Content-Disposition'] = 'attachment; filename="resume.pdf"'
                msg.attach(part)

        try:
            server.send_message(msg)
            status["sent"] += 1
            status["log"].append({"email": hr_email, "status": "ok", "msg": "Sent successfully"})
        except Exception as e:
            status["failed"] += 1
            status["log"].append({"email": hr_email, "status": "fail", "msg": str(e)})

        time.sleep(delay)

    server.quit()
    status["running"] = False


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/send", methods=["POST"])
def send():
    global status
    if status["running"]:
        return jsonify({"error": "Campaign already running!"}), 400

    data         = request.json
    sender_email = data.get("email")
    app_password = data.get("password")
    hr_emails    = data.get("hr_emails", [])
    subject      = data.get("subject", "Application for AI/ML Internship")
    body         = data.get("body", "")
    resume_path  = data.get("resume_path", "")
    delay        = int(data.get("delay", 5))
    name         = data.get("name", "")
    phone        = data.get("phone", "")
    linkedin     = data.get("linkedin", "")
    github       = data.get("github", "")

    if not sender_email or not app_password or not hr_emails:
        return jsonify({"error": "Missing required fields"}), 400

    t = threading.Thread(target=send_emails_thread, args=(
        sender_email, app_password, hr_emails,
        subject, body, resume_path, delay,
        name, phone, linkedin, github
    ))
    t.daemon = True
    t.start()

    return jsonify({"message": "Campaign started!", "total": len(hr_emails)})


@app.route("/status")
def get_status():
    return jsonify(status)


#if __name__ == "__main__":
#    app.run(debug=True, port=5000)
if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    from waitress import serve
    print(f"Server running on port {port}")
    serve(app, host="0.0.0.0", port=port)