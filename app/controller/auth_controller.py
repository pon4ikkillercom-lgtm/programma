from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_user, logout_user, login_required, current_user
from app.model.driver import DriverRepo, Driver

bp = Blueprint("auth", __name__, url_prefix="/auth")
repo = DriverRepo()


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('orders.list_orders'))

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        driver = repo.get_by_username(username)

        if driver and driver.check_password(password):
            login_user(driver)
            flash("Вход выполнен успешно!", "success")
            session['logged_in'] = True
            session['user'] = driver.username
            session['role'] = driver.role
            return redirect(url_for('orders.list_orders'))
        else:
            flash("Неверное имя пользователя или пароль", "error")

    return render_template("auth/login.html")


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    session.clear()
    flash("Вы успешно вышли из системы.", "info")
    return redirect(url_for('main.index'))


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        name = request.form.get("name")
        car_model = request.form.get("car_model")
        car_number = request.form.get("car_number")
        phone = request.form.get("phone")

        if not name or not username or not password:
            flash("Имя, логин и пароль обязательны для заполнения", "error")
            return redirect(url_for("auth.register"))

        if repo.get_by_username(username):
            flash("Имя пользователя уже существует", "error")
        else:
            try:
                repo.add(username, password, 'driver', name, car_model, car_number, phone, 'offline')
                flash("Регистрация прошла успешно! Пожалуйста, войдите в систему.", "success")
                return redirect(url_for("auth.login"))
            except Exception as e:
                flash(f"Ошибка при регистрации: {str(e)}", "error")

    return render_template("auth/register.html")