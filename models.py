from flask_sqlalchemy import SQLAlchemy

db= SQLAlchemy()

class User(db.Model): #each row = one account, passwords stored in hash
    __tablename__ = 'users'

    id= db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    
class Holding(db.Model):
    # each row is one card a user owns
    __tablename__ = 'holdings'

    id = db.Column(db.Integer, primary_key=True)
    # links the card to the user who owns it
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # card info we get from tcgdex
    card_id = db.Column(db.String(50), nullable=False)
    card_name = db.Column(db.String(100), nullable=False)
    set_name = db.Column(db.String(100))
    image_url = db.Column(db.String(255))

    # stuff the user types in
    grade = db.Column(db.String(20))
    buy_price = db.Column(db.Float, nullable=False)
    buy_date = db.Column(db.Date)

    # market price from tcgdex, can be empty if theres no price
    current_price = db.Column(db.Float)

    # only filled in once the card is sold
    sold_price = db.Column(db.Float)
    sold_date = db.Column(db.Date)

    # jsonify cant return a database row directly so turn it into a dict first
    def to_dict(self):
        return {
            'id': self.id,
            'card_id': self.card_id,
            'card_name': self.card_name,
            'set_name': self.set_name,
            'image_url': self.image_url,
            'grade': self.grade,
            'buy_price': self.buy_price,
            'buy_date': str(self.buy_date) if self.buy_date else None,
            'current_price': self.current_price,
            'sold_price': self.sold_price,
            'sold_date': str(self.sold_date) if self.sold_date else None,
        }