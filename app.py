from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ============ МОДЕЛИ БАЗЫ ДАННЫХ ============

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    full_name = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    date = db.Column(db.String(20), nullable=False)
    time = db.Column(db.String(10), nullable=False)
    doctor = db.Column(db.String(50), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Discharge(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    doctor_name = db.Column(db.String(100))
    doctor_specialty = db.Column(db.String(100))
    diagnosis = db.Column(db.String(200))
    prescription = db.Column(db.Text)
    recommendations = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Doctor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    specialty = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)

# ============ СОЗДАНИЕ ТАБЛИЦ ============

with app.app_context():
    db.create_all()
    
    # Добавляем тестовых врачей, если их нет
    if Doctor.query.count() == 0:
        doctors = [
            Doctor(name='Иванов И.И', specialty='Терапевт', description='Опытный терапевт'),
            Doctor(name='Петров П.П', specialty='Хирург', description='Врач-хирург'),
            Doctor(name='Сидоров С.С', specialty='Невролог', description='Специалист по нервной системе'),
        ]
        for d in doctors:
            db.session.add(d)
        db.session.commit()
    
    # Добавляем тестового пользователя, если нет
    if User.query.count() == 0:
        test_user = User(
            username='test',
            password='test123',
            full_name='Тестовый Пользователь',
            phone='+7 999 123-45-67'
        )
        db.session.add(test_user)
        db.session.commit()
        
        # Добавляем тестовые выписки
        discharges = [
            Discharge(
                user_id=1,
                doctor_name='Иванов И.И',
                doctor_specialty='Терапевт',
                diagnosis='Грипп',
                prescription='Парацетамол 500 мг, 3 раза в день',
                recommendations='Постельный режим, обильное питьё'
            ),
            Discharge(
                user_id=1,
                doctor_name='Петров П.П',
                doctor_specialty='Хирург',
                diagnosis='Перелом руки',
                prescription='Гипсовая повязка, обезболивающие',
                recommendations='Покой, возвышенное положение конечности'
            ),
        ]
        for d in discharges:
            db.session.add(d)
        db.session.commit()

# ============ МАРШРУТЫ ============

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/patient_register', methods=['GET', 'POST'])
def patient_register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        full_name = request.form.get('full_name')
        phone = request.form.get('phone')
        
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            return jsonify({'success': False, 'message': 'Пользователь уже существует'}), 400
        
        new_user = User(
            username=username,
            password=password,
            full_name=full_name,
            phone=phone
        )
        db.session.add(new_user)
        db.session.commit()
        
        session['user_id'] = new_user.id
        session['username'] = new_user.username
        return jsonify({'success': True, 'message': 'Регистрация успешна!'})
    
    return render_template('patient_register.html')

@app.route('/autorization', methods=['GET', 'POST'])
def autorization():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username, password=password).first()
        if user:
            session['user_id'] = user.id
            session['username'] = user.username
            return jsonify({'success': True, 'message': 'Вход выполнен!'})
        else:
            return jsonify({'success': False, 'message': 'Неверный логин или пароль'}), 401
    
    return render_template('autorization.html')

@app.route('/patient_account')
def patient_account():
    if 'user_id' not in session:
        return redirect(url_for('autorization'))
    
    user = User.query.get(session['user_id'])
    return render_template('patient_account.html', user=user)

@app.route('/patient_record', methods=['GET', 'POST'])
def patient_record():
    if 'user_id' not in session:
        return redirect(url_for('autorization'))
    
    if request.method == 'POST':
        try:
            appointment = Appointment(
                patient_name=request.form.get('patient_name'),
                phone=request.form.get('phone'),
                date=request.form.get('date'),
                time=request.form.get('time'),
                doctor=request.form.get('doctor'),
                user_id=session['user_id']
            )
            db.session.add(appointment)
            db.session.commit()
            return jsonify({'success': True, 'message': 'Запись создана!'})
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 400
    
    doctors = Doctor.query.all()
    return render_template('patient_record.html', doctors=doctors)

@app.route('/patient_show')
def patient_show():
    if 'user_id' not in session:
        return redirect(url_for('autorization'))
    
    discharges = Discharge.query.filter_by(user_id=session['user_id']).all()
    return render_template('patient_show.html', discharges=discharges)

@app.route('/patient_discharge/<int:id>')
def patient_discharge(id):
    if 'user_id' not in session:
        return redirect(url_for('autorization'))
    
    discharge = Discharge.query.get_or_404(id)
    if discharge.user_id != session['user_id']:
        return redirect(url_for('patient_show'))
    
    return render_template('patient_discharge.html', discharge=discharge)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# ============ API ДЛЯ АДМИНА ============

@app.route('/admin')
def admin():
    appointments = Appointment.query.order_by(Appointment.created_at.desc()).all()
    users = User.query.all()
    return render_template('admin.html', appointments=appointments, users=users)

@app.route('/api/appointments', methods=['GET'])
def get_appointments():
    appointments = Appointment.query.order_by(Appointment.created_at.desc()).all()
    return jsonify([{
        'id': a.id,
        'patient_name': a.patient_name,
        'phone': a.phone,
        'doctor': a.doctor,
        'date': a.date,
        'time': a.time,
        'created_at': a.created_at.strftime('%Y-%m-%d %H:%M')
    } for a in appointments])

@app.route('/api/appointments/<int:id>', methods=['DELETE'])
def delete_appointment(id):
    appointment = Appointment.query.get_or_404(id)
    db.session.delete(appointment)
    db.session.commit()
    return jsonify({'success': True})

# ============ ЗАПУСК ============

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
