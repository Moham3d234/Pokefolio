# holdings.py - the users card collection
# add, view, edit, delete  and sell cards in your collection, and work out profit and loss
# session['user_id'] gets set when you log in (auth.py)

from datetime import date
from flask import Blueprint, jsonify, request, session, render_template, redirect, flash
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

def work_out_totals(holdings):
    # unrealised = profit on cards you still have, realised = profit on cards you sold
    totals = {'cards_owned': 0, 'cards_sold': 0, 'paid': 0, 'value_now': 0,
              'unrealised': 0, 'realised': 0, 'no_price': 0}
    for h in holdings:
        if h.sold_price is not None:
            totals['cards_sold'] += 1
            totals['realised'] += h.sold_price - h.buy_price
        else:
            totals['cards_owned'] += 1
            totals['paid'] += h.buy_price
            if h.current_price is None:
                totals['no_price'] += 1
            else:
                totals['value_now'] += h.current_price
                totals['unrealised'] += h.current_price - h.buy_price
    for key in ['paid', 'value_now', 'unrealised', 'realised']:
        totals[key] = round(totals[key], 2)
    return totals


def refresh_prices(user_id):
    # gets the latest price for every card the user still owns
    holdings = Holding.query.filter_by(user_id=user_id, sold_price=None).all()
    for h in holdings:
        card = get_card(h.card_id)
        if card is not None:
            h.current_price = card['price']
    db.session.commit()
    return len(holdings)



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
@holdings_bp.route('/api/holdings/<int:holding_id>/sell', methods=['POST'])
def sell_holding(holding_id):
    user_id = session.get('user_id')
    if user_id is None:
        return jsonify({'error': 'please log in'}), 401
    holding, error = find_holding(holding_id, user_id)
    if error == 404:
        return jsonify({'error': 'card not found'}), 404
    if error == 403:
        return jsonify({'error': 'this card is not in your collection'}), 403
    if holding.sold_price is not None:
        return jsonify({'error': 'this card is already sold'}), 409

    data = request.get_json(silent=True) or {}
    try:
        holding.sold_price = read_price(data.get('sold_price'))
        holding.sold_date = read_date(data.get('sold_date')) or date.today()
    except (TypeError, ValueError):
        return jsonify({'error': 'sold_price must be a number and sold_date must be YYYY-MM-DD'}), 400

    db.session.commit()
    return jsonify(holding.to_dict()), 200


@holdings_bp.route('/api/holdings/refresh-prices', methods=['POST'])
def api_refresh_prices():
    user_id = session.get('user_id')
    if user_id is None:
        return jsonify({'error': 'please log in'}), 401
    try:
        count = refresh_prices(user_id)
    except CardAPIError as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 502
    return jsonify({'updated': count}), 200


@holdings_bp.route('/api/portfolio', methods=['GET'])
def portfolio():
    user_id = session.get('user_id')
    if user_id is None:
        return jsonify({'error': 'please log in'}), 401
    holdings = Holding.query.filter_by(user_id=user_id).all()
    return jsonify(work_out_totals(holdings)), 200



# ---------- web pages ----------

@holdings_bp.route('/collection')
def collection_page():
    user_id = session.get('user_id')
    if user_id is None:
        return redirect('/login')
    holdings = Holding.query.filter_by(user_id=user_id).all()
    return render_template('collection.html', holdings=holdings, totals=work_out_totals(holdings))


@holdings_bp.route('/collection/add/<card_id>', methods=['GET', 'POST'])
def add_page(card_id):
    user_id = session.get('user_id')
    if user_id is None:
        return redirect('/login')
    try:
        card = get_card(card_id)
    except CardAPIError:
        flash('Could not reach the card API, try again in a minute.')
        return redirect('/search')
    if card is None:
        return 'Card not found', 404

    if request.method == 'POST':
        try:
            buy_price = read_price(request.form['buy_price'])
            buy_date = read_date(request.form.get('buy_date'))
        except (KeyError, ValueError):
            flash('Enter a valid price and date.')
            return render_template('add_card.html', card=card), 400
        holding = Holding(user_id=user_id, card_id=card['id'], card_name=card['name'],
                          set_name=card['set'], image_url=card['image'], current_price=card['price'],
                          grade=request.form.get('grade'), buy_price=buy_price, buy_date=buy_date)
        db.session.add(holding)
        db.session.commit()
        flash('Added ' + card['name'] + ' to your collection.')
        return redirect('/collection')


        

    return render_template('add_card.html', card=card)

    

@holdings_bp.route('/collection/<int:holding_id>/edit', methods=['GET', 'POST'])
def edit_page(holding_id):
    user_id = session.get('user_id')
    if user_id is None:
        return redirect('/login')
    holding, error = find_holding(holding_id, user_id)
    if error:
        return 'Card not found in your collection', error

    if request.method == 'POST':
        try:
            holding.buy_price = read_price(request.form['buy_price'])
            holding.buy_date = read_date(request.form.get('buy_date'))
        except (KeyError, ValueError):
            flash('Enter a valid price and date.')
            return render_template('edit_card.html', holding=holding), 400
        holding.grade = request.form.get('grade')
        db.session.commit()
        flash('Card updated.')
        return redirect('/collection')

    return render_template('edit_card.html', holding=holding)


@holdings_bp.route('/collection/<int:holding_id>/delete', methods=['POST'])
def delete_page(holding_id):
    user_id = session.get('user_id')
    if user_id is None:
        return redirect('/login')
    holding, error = find_holding(holding_id, user_id)
    if error:
        return 'Card not found in your collection', error
    db.session.delete(holding)
    db.session.commit()
    flash('Card removed.')
    return redirect('/collection')
@holdings_bp.route('/collection/<int:holding_id>/sell', methods=['POST'])
def sell_page(holding_id):
    user_id = session.get('user_id')
    if user_id is None:
        return redirect('/login')
    holding, error = find_holding(holding_id, user_id)
    if error:
        return 'Card not found in your collection', error
    if holding.sold_price is not None:
        flash('That card is already sold.')
        return redirect('/collection')
    try:
        holding.sold_price = read_price(request.form['sold_price'])
    except (KeyError, ValueError):
        flash('Enter a valid sell price.')
        return redirect('/collection')
    holding.sold_date = date.today()
    db.session.commit()
    flash('Marked ' + holding.card_name + ' as sold.')
    return redirect('/collection')


@holdings_bp.route('/collection/refresh', methods=['POST'])
def refresh_page():
    user_id = session.get('user_id')
    if user_id is None:
        return redirect('/login')
    try:
        count = refresh_prices(user_id)
        flash('Updated prices for ' + str(count) + ' cards.')
    except CardAPIError:
        db.session.rollback()
        flash('Could not reach the card API, prices not updated.')
    return redirect('/collection')