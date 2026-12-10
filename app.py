import os
from flask import Flask, jsonify, render_template, request, redirect
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix
from models import db
from cards import cards_bp
from holdings import holdings_bp

app = Flask(__name__)

#secret key and db address come from environment variable in cloud so no passwords are in code, defaults only in local runs
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL','sqlite:///pokefolio.db')
#checks database connection is active before using it
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {'pool_pre_ping': True}

# cloud run handles https before the request reaches flask, so trust its X-Forwarded-Proto header
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1)

# only on where FORCE_HTTPS=true is set (cloud run), not on kubernetes or locally
if os.environ.get('FORCE_HTTPS') == 'true':
    # login cookie is only sent over https and can't be read by javascript
    app.config['SESSION_COOKIE_SECURE'] = True
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

    # send any http request to the https version
    @app.before_request
    def redirect_to_https():
        if not request.is_secure:
            return redirect(request.url.replace('http://', 'https://', 1), code=301)
#connect flask-SQAlchemy to app
db.init_app(app)

#plug in routes from auth.py and card.py
from auth import auth_bp
app.register_blueprint(auth_bp)
app.register_blueprint(cards_bp)
app.register_blueprint(holdings_bp)
#createse tables if they don't exist yet.
if os.environ.get('CREATE_TABLES_ON_START', 'true') == 'true':
    with app.app_context():
        db.create_all()

@app.route('/')
def home():
        return render_template('index.html')

@app.route('/api/status')
def status():
    return jsonify({'status': 'ok'}), 200

# api routes send back json errors instead of flasks html error page
# HTTPException covers all the normal errors like 404 and 405
@app.errorhandler(HTTPException)
def http_error(e):
    if request.path.startswith('/api/'):
        return jsonify({'error': e.description}), e.code
    return e


# anything else that goes wrong, undo any half done database change
@app.errorhandler(Exception)
def server_error(e):
    db.session.rollback()
    app.logger.exception('unexpected error')
    if request.path.startswith('/api/'):
        return jsonify({'error': 'something went wrong on the server'}), 500
    return 'Something went wrong on our side.', 500

    
if __name__ =='__main__':

    port=int(os.environ.get('PORT', 8080))
    # debug mode stays off on Cloud Run (K_SERVICE) and on Kubernetes (KUBERNETES_SERVICE_HOST)
    on_cloud_run = os.environ.get('K_SERVICE') is not None or os.environ.get('KUBERNETES_SERVICE_HOST') is not None
    app.run(host='0.0.0.0', port=port, debug= not on_cloud_run)