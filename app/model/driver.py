from app import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime


class Driver(db.Model, UserMixin):
    __tablename__ = 'drivers'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(100), nullable=False)  # Обязательное поле
    car_model = db.Column(db.String(100))
    car_number = db.Column(db.String(20))
    phone = db.Column(db.String(20))
    status = db.Column(db.String(20), default='offline')  # available, busy, offline
    role = db.Column(db.String(20), default='driver')  # admin, dispatcher, driver

    # Связь с заказами
    orders = db.relationship('Order', backref='driver', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<Driver {self.name} ({self.car_number}), role: {self.role}>'


class DriverRepo:
    def get_by_username(self, username):
        return db.session.query(Driver).filter_by(username=username).first()

    def get_by_id(self, driver_id):
        return db.session.get(Driver, driver_id)

    def add(self, username, password, role='driver', name='', car_model='', car_number='', phone='', status='offline'):
        if not username or not password:
            raise ValueError("Username and password are required")

        if self.get_by_username(username):
            raise ValueError("Username already exists")

        driver = Driver(
            username=username,
            role=role,
            name=name,
            car_model=car_model,
            car_number=car_number,
            phone=phone,
            status=status
        )
        driver.set_password(password)
        db.session.add(driver)
        db.session.commit()
        return driver

    def all(self):
        return db.session.query(Driver).all()

    def update(self, driver_id, username=None, password=None, role=None, name=None, car_model=None, car_number=None,
               phone=None, status=None):
        driver = db.session.get(Driver, driver_id)
        if not driver:
            return None

        if username:
            driver.username = username
        if password:
            driver.set_password(password)
        if role:
            driver.role = role
        if name:
            driver.name = name
        if car_model:
            driver.car_model = car_model
        if car_number:
            driver.car_number = car_number
        if phone:
            driver.phone = phone
        if status:
            driver.status = status

        db.session.commit()
        return driver

    def delete(self, driver_id):
        driver = db.session.get(Driver, driver_id)
        if driver:
            db.session.delete(driver)
            db.session.commit()
        return driver

    def count_by_role(self):
        from sqlalchemy import func
        return db.session.query(Driver.role, func.count(Driver.id)).group_by(Driver.role).all()

    def count_by_status(self):
        from sqlalchemy import func
        return db.session.query(Driver.status, func.count(Driver.id)).group_by(Driver.status).all()