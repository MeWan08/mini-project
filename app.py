from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///students.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Database Models
class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    roll_number = db.Column(db.String(20), unique=True, nullable=False)
    department = db.Column(db.String(50), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    cgpa = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Student {self.name}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'roll_number': self.roll_number,
            'department': self.department,
            'year': self.year,
            'cgpa': self.cgpa,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }

# Create tables
with app.app_context():
    db.create_all()

# Routes
@app.route('/')
def index():
    students = Student.query.order_by(Student.created_at.desc()).all()
    stats = {
        'total': Student.query.count(),
        'avg_cgpa': db.session.query(db.func.avg(Student.cgpa)).scalar() or 0,
        'departments': db.session.query(Student.department, db.func.count(Student.id)).group_by(Student.department).all()
    }
    return render_template('index.html', students=students, stats=stats)

@app.route('/add', methods=['GET', 'POST'])
def add_student():
    if request.method == 'POST':
        try:
            student = Student(
                name=request.form['name'],
                email=request.form['email'],
                roll_number=request.form['roll_number'],
                department=request.form['department'],
                year=int(request.form['year']),
                cgpa=float(request.form['cgpa'])
            )
            db.session.add(student)
            db.session.commit()
            flash('Student added successfully!', 'success')
            return redirect(url_for('index'))
        except Exception as e:
            flash(f'Error adding student: {str(e)}', 'error')
    return render_template('add_student.html')

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_student(id):
    student = Student.query.get_or_404(id)
    if request.method == 'POST':
        try:
            student.name = request.form['name']
            student.email = request.form['email']
            student.roll_number = request.form['roll_number']
            student.department = request.form['department']
            student.year = int(request.form['year'])
            student.cgpa = float(request.form['cgpa'])
            db.session.commit()
            flash('Student updated successfully!', 'success')
            return redirect(url_for('index'))
        except Exception as e:
            flash(f'Error updating student: {str(e)}', 'error')
    return render_template('edit_student.html', student=student)

@app.route('/delete/<int:id>')
def delete_student(id):
    student = Student.query.get_or_404(id)
    try:
        db.session.delete(student)
        db.session.commit()
        flash('Student deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting student: {str(e)}', 'error')
    return redirect(url_for('index'))

@app.route('/search')
def search():
    query = request.args.get('q', '')
    if query:
        students = Student.query.filter(
            db.or_(
                Student.name.ilike(f'%{query}%'),
                Student.email.ilike(f'%{query}%'),
                Student.roll_number.ilike(f'%{query}%'),
                Student.department.ilike(f'%{query}%')
            )
        ).all()
    else:
        students = []
    return render_template('search.html', students=students, query=query)

# API Endpoints
@app.route('/api/students', methods=['GET'])
def api_get_students():
    students = Student.query.all()
    return jsonify([s.to_dict() for s in students])

@app.route('/api/students/<int:id>', methods=['GET'])
def api_get_student(id):
    student = Student.query.get_or_404(id)
    return jsonify(student.to_dict())

@app.route('/api/stats', methods=['GET'])
def api_stats():
    stats = {
        'total_students': Student.query.count(),
        'average_cgpa': float(db.session.query(db.func.avg(Student.cgpa)).scalar() or 0),
        'departments': {}
    }
    dept_counts = db.session.query(Student.department, db.func.count(Student.id)).group_by(Student.department).all()
    for dept, count in dept_counts:
        stats['departments'][dept] = count
    return jsonify(stats)

@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'database': 'connected'
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=False)
