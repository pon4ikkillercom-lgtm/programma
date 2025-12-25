from app import db
from datetime import datetime


class Order(db.Model):
    __tablename__ = 'orders'
    id = db.Column(db.Integer, primary_key=True)
    pickup_location = db.Column(db.String(200), nullable=False)
    destination = db.Column(db.String(200), nullable=False)
    passenger_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), default='waiting')  # waiting, in_progress, completed, cancelled
    price = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    driver_id = db.Column(db.Integer, db.ForeignKey('drivers.id'))

    def __repr__(self):
        return f'<Order {self.id} from {self.pickup_location} to {self.destination}>'


class OrderRepo:
    def all(self):
        return db.session.query(Order).all()

    def add(self, pickup_location, destination, passenger_name, phone, status='waiting', price=None, driver_id=None):
        order = Order(
            pickup_location=pickup_location,
            destination=destination,
            passenger_name=passenger_name,
            phone=phone,
            status=status,
            price=price,
            driver_id=driver_id
        )
        db.session.add(order)
        db.session.commit()
        return order

    def delete(self, order_id):
        order = db.session.get(Order, order_id)
        if order:
            db.session.delete(order)
            db.session.commit()
        return order

    def update(self, order_id, pickup_location=None, destination=None, passenger_name=None, phone=None,
               status=None, price=None, driver_id=None, completed_at=None):
        order = db.session.get(Order, order_id)
        if not order:
            return None

        if pickup_location:
            order.pickup_location = pickup_location
        if destination:
            order.destination = destination
        if passenger_name:
            order.passenger_name = passenger_name
        if phone:
            order.phone = phone
        if status:
            order.status = status
            if status == 'completed' and completed_at is None:
                order.completed_at = datetime.utcnow()
        if price:
            order.price = price
        if driver_id:
            order.driver_id = driver_id
        if completed_at:
            order.completed_at = completed_at

        db.session.commit()
        return order

    def get_by_id(self, order_id):
        return db.session.get(Order, order_id)

    def filter_by(self, status=None, driver_id=None):
        query = db.session.query(Order)
        if status:
            query = query.filter_by(status=status)
        if driver_id:
            query = query.filter_by(driver_id=driver_id)
        return query.all()

    def count_by_status(self):
        from sqlalchemy import func
        return db.session.query(Order.status, func.count(Order.id)).group_by(Order.status).all()

    def get_active_orders(self):
        return db.session.query(Order).filter(Order.status.in_(['waiting', 'in_progress'])).all()