from flask import Blueprint, request, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app.model.driver import DriverRepo
from app import db

bp = Blueprint("drivers", __name__, url_prefix="/drivers")
repo = DriverRepo()


@bp.route("/")
@login_required
def list_drivers():
    if current_user.role not in ['admin', 'dispatcher']:
        flash("У вас нет прав для просмотра водителей", "error")
        return redirect(url_for('orders.list_orders'))

    drivers = repo.all()
    role_counts = repo.count_by_role()
    status_counts = repo.count_by_status()
    return render_template("drivers/list.html", drivers=drivers, role_counts=role_counts, status_counts=status_counts)


@bp.route("/", methods=["POST"])
@login_required
def create_driver():
    if current_user.role != 'admin':
        flash("У вас нет прав для создания водителей", "error")
        return redirect(url_for('drivers.list_drivers'))

    # Валидация обязательных полей
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()
    name = request.form.get("name", "").strip()

    if not username or not password or not name:
        flash("Логин, пароль и имя обязательны для заполнения", "error")
        return redirect(url_for('drivers.list_drivers'))

    if repo.get_by_username(username):
        flash("Имя пользователя уже существует", "error")
        return redirect(url_for('drivers.list_drivers'))

    try:
        role = request.form.get("role", "driver")
        car_model = request.form.get("car_model")
        car_number = request.form.get("car_number")
        phone = request.form.get("phone")
        status = request.form.get("status", "offline")

        repo.add(username, password, role, name, car_model, car_number, phone, status)
        flash("Водитель успешно создан!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Ошибка при создании водителя: {str(e)}", "error")

    return redirect(url_for('drivers.list_drivers'))


@bp.route("/update", methods=["POST"])
@login_required
def update_driver():
    if current_user.role != 'admin':
        flash("У вас нет прав для обновления водителей", "error")
        return redirect(url_for('drivers.list_drivers'))

    try:
        driver_id = request.form.get('id')
        username = request.form.get('new_username')
        password = request.form.get('new_password')
        role = request.form.get('new_role')
        name = request.form.get('new_name')
        car_model = request.form.get('new_car_model')
        car_number = request.form.get('new_car_number')
        phone = request.form.get('new_phone')
        status = request.form.get('new_status')

        # Валидация обязательных полей
        if not username:
            flash("Имя пользователя обязательно для заполнения", "error")
            return redirect(url_for('drivers.list_drivers'))

        repo.update(driver_id, username=username, password=password, role=role, name=name,
                    car_model=car_model, car_number=car_number, phone=phone, status=status)
        flash("Водитель успешно обновлен!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Ошибка при обновлении водителя: {str(e)}", "error")

    return redirect(url_for('drivers.list_drivers'))


@bp.route("/delete/<int:driver_id>", methods=["POST"])
@login_required
def delete_driver(driver_id):
    if current_user.role != 'admin':
        flash("У вас нет прав для удаления водителей", "error")
        return redirect(url_for('drivers.list_drivers'))

    driver = repo.get_by_id(driver_id)
    if not driver:
        flash("Водитель не найден", "error")
        return redirect(url_for('drivers.list_drivers'))

    if driver.username == 'admin':
        flash("Нельзя удалить основного администратора", "error")
        return redirect(url_for('drivers.list_drivers'))

    repo.delete(driver_id)
    flash("Водитель успешно удален!", "success")
    return redirect(url_for('drivers.list_drivers'))