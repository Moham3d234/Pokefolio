# holdings.py - the users card collection
# add, view, edit and delete cards in your collection
# session['user_id'] gets set when you log in (auth.py)

from datetime import date
from flask import Blueprint, jsonify, request, session
from models import db, Holding
from cards import get_card, CardAPIError   # card lookup from tcgdex (cards.py)

holdings_bp = Blueprint('holdings', __name__)


def read_price(value):
    # turns what the user sent into a price, gives ValueError if its not a number
    price = float(value)
    if price < 0:
        raise ValueError('price can not be negative')
    return round(price, 2)


def read_date(value):
    # dates come in as YYYY-MM-DD, empty just means no date
    if value is None or value == '':
        return None
    return date.fromisoformat(value)


def find_holding(holding_id, user_id):
    # gives back (holding, None) if its the users card, or (None, error code) if not
    holding = db.session.get(Holding, holding_id)
    if holding is None:
        return None, 404
    if holding.user_id != user_id:
        return None, 403   # card exists but belongs to someone else
    return holding, None


# ---------- REST API ----------

# GET - list all my cards
@holdings_bp.route('/api/holdings', methods=['GET'])
def list_holdings():
    user_id = session.get('user_id')
    if user_id is None:
        return jsonify({'error': 'please log in'}), 401
    holdings = Holding.query.filter_by(user_id=user_id).all()
    return jsonify([h.to_dict() for h in holdings]), 200


# POST - add a card to my collection
@holdings_bp.route('/api/holdings', methods=['POST'])
def add_holding():
    user_id = session.get('user_id')
    if user_id is None:
        return jsonify({'error': 'please log in'}), 401

    data = request.get_json(silent=True) or {}
    if not data.get('card_id'):
        return jsonify({'error': 'card_id is required'}), 400
    try:
        buy_price = read_price(data.get('buy_price'))
        buy_date = read_date(data.get('buy_date'))
    except (TypeError, ValueError):
        return jsonify({'error': 'buy_price must be a number and buy_date must be YYYY-MM-DD'}), 400

    # look the card up on tcgdex so we get its name, set, picture and price
    try:
        card = get_card(str(data['card_id']))
    except CardAPIError as e:
        return jsonify({'error': str(e)}), 502   # tcgdex is down
    if card is None:
        return jsonify({'error': 'card not found'}), 404

    holding = Holding(user_id=user_id, card_id=card['id'], card_name=card['name'],
                      set_name=card['set'], image_url=card['image'], current_price=card['price'],
                      grade=str(data.get('grade') or ''), buy_price=buy_price, buy_date=buy_date)
    db.session.add(holding)
    db.session.commit()
    return jsonify(holding.to_dict()), 201


# GET - one of my cards
@holdings_bp.route('/api/holdings/<int:holding_id>', methods=['GET'])
def get_holding(holding_id):
    user_id = session.get('user_id')
    if user_id is None:
        return jsonify({'error': 'please log in'}), 401
    holding, error = find_holding(holding_id, user_id)
    if error == 404:
        return jsonify({'error': 'card not found'}), 404
    if error == 403:
        return jsonify({'error': 'this card is not in your collection'}), 403
    return jsonify(holding.to_dict()), 200


# PUT - update a card (only changes the fields that were sent)
@holdings_bp.route('/api/holdings/<int:holding_id>', methods=['PUT'])
def update_holding(holding_id):
    user_id = session.get('user_id')
    if user_id is None:
        return jsonify({'error': 'please log in'}), 401
    holding, error = find_holding(holding_id, user_id)
    if error == 404:
        return jsonify({'error': 'card not found'}), 404
    if error == 403:
        return jsonify({'error': 'this card is not in your collection'}), 403

    data = request.get_json(silent=True) or {}
    try:
        if 'buy_price' in data:
            holding.buy_price = read_price(data['buy_price'])
        if 'buy_date' in data:
            holding.buy_date = read_date(data['buy_date'])
    except (TypeError, ValueError):
        return jsonify({'error': 'buy_price must be a number and buy_date must be YYYY-MM-DD'}), 400
    if 'grade' in data:
        holding.grade = str(data['grade'] or '')

    db.session.commit()
    return jsonify(holding.to_dict()), 200


# DELETE - remove a card from my collection
@holdings_bp.route('/api/holdings/<int:holding_id>', methods=['DELETE'])
def delete_holding(holding_id):
    user_id = session.get('user_id')
    if user_id is None:
        return jsonify({'error': 'please log in'}), 401
    holding, error = find_holding(holding_id, user_id)
    if error == 404:
        return jsonify({'error': 'card not found'}), 404
    if error == 403:
        return jsonify({'error': 'this card is not in your collection'}), 403

    db.session.delete(holding)
    db.session.commit()
    return '', 204