from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class Perfume(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    size_ml = db.Column(db.Integer, nullable=False)
    oil_per_bottle = db.Column(db.Float, nullable=False)
    
    sticker_printed = db.Column(db.Integer, default=0)
    sticker_used = db.Column(db.Integer, default=0)
    bottles_purchased = db.Column(db.Integer, default=0)
    bottles_used = db.Column(db.Integer, default=0)
    oil_purchased_ml = db.Column(db.Float, default=0)
    oil_used_ml = db.Column(db.Float, default=0)
    
    min_sticker_alert = db.Column(db.Integer, default=5)
    min_oil_alert_ml = db.Column(db.Float, default=10)
    
    def sticker_remaining(self):
        return self.sticker_printed - self.sticker_used
    
    def bottles_remaining(self):
        return self.bottles_purchased - self.bottles_used
    
    def oil_remaining_ml(self):
        return self.oil_purchased_ml - self.oil_used_ml
    
    def can_make_bottles(self):
        max_by_sticker = self.sticker_remaining()
        max_by_oil = int(self.oil_remaining_ml() / self.oil_per_bottle)
        return min(max_by_sticker, max_by_oil)

def create_default_perfumes():
    defaults = [
        {"name": "Woody Oud", "size_ml": 6, "oil_per_bottle": 2},
        {"name": "Fresh Citrus", "size_ml": 6, "oil_per_bottle": 2},
        {"name": "Rose Gold", "size_ml": 6, "oil_per_bottle": 2},
        {"name": "Woody Oud", "size_ml": 15, "oil_per_bottle": 5},
        {"name": "Fresh Citrus", "size_ml": 15, "oil_per_bottle": 5},
        {"name": "Rose Gold", "size_ml": 15, "oil_per_bottle": 5},
        {"name": "Woody Oud", "size_ml": 30, "oil_per_bottle": 10},
        {"name": "Fresh Citrus", "size_ml": 30, "oil_per_bottle": 10},
        {"name": "Rose Gold", "size_ml": 30, "oil_per_bottle": 10},
    ]
    for data in defaults:
        exists = Perfume.query.filter_by(name=data['name'], size_ml=data['size_ml']).first()
        if not exists:
            p = Perfume(**data)
            db.session.add(p)
    db.session.commit()

@app.route('/')
def index():
    perfumes = Perfume.query.all()
    return render_template('index.html', perfumes=perfumes)

@app.route('/add_sticker', methods=['POST'])
def add_sticker():
    perfume_id = request.form.get('perfume_id')
    qty = int(request.form.get('qty', 0))
    perfume = Perfume.query.get(perfume_id)
    if perfume and qty > 0:
        perfume.sticker_printed += qty
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/use_sticker', methods=['POST'])
def use_sticker():
    perfume_id = request.form.get('perfume_id')
    qty = int(request.form.get('qty', 0))
    perfume = Perfume.query.get(perfume_id)
    if perfume and qty > 0:
        if perfume.sticker_remaining() >= qty:
            perfume.sticker_used += qty
            db.session.commit()
    return redirect(url_for('index'))

@app.route('/add_bottles', methods=['POST'])
def add_bottles():
    perfume_id = request.form.get('perfume_id')
    qty = int(request.form.get('qty', 0))
    perfume = Perfume.query.get(perfume_id)
    if perfume and qty > 0:
        perfume.bottles_purchased += qty
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/add_oil', methods=['POST'])
def add_oil():
    perfume_id = request.form.get('perfume_id')
    qty_ml = float(request.form.get('qty_ml', 0))
    perfume = Perfume.query.get(perfume_id)
    if perfume and qty_ml > 0:
        perfume.oil_purchased_ml += qty_ml
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/make_bottles', methods=['POST'])
def make_bottles():
    perfume_id = request.form.get('perfume_id')
    qty = int(request.form.get('qty', 0))
    perfume = Perfume.query.get(perfume_id)
    
    if perfume and qty > 0:
        max_possible = perfume.can_make_bottles()
        if qty <= max_possible:
            perfume.sticker_used += qty
            perfume.bottles_used += qty
            perfume.oil_used_ml += qty * perfume.oil_per_bottle
            db.session.commit()
    
    return redirect(url_for('index'))

@app.route('/api/dashboard')
def dashboard_api():
    perfumes = Perfume.query.all()
    data = []
    for p in perfumes:
        data.append({
            'name': p.name,
            'size': p.size_ml,
            'sticker_left': p.sticker_remaining(),
            'oil_left_ml': p.oil_remaining_ml(),
            'bottles_left': p.bottles_remaining(),
            'can_make': p.can_make_bottles(),
            'sticker_alert': p.sticker_remaining() < p.min_sticker_alert,
            'oil_alert': p.oil_remaining_ml() < p.min_oil_alert_ml,
        })
    return jsonify(data)

@app.route('/api/next_purchase')
def next_purchase():
    perfumes = Perfume.query.all()
    suggestions = []
    for p in perfumes:
        if p.sticker_remaining() < p.min_sticker_alert:
            suggestions.append(f"{p.size_ml}ml {p.name} স্টিকার কিনুন (বাকি {p.sticker_remaining()}টা)")
        if p.oil_remaining_ml() < p.min_oil_alert_ml:
            suggestions.append(f"{p.size_ml}ml {p.name} অয়েল কিনুন (বাকি {p.oil_remaining_ml()}ml)")
        if p.bottles_remaining() < 3:
            suggestions.append(f"{p.size_ml}ml {p.name} বোতল কিনুন (বাকি {p.bottles_remaining()}টা)")
    return jsonify(suggestions[:5])

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_default_perfumes()
    app.run(debug=True)
