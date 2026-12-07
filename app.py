from flask import Flask, jsonify

app = Flask(__name__)

@app.route('/')
def home():
    return '<h1>Pokefolio</h1><p>Pokemon card portfolio tracker</p>'

@app.route('/api/status')
def status():
    return jsonify({'status': 'ok'}), 200
    
if __name__ =='__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)