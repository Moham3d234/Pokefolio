import os
from flask import Flask, jsonify, render_template
from models import db
from cards import cards_bp

app = Flask(__name__)


app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL','sqlite:///pokefolio.db')

db.init_app(app)

from auth import auth_bp
app.register_blueprint(auth_bp)
app.register_blueprint(cards_bp)

if os.environ.get('CREATE_TABLES_ON_START', 'true') == 'true':
    with app.app_context():
        db.create_all()

@app.route('/')
def home():
        return render_template('index.html')

@app.route('/api/status')
def status():
    return jsonify({'status': 'ok'}), 200
    
if __name__ =='__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)

