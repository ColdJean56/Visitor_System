import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv

# ===== 1) 환경변수 로드 =====
load_dotenv()  # .env가 있으면 읽어 ENV로 올림

app = Flask(__name__)

# ===== 2) 보안/DB 설정을 ENV에서 읽기 (없으면 기본값) =====
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev')  # flash, session에 필요
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///visitors.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ===== 3) DB 모델 =====
class Visitor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    applicant1 = db.Column(db.String(50))   # 담당자 성함
    phone1 = db.Column(db.String(20))       # 담당자 전화번호
    company = db.Column(db.String(50))      # 회사
    department = db.Column(db.String(50))   # 부서
    applicant2 = db.Column(db.String(50))   # 방문자 성함
    phone2 = db.Column(db.String(20))       # 방문자 전화번호
    org = db.Column(db.String(100))         # 방문 업체
    purpose = db.Column(db.String(200))     # 방문 목적
    people = db.Column(db.Integer)          # 인원 수
    car_info = db.Column(db.String(100))    # 차량 정보
    start_date = db.Column(db.String(20))   # 방문 시작일
    end_date = db.Column(db.String(20))     # 방문 종료일
    start_time = db.Column(db.String(10))   # 방문 시작 시간
    end_time = db.Column(db.String(10))     # 방문 종료 시간
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default="대기") # 대기 / 승인 / 반려

with app.app_context():
    db.create_all()  # 처음 실행 시 테이블 생성

# ===== 4) 라우트 =====
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/healthz")
def healthz():
    return "ok", 200

@app.route("/reserve", methods=["GET", "POST"])
def reserve():
    if request.method == "POST":
        applicant1 = request.form.get("applicant1", "").strip()
        phone1 = request.form.get("phone1", "").strip()
        company = request.form.get("company", "").strip()
        department = request.form.get("department", "").strip()
        applicant2 = request.form.get("applicant2", "").strip()
        phone2 = request.form.get("phone2", "").strip()
        org = request.form.get("org", "")
        purpose = request.form.get("purpose", "")
        people = request.form.get("people")
        car_info = request.form.get("car_info", "")
        start_date = request.form.get("start_date", "")
        end_date = request.form.get("end_date", "")
        start_time = request.form.get("start_time", "")
        end_time = request.form.get("end_time", "")

        try:
            people = int(people) if people else 0
        except ValueError:
            people = 0

        new_visit = Visitor(
            applicant1=applicant1,
            phone1=phone1,
            company=company,
            department=department,
            applicant2=applicant2,
            phone2=phone2,
            org=org,
            purpose=purpose,
            people=people,
            car_info=car_info,
            start_date=start_date,
            end_date=end_date,
            start_time=start_time,
            end_time=end_time
        )
        db.session.add(new_visit)
        db.session.commit()
        return render_template("success.html")
    return render_template("reserve_form.html")

@app.route("/history", methods=["GET", "POST"])
def history():
    if request.method == "POST":
        name = request.form.get("name")
        phone2 = request.form.get("phone2")
        visitors = Visitor.query.filter_by(applicant2=name, phone2=phone2).all()
        return render_template("history.html", visitors=visitors, searched=True)
    return render_template("history.html", visitors=[], searched=False)

@app.route("/history_all")
def history_all():
    visitors = Visitor.query.all()
    return render_template("history.html", visitors=visitors, searched=True)

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        applicant1 = request.form.get("applicant1")
        phone1 = request.form.get("phone1")
        visitor_id = request.form.get("visitor_id")
        action = request.form.get("action")

        if visitor_id and action:  # 승인/반려
            visitor = Visitor.query.get(visitor_id)
            if visitor:
                if action == "approve":
                    visitor.status = "승인"
                    flash("승인 처리되었습니다.")
                elif action == "reject":
                    visitor.status = "반려"
                    flash("반려 처리되었습니다.")
                db.session.commit()
            return redirect(url_for("admin"))

        else:  # 담당자 조회
            visitors = Visitor.query.filter_by(applicant1=applicant1, phone1=phone1).all()
            return render_template("admin.html", visitors=visitors, searched=True)

    return render_template("admin.html", visitors=[], searched=False)

# JSON API (필드명 수정!!)
@app.route("/api/visitors")
def api_visitors():
    visitors = Visitor.query.all()
    return jsonify([
        {
            "id": v.id,
            "applicant1": v.applicant1,
            "phone1": v.phone1,
            "applicant2": v.applicant2,
            "phone2": v.phone2,
            "org": v.org,
            "purpose": v.purpose,
            "people": v.people,
            "car_info": v.car_info,
            "start_date": v.start_date,
            "end_date": v.end_date,
            "start_time": v.start_time,
            "end_time": v.end_time,
            "status": v.status,
        }
        for v in visitors
    ])

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))  # Cloudtype가 주는 PORT 사용
    app.run(host="0.0.0.0", port=port)
