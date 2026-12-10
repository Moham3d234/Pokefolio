#cards.py is used by search page and holdings when car is added
import requests
import requests_cache
from flask import Blueprint, jsonify,  request, render_template

cards_bp = Blueprint('cards', __name__)

TCGDEX_URL = 'https://api.tcgdex.net/v2/en'


#saves TGCdex replies in sqlite file for 1 hour
requests_cache.install_cache('tcgdex_cache', backend='sqlite', expire_after=3600 )


class CardAPIError(Exception):
    pass

def get_image(card): 
    if card.get('image'): 
        return card['image'] + '/low.png'
    return None

def get_price(card):
   #cardmarket average price in euros, None if there is no price for it in TCGdex
   #or {} prevents crash when pricing is missing
    pricing = card.get('pricing') or {}
    cardmarket = pricing.get('cardmarket') or {}
    return cardmarket.get('avg')

def search_cards(name):
    try:
        response = requests.get(TCGDEX_URL + '/cards', params = {'name': name}, timeout=5)
    except requests.exceptions.RequestException:
        raise CardAPIError('could not conenct to TCGdex')
    if not response.ok:
        raise CardAPIError('TCGdex returned status ' + str(response.status_code))
    #only keeps first 30 results and the main fields we need
    cards = []
    for card in response.json()[:30]:
        cards.append(({'id' : card['id'], 'name': card['name'], 'number': card.get('localId'), 'image': get_image(card),}))
    return cards

def get_card(card_id): #one card with its set and price
    try:
        response = requests.get(TCGDEX_URL + '/cards/' + card_id, timeout=5)
    except requests.exceptions.RequestException:
        raise CardAPIError('could not connect to TCGdex')
    if response.status_code == 404:
        return None
    if not response.ok:
        raise CardAPIError('TCGdex returned status ' + str(response.status_code))

    card = response.json()
    return {'id' : card['id'], 'name': card['name'],'set': card['set']['name'], 'number': card.get('localId'), 'image': get_image(card), 'price': get_price(card),}                           


#GET routes which return jsonify(..) with a status code 
@cards_bp.route('/api/cards/search', methods=['GET'])
def api_search():
    name = request.args.get('name', '').strip()
    if name == '':
        return jsonify({'error': 'add a name to search, e.g. ?name=charizard'}), 400
    try:
        cards = search_cards(name)
    except CardAPIError as e:
        return jsonify({'error': str(e)}), 502
    return jsonify(cards), 200


@cards_bp.route('/api/cards/<card_id>', methods=['GET'])
def api_get_card(card_id):
    try:
        card = get_card(card_id)
    except CardAPIError as e:
        return jsonify({'error': str(e)}), 502
    
    if card is None:
        return jsonify({'error': 'card not found'}), 404
    return jsonify(card), 200


@cards_bp.route('/search')
def search_page():
    name = request.args.get('name', '').strip()
    cards = []
    error = None
    if name != '':
        try:
            cards = search_cards(name)
        except CardAPIError:
            error = "card search isn't working right now. Try again later."
    return render_template('search.html', name=name, cards=cards, error=error)