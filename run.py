from app import create_app, db
from app.model.driver import DriverRepo

app = create_app()

with app.app_context():
    db.create_all()
    repo = DriverRepo()
    if not repo.get_by_username('admin'):
        admin_driver = repo.add('admin', 'adminpass', 'admin')
        admin_driver.name = 'Администратор'
        admin_driver.car_model = 'System'
        admin_driver.car_number = 'ADMIN'
        db.session.commit()

if __name__ == "__main__":
    app.run(debug=True)