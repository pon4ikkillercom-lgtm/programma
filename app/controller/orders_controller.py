from flask import Blueprint, request, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app.model.order import OrderRepo
from app.model.driver import DriverRepo
from datetime import datetime
from app import db

bp = Blueprint("orders", __name__, url_prefix="/orders")
order_repo = OrderRepo()
driver_repo = DriverRepo()


@bp.route("/")
@login_required
def list_orders():
    # Получаем параметры фильтрации из запроса
    filter_status = request.args.get('status')
    filter_driver = request.args.get('driver_id')

    # Фильтрация заказов
    orders = order_repo.filter_by(
        status=filter_status,
        driver_id=filter_driver
    )

    # Статистика по статусам
    status_counts = order_repo.count_by_status()

    # Все возможные статусы и водители для фильтров
    all_statuses = ['waiting', 'in_progress', 'completed', 'cancelled']
    all_drivers = driver_repo.all()

    return render_template("orders/list.html",
                           orders=orders,
                           status_counts=status_counts,
                           all_statuses=all_statuses,
                           all_drivers=all_drivers)


@bp.route("/", methods=["POST"])
@login_required
def create_order():
    if current_user.role not in ['admin', 'dispatcher']:
        flash("У вас нет прав для создания заказов", "error")
        return redirect(url_for('orders.list_orders'))

    # Валидация обязательных полей
    pickup_location = request.form.get("pickup_location", "").strip()
    destination = request.form.get("destination", "").strip()
    passenger_name = request.form.get("passenger_name", "").strip()
    phone = request.form.get("phone", "").strip()

    if not pickup_location or not destination or not passenger_name or not phone:
        flash("Все поля обязательны для заполнения", "error")
        return redirect(url_for('orders.list_orders'))

    try:
        status = request.form.get("status", "waiting")
        price = request.form.get("price")
        driver_id = request.form.get("driver_id") or None

        if price:
            price = float(price)

        order_repo.add(
            pickup_location=pickup_location,
            destination=destination,
            passenger_name=passenger_name,
            phone=phone,
            status=status,
            price=price,
            driver_id=driver_id
        )
        flash("Заказ успешно создан!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Ошибка при создании заказа: {str(e)}", "error")

    return redirect(url_for('orders.list_orders'))


@bp.route("/delete/<int:order_id>", methods=["POST"])
@login_required
def delete_order(order_id):
    if current_user.role != 'admin':
        flash("У вас нет прав для удаления заказов", "error")
        return redirect(url_for('orders.list_orders'))

    order = order_repo.get_by_id(order_id)
    if not order:
        flash("Заказ не найден", "error")
        return redirect(url_for('orders.list_orders'))

    order_repo.delete(order_id)
    flash("Заказ успешно удален!", "success")
    return redirect(url_for('orders.list_orders'))


@bp.route("/update", methods=["POST"])
@login_required
def update_order():
    if current_user.role not in ['admin', 'dispatcher']:
        flash("У вас нет прав для обновления заказов", "error")
        return redirect(url_for('orders.list_orders'))

    try:
        order_id = request.form.get('id')
        pickup_location = request.form.get('new_pickup_location')
        destination = request.form.get('new_destination')
        passenger_name = request.form.get('new_passenger_name')
        phone = request.form.get('new_phone')
        status = request.form.get('new_status')
        price = request.form.get('new_price')
        driver_id = request.form.get('new_driver_id') or None
        completed_at = request.form.get('new_completed_at')

        if price:
            price = float(price)

        if completed_at:
            completed_at = datetime.strptime(completed_at, '%Y-%m-%d %H:%M')

        order_repo.update(
            order_id=order_id,
            pickup_location=pickup_location,
            destination=destination,
            passenger_name=passenger_name,
            phone=phone,
            status=status,
            price=price,
            driver_id=driver_id,
            completed_at=completed_at
        )
        flash("Заказ успешно обновлен!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Ошибка при обновлении заказа: {str(e)}", "error")

    return redirect(url_for('orders.list_orders'))