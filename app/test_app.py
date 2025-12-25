import pytest
from app import create_app, db
from app.model.driver import DriverRepo, Driver
from app.model.order import OrderRepo, Order
from datetime import datetime, timedelta, timezone
from sqlalchemy import text
import warnings

# Игнорируем предупреждения о deprecated datetime.utcnow()
warnings.filterwarnings("ignore", category=DeprecationWarning, message="datetime.datetime.utcnow() is deprecated")


@pytest.fixture
def app():
    app = create_app('testing')
    app.config['TESTING'] = True
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def runner(app):
    return app.test_cli_runner()


@pytest.fixture
def driver_repo(app):
    with app.app_context():
        return DriverRepo()


@pytest.fixture
def order_repo(app):
    with app.app_context():
        return OrderRepo()


@pytest.fixture
def test_driver(app, driver_repo):
    with app.app_context():
        driver = driver_repo.add('testdriver', 'password123', 'driver', 'Тестовый водитель', 'Toyota Camry', 'A123BC',
                                 '79001234567', 'offline')
        db.session.commit()
        return driver


@pytest.fixture
def admin_driver(app, driver_repo):
    with app.app_context():
        # Сначала проверяем, нет ли уже администратора
        existing_admin = driver_repo.get_by_username('admin')
        if existing_admin:
            return existing_admin

        admin = driver_repo.add('admin', 'adminpass', 'admin', 'Администратор', 'System', 'ADMIN', '79000000000',
                                'offline')
        db.session.commit()
        return admin


@pytest.fixture
def dispatcher_driver(app, driver_repo):
    with app.app_context():
        dispatcher = driver_repo.add('dispatcher', 'dispatcherpass', 'dispatcher', 'Диспетчер', 'Office', 'DISP',
                                     '79001112233', 'offline')
        db.session.commit()
        return dispatcher


@pytest.fixture
def login_driver(client, test_driver):
    with client.application.app_context():
        response = client.post('/auth/login', data={
            'username': 'testdriver',
            'password': 'password123'
        }, follow_redirects=True)
        assert response.status_code == 200
        return test_driver


@pytest.fixture
def login_admin(client, admin_driver):
    with client.application.app_context():
        response = client.post('/auth/login', data={
            'username': 'admin',
            'password': 'adminpass'
        }, follow_redirects=True)
        assert response.status_code == 200
        return admin_driver


@pytest.fixture
def login_dispatcher(client, dispatcher_driver):
    with client.application.app_context():
        response = client.post('/auth/login', data={
            'username': 'dispatcher',
            'password': 'dispatcherpass'
        }, follow_redirects=True)
        assert response.status_code == 200
        return dispatcher_driver


def test_home_page(client):
    response = client.get('/')
    assert response.status_code == 200
    # Проверяем новый заголовок главной страницы
    assert 'TaxiService • Быстрые и надежные перевозки'.encode('utf-8') in response.data
    assert 'Быстрые и надежные перевозки'.encode('utf-8') in response.data


def test_login_required_for_orders(client):
    response = client.get('/orders/')
    assert response.status_code == 302  # Redirect to login


def test_order_crud_operations(client, login_admin, order_repo, driver_repo, app):
    with app.app_context():
        # CREATE - Создание заказа
        response = client.post('/orders/', data={
            'pickup_location': 'ул. Ленина, 10',
            'destination': 'ул. Пушкина, 15',
            'passenger_name': 'Иван Петров',
            'phone': '+79001234567',
            'status': 'waiting',
            'price': '500.00'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'Заказ успешно создан!'.encode('utf-8') in response.data

        # READ - Проверка созданного заказа
        order_list = order_repo.all()
        assert len(order_list) == 1
        assert order_list[0].passenger_name == 'Иван Петров'
        assert order_list[0].status == 'waiting'
        assert order_list[0].price == 500.0

        # UPDATE - Обновление заказа
        order_id = order_list[0].id
        response = client.post('/orders/update', data={
            'id': order_id,
            'new_pickup_location': 'ул. Ленина, 15',
            'new_destination': 'ул. Пушкина, 20',
            'new_passenger_name': 'Петр Иванов',
            'new_phone': '+79007654321',
            'new_status': 'in_progress',
            'new_price': '650.00'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'Заказ успешно обновлен!'.encode('utf-8') in response.data

        updated_order = order_repo.get_by_id(order_id)
        assert updated_order.passenger_name == 'Петр Иванов'
        assert updated_order.status == 'in_progress'
        assert updated_order.price == 650.0

        # DELETE - Удаление заказа
        response = client.post(f'/orders/delete/{order_id}', follow_redirects=True)
        assert response.status_code == 200
        assert 'Заказ успешно удален!'.encode('utf-8') in response.data

        deleted_order = order_repo.get_by_id(order_id)
        assert deleted_order is None


def test_driver_crud_operations(client, login_admin, driver_repo, app):
    with app.app_context():
        # CREATE - Создание водителя
        response = client.post('/drivers/', data={
            'username': 'newdriver',
            'password': 'driverpass123',
            'role': 'driver',
            'name': 'Новый Водитель',
            'car_model': 'Hyundai Solaris',
            'car_number': 'B456DE',
            'phone': '+79005556677',
            'status': 'available'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'Водитель успешно создан!'.encode('utf-8') in response.data

        # READ - Проверка созданного водителя
        drivers = driver_repo.all()
        usernames = [driver.username for driver in drivers]
        assert 'newdriver' in usernames

        # UPDATE - Обновление водителя
        new_driver = driver_repo.get_by_username('newdriver')
        response = client.post('/drivers/update', data={
            'id': new_driver.id,
            'new_username': 'updateddriver',
            'new_password': 'newdriverpass123',
            'new_role': 'driver',
            'new_name': 'Обновленный Водитель',
            'new_car_model': 'Kia Rio',
            'new_car_number': 'C789FG',
            'new_phone': '+79004443322',
            'new_status': 'busy'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'Водитель успешно обновлен!'.encode('utf-8') in response.data

        updated_driver = driver_repo.get_by_id(new_driver.id)
        assert updated_driver.username == 'updateddriver'
        assert updated_driver.name == 'Обновленный Водитель'
        assert updated_driver.car_model == 'Kia Rio'
        assert updated_driver.status == 'busy'
        assert updated_driver.check_password('newdriverpass123')

        # DELETE - Удаление водителя
        response = client.post(f'/drivers/delete/{updated_driver.id}', follow_redirects=True)
        assert response.status_code == 200
        assert 'Водитель успешно удален!'.encode('utf-8') in response.data

        deleted_driver = driver_repo.get_by_id(updated_driver.id)
        assert deleted_driver is None


def test_order_filtering(client, login_admin, order_repo, app):
    with app.app_context():
        # Добавляем несколько заказов
        order_repo.add('ул. Центральная, 5', 'ул. Северная, 10', 'Алексей Смирнов', '+79001112233', 'waiting', 400.0)
        order_repo.add('ул. Южная, 15', 'Аэропорт', 'Мария Козлова', '+79004445566', 'in_progress', 800.0)
        order_repo.add('ЖД Вокзал', 'ул. Восточная, 25', 'Сергей Иванов', '+79007778899', 'completed', 650.0)
        db.session.commit()

        # Фильтрация по статусу
        response = client.get('/orders/?status=waiting', follow_redirects=True)
        assert response.status_code == 200
        assert 'Алексей Смирнов'.encode('utf-8') in response.data
        assert 'Мария Козлова'.encode('utf-8') not in response.data
        assert 'Сергей Иванов'.encode('utf-8') not in response.data

        # Фильтрация по другому статусу
        response = client.get('/orders/?status=completed', follow_redirects=True)
        assert response.status_code == 200
        assert 'Сергей Иванов'.encode('utf-8') in response.data
        assert 'Алексей Смирнов'.encode('utf-8') not in response.data
        assert 'Мария Козлова'.encode('utf-8') not in response.data


def test_role_based_access(client, login_driver, app):
    with app.app_context():
        # Обычный водитель не может просматривать список всех водителей
        response = client.get('/drivers/', follow_redirects=True)
        assert response.status_code == 200
        assert 'У вас нет прав для просмотра водителей'.encode('utf-8') in response.data

        # Водитель не может удалять заказы
        response = client.post('/orders/delete/1', follow_redirects=True)
        assert response.status_code == 200
        assert 'У вас нет прав для удаления заказов'.encode('utf-8') in response.data

        # Водитель не может создавать водителей
        response = client.post('/drivers/', data={
            'username': 'unauthorized',
            'password': 'password123',
            'role': 'driver'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'У вас нет прав для создания водителей'.encode('utf-8') in response.data


def test_dispatcher_access(client, login_dispatcher, order_repo, app):
    with app.app_context():
        # Диспетчер может создавать заказы
        response = client.post('/orders/', data={
            'pickup_location': 'ул. Ленина, 10',
            'destination': 'ул. Пушкина, 15',
            'passenger_name': 'Иван Петров',
            'phone': '+79001234567',
            'status': 'waiting'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'Заказ успешно создан!'.encode('utf-8') in response.data

        # Проверяем, что заказ создан
        orders = order_repo.all()
        assert len(orders) == 1

        # Диспетчер может обновлять заказы
        order_id = orders[0].id
        response = client.post('/orders/update', data={
            'id': order_id,
            'new_status': 'in_progress',
            'new_passenger_name': 'Иван Иванов'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'Заказ успешно обновлен!'.encode('utf-8') in response.data

        updated_order = order_repo.get_by_id(order_id)
        assert updated_order.status == 'in_progress'
        assert updated_order.passenger_name == 'Иван Иванов'


def test_registration_and_login(client, app):
    with app.app_context():
        # Регистрация нового водителя
        response = client.post('/auth/register', data={
            'username': 'newtestdriver',
            'password': 'newdriverpass123',
            'name': 'Тестовый Водитель',
            'car_model': 'Volkswagen Polo',
            'car_number': 'X123YZ',
            'phone': '+79001112233'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'Регистрация прошла успешно!'.encode('utf-8') in response.data

        # Вход в систему
        response = client.post('/auth/login', data={
            'username': 'newtestdriver',
            'password': 'newdriverpass123'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'Вход выполнен успешно!'.encode('utf-8') in response.data
        assert 'Мои заказы'.encode('utf-8') in response.data

        # Выход из системы
        response = client.get('/auth/logout', follow_redirects=True)
        assert response.status_code == 200
        assert 'Вы успешно вышли из системы.'.encode('utf-8') in response.data
        assert 'Войти'.encode('utf-8') in response.data


def test_order_statistics(client, login_admin, order_repo, app):
    with app.app_context():
        # Добавляем заказы для статистики
        order_repo.add('ул. Первая', 'ул. Вторая', 'Клиент 1', '+79001112233', 'waiting', 400.0)
        order_repo.add('ул. Третья', 'ул. Четвертая', 'Клиент 2', '+79004445566', 'in_progress', 600.0)
        order_repo.add('ул. Пятая', 'ул. Шестая', 'Клиент 3', '+79007778899', 'completed', 800.0)
        order_repo.add('ул. Седьмая', 'ул. Восьмая', 'Клиент 4', '+79000001122', 'cancelled', 300.0)
        db.session.commit()

        response = client.get('/orders/')
        assert response.status_code == 200

        # Проверяем отображение статистики по статусам
        assert 'waiting'.encode('utf-8') in response.data
        assert 'in_progress'.encode('utf-8') in response.data
        assert 'completed'.encode('utf-8') in response.data
        assert 'cancelled'.encode('utf-8') in response.data


def test_driver_statistics(client, login_admin, driver_repo, app):
    with app.app_context():
        # Создаем новых водителей для статистики
        driver_repo.add('driver1', 'pass1', 'driver', 'Водитель 1', 'Toyota', 'A111AA', '+79001111111', 'available')
        driver_repo.add('driver2', 'pass2', 'driver', 'Водитель 2', 'Honda', 'B222BB', '+79002222222', 'busy')
        driver_repo.add('dispatcher1', 'pass3', 'dispatcher', 'Диспетчер 1', 'Office', 'DISP1', '+79003333333',
                        'offline')
        db.session.commit()

        response = client.get('/drivers/')
        assert response.status_code == 200

        # Проверяем отображение статистики по ролям и статусам
        assert 'driver'.encode('utf-8') in response.data
        assert 'dispatcher'.encode('utf-8') in response.data
        assert 'available'.encode('utf-8') in response.data
        assert 'busy'.encode('utf-8') in response.data
        assert 'offline'.encode('utf-8') in response.data


def test_order_assignment(client, login_admin, order_repo, driver_repo, app):
    with app.app_context():
        # Создаем водителя и заказ
        driver = driver_repo.add('available_driver', 'pass123', 'driver', 'Свободный Водитель', 'Kia', 'D777EE',
                                 '+79009998877', 'available')
        order = order_repo.add('ул. Стартовая', 'ул. Финишная', 'Клиент X', '+79001239876', 'waiting', 750.0)
        db.session.commit()

        # Назначаем водителя на заказ
        response = client.post('/orders/update', data={
            'id': order.id,
            'new_driver_id': driver.id,
            'new_status': 'in_progress'
        }, follow_redirects=True)

        assert response.status_code == 200
        assert 'Заказ успешно обновлен!'.encode('utf-8') in response.data

        updated_order = order_repo.get_by_id(order.id)
        assert updated_order.driver_id == driver.id
        assert updated_order.status == 'in_progress'
        assert updated_order.driver.name == 'Свободный Водитель'


def test_order_completion(client, login_admin, order_repo, app):
    with app.app_context():
        # Создаем заказ в процессе выполнения
        order = order_repo.add('ул. Начальная', 'ул. Конечная', 'Клиент Y', '+79004567890', 'in_progress', 900.0)
        db.session.commit()

        # Завершаем заказ
        response = client.post('/orders/update', data={
            'id': order.id,
            'new_status': 'completed'
        }, follow_redirects=True)

        assert response.status_code == 200
        assert 'Заказ успешно обновлен!'.encode('utf-8') in response.data

        completed_order = order_repo.get_by_id(order.id)
        assert completed_order.status == 'completed'
        assert completed_order.completed_at is not None
        # Проверяем, что время завершения установлено в пределах последних 2 минут
        # Используем timezone-aware объекты для сравнения
        now = datetime.now(timezone.utc)
        time_diff = now - completed_order.completed_at.replace(tzinfo=timezone.utc)
        assert time_diff < timedelta(minutes=2)


def test_order_cancellation(client, login_admin, order_repo, app):
    with app.app_context():
        # Создаем заказ
        order = order_repo.add('ул. Отменная', 'ул. Отмененная', 'Клиент Z', '+79001112222', 'waiting', 500.0)
        db.session.commit()

        # Отменяем заказ
        response = client.post('/orders/update', data={
            'id': order.id,
            'new_status': 'cancelled'
        }, follow_redirects=True)

        assert response.status_code == 200
        assert 'Заказ успешно обновлен!'.encode('utf-8') in response.data

        cancelled_order = order_repo.get_by_id(order.id)
        assert cancelled_order.status == 'cancelled'


def test_driver_validation(client, login_admin, app):
    with app.app_context():
        # Тестирование валидации обязательных полей при создании водителя
        response = client.post('/drivers/', data={
            'username': '',
            'password': '',
            'name': ''
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'Водитель успешно создан!'.encode('utf-8') not in response.data
        assert 'обязательны для заполнения'.encode('utf-8') in response.data

        # Тестирование валидации уникальности имени пользователя
        client.post('/drivers/', data={
            'username': 'unique_driver',
            'password': 'password123',
            'name': 'Уникальный Водитель'
        }, follow_redirects=True)

        response = client.post('/drivers/', data={
            'username': 'unique_driver',  # то же имя пользователя
            'password': 'anotherpass',
            'name': 'Другой Водитель'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'Водитель успешно создан!'.encode('utf-8') not in response.data
        assert 'уже существует'.encode('utf-8') in response.data


def test_order_validation(client, login_admin, app):
    with app.app_context():
        # Тестирование валидации обязательных полей при создании заказа
        response = client.post('/orders/', data={
            'pickup_location': '',
            'destination': '',
            'passenger_name': '',
            'phone': ''
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'Заказ успешно создан!'.encode('utf-8') not in response.data
        assert 'обязательны для заполнения'.encode('utf-8') in response.data

        # Тестирование преобразования цены
        response = client.post('/orders/', data={
            'pickup_location': 'ул. Тестовая, 1',
            'destination': 'ул. Тестовая, 2',
            'passenger_name': 'Тест Клиент',
            'phone': '+79000000000',
            'price': 'неправильная_цена'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'Заказ успешно создан!'.encode('utf-8') not in response.data
        assert 'Ошибка при создании заказа'.encode('utf-8') in response.data


def test_password_hashing(app, driver_repo):
    with app.app_context():
        # Тестирование хеширования пароля
        driver = driver_repo.add('testhash', 'securepassword123', 'driver', 'Тест Хеш', '', '', '')
        db.session.commit()
        assert driver.password_hash != 'securepassword123'
        assert driver.check_password('securepassword123')
        assert not driver.check_password('wrongpassword')


def test_driver_status_transitions(client, login_admin, driver_repo, app):
    with app.app_context():
        # Создаем водителя
        driver = driver_repo.add('status_driver', 'pass123', 'driver', 'Водитель Статусов', 'Ford', 'T111TT',
                                 '+79005556677', 'offline')
        db.session.commit()

        # Получаем обновленный объект водителя
        driver = driver_repo.get_by_id(driver.id)

        # Изменяем статус с offline на available
        response = client.post('/drivers/update', data={
            'id': driver.id,
            'new_username': driver.username,  # Обязательное поле
            'new_name': driver.name,  # Обязательное поле
            'new_status': 'available'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'Водитель успешно обновлен!'.encode('utf-8') in response.data
        assert 'available'.encode('utf-8') in response.data

        # Получаем обновленного водителя
        updated_driver = driver_repo.get_by_id(driver.id)
        assert updated_driver.status == 'available'

        # Изменяем статус с available на busy
        response = client.post('/drivers/update', data={
            'id': driver.id,
            'new_username': driver.username,  # Обязательное поле
            'new_name': driver.name,  # Обязательное поле
            'new_status': 'busy'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'Водитель успешно обновлен!'.encode('utf-8') in response.data
        assert 'busy'.encode('utf-8') in response.data

        updated_driver = driver_repo.get_by_id(driver.id)
        assert updated_driver.status == 'busy'


def test_driver_login_status(client, app, driver_repo):
    with app.app_context():
        # Создаем водителя со статусом available
        driver = driver_repo.add('login_driver', 'loginpassword', 'driver', 'Водитель Входа', 'BMW', 'B555BB',
                                 '+79001237890', 'available')
        db.session.commit()

        # Водитель входит в систему
        response = client.post('/auth/login', data={
            'username': 'login_driver',
            'password': 'loginpassword'
        }, follow_redirects=True)

        assert response.status_code == 200
        assert 'Вход выполнен успешно!'.encode('utf-8') in response.data

        # Проверяем, что статус водителя автоматически обновился до available
        logged_driver = driver_repo.get_by_username('login_driver')
        assert logged_driver.status == 'available'


def test_active_orders_count(client, login_admin, order_repo, app):
    with app.app_context():
        # Создаем заказы с разными статусами
        order_repo.add('ул. 1', 'ул. 2', 'Клиент 1', '+79001111111', 'waiting', 300.0)
        order_repo.add('ул. 3', 'ул. 4', 'Клиент 2', '+79002222222', 'in_progress', 400.0)
        order_repo.add('ул. 5', 'ул. 6', 'Клиент 3', '+79003333333', 'completed', 500.0)
        order_repo.add('ул. 7', 'ул. 8', 'Клиент 4', '+79004444444', 'cancelled', 200.0)
        db.session.commit()

        # Получаем активные заказы
        response = client.get('/orders/')
        assert response.status_code == 200

        # Проверяем, что в шаблоне есть статистика по статусам
        assert 'waiting'.encode('utf-8') in response.data
        assert 'in_progress'.encode('utf-8') in response.data
        assert 'completed'.encode('utf-8') in response.data
        assert 'cancelled'.encode('utf-8') in response.data

        # Проверяем, что активные заказы (waiting + in_progress) отображаются в списке
        assert 'Клиент 1'.encode('utf-8') in response.data  # waiting
        assert 'Клиент 2'.encode('utf-8') in response.data  # in_progress
        assert 'Клиент 3'.encode('utf-8') in response.data  # completed
        assert 'Клиент 4'.encode('utf-8') in response.data  # cancelled


def test_dispatcher_restrictions(client, login_dispatcher, app):
    with app.app_context():
        # Диспетчер не может удалять водителей
        response = client.post('/drivers/delete/1', follow_redirects=True)
        assert response.status_code == 200
        assert 'У вас нет прав для удаления водителей'.encode('utf-8') in response.data

        # Диспетчер не может обновлять роль водителя до администратора
        response = client.post('/drivers/update', data={
            'id': 1,
            'new_role': 'admin',
            'new_username': 'admin',  # Обязательные поля
            'new_name': 'Admin'  # Обязательное поле
        }, follow_redirects=True)
        assert response.status_code == 200
        assert 'У вас нет прав для обновления водителей'.encode('utf-8') in response.data


def test_driver_count_by_status(client, login_admin, driver_repo, app):
    with app.app_context():
        # Очищаем существующих водителей, кроме администратора
        admin = driver_repo.get_by_username('admin')
        all_drivers = driver_repo.all()
        for driver in all_drivers:
            if driver.username != 'admin':
                driver_repo.delete(driver.id)
        db.session.commit()

        # Создаем водителей с разными статусами
        driver_repo.add('driver1', 'pass1', 'driver', 'Водитель 1', 'Toyota', 'A111AA', '+79001111111', 'available')
        driver_repo.add('driver2', 'pass2', 'driver', 'Водитель 2', 'Honda', 'B222BB', '+79002222222', 'busy')
        driver_repo.add('driver3', 'pass3', 'driver', 'Водитель 3', 'Ford', 'C333CC', '+79003333333', 'offline')
        db.session.commit()

        # Проверяем счетчики по статусам
        status_counts = driver_repo.count_by_status()
        status_dict = {status: count for status, count in status_counts}

        # Учитываем администратора, который по умолчанию имеет статус 'offline'
        assert status_dict.get('available', 0) == 1
        assert status_dict.get('busy', 0) == 1
        assert status_dict.get('offline', 0) == 2  # Администратор + новый водитель


def test_order_count_by_status(client, login_admin, order_repo, app):
    with app.app_context():
        # Создаем заказы с разными статусами
        order_repo.add('ул. 1', 'ул. 2', 'Клиент 1', '+79001111111', 'waiting', 300.0)
        order_repo.add('ул. 3', 'ул. 4', 'Клиент 2', '+79002222222', 'in_progress', 400.0)
        order_repo.add('ул. 5', 'ул. 6', 'Клиент 3', '+79003333333', 'completed', 500.0)
        order_repo.add('ул. 7', 'ул. 8', 'Клиент 4', '+79004444444', 'cancelled', 200.0)
        db.session.commit()

        # Проверяем счетчики по статусам
        status_counts = order_repo.count_by_status()
        status_dict = {status: count for status, count in status_counts}

        assert status_dict.get('waiting', 0) == 1
        assert status_dict.get('in_progress', 0) == 1
        assert status_dict.get('completed', 0) == 1
        assert status_dict.get('cancelled', 0) == 1