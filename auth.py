from flask import Blueprint, request, jsonify, session, render_template, redirect
from werkzeug.security import generate_password_hash, check_password_hash

from models import db, User

auth_bp = Blueprint('auth', __name__)


# ---------- shared helpers (used by both the API and the pages) ----------

def create_user(username, password):
    """Save a new user with a hashed password.
    Returns (user, error_message, status_code). error_message is None if it worked."""
    if not username or not password:
        return None, 'Username and password are both required.', 400
    if len(username) > 50:                     # the users table allows 50 characters
        return None, 'Username must be 50 characters or fewer.', 400
    if User.query.filter_by(username=username).first():
        return None, 'That username is already taken.', 409

    user = User(username=username,
                password_hash=generate_password_hash(password))   # salted scrypt hash
    db.session.add(user)
    db.session.commit()
    return user, None, 201


def check_login(username, password):
    """Return the user if the username exists and the password matches its hash, else None."""
    user = User.query.filter_by(username=username).first()
    if user and check_password_hash(user.password_hash, password):
        return user
    return None


def log_in(user):
    """Start a fresh session for this user."""
    session.clear()                 # drop anything from before (stops session fixation)
    session['user_id'] = user.id    # the key the rest of the app checks


def read_json_fields():
    """Read username and password from a JSON body. Missing values come back as ''."""
    data = request.get_json(silent=True) or {}
    username = str(data.get('username') or '').strip()
    password = str(data.get('password') or '')
    return username, password


# ---------- JSON API routes (Postman) ----------

@auth_bp.route('/api/register', methods=['POST'])
def api_register():
    username, password = read_json_fields()
    user, error, status = create_user(username, password)
    if error:
        return jsonify({'error': error}), status                       # 400 or 409
    return jsonify({'id': user.id, 'username': user.username}), 201    # 201 Created


@auth_bp.route('/api/login', methods=['POST'])
def api_login():
    username, password = read_json_fields()
    if not username or not password:
        return jsonify({'error': 'Username and password are both required.'}), 400
    user = check_login(username, password)
    if user is None:
        # same message for a wrong name or a wrong password, so attackers can't tell which
        return jsonify({'error': 'Wrong username or password.'}), 401
    log_in(user)
    return jsonify({'message': 'Logged in.', 'id': user.id, 'username': user.username}), 200


@auth_bp.route('/api/logout', methods=['POST'])
def api_logout():
    session.pop('user_id', None)
    return jsonify({'message': 'Logged out.'}), 200


# ---------- web page routes (browser) ----------

@auth_bp.route('/register', methods=['GET', 'POST'])
def register_page():
    if request.method == 'GET':
        return render_template('register.html')

    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')
    user, error, status = create_user(username, password)
    if error:
        return render_template('register.html', error=error), status
    return redirect('/login')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login_page():
    if request.method == 'GET':
        return render_template('login.html')

    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')
    user = check_login(username, password)
    if user is None:
        return render_template('login.html', error='Wrong username or password.'), 401
    log_in(user)
    return redirect('/collection')


@auth_bp.route('/logout')
def logout_page():
    session.pop('user_id', None)
    return redirect('/login')