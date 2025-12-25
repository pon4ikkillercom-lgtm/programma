from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user

bp = Blueprint("main", __name__)

@bp.route("/")
def index():
    return render_template("index.html", authenticated=current_user.is_authenticated)

@bp.route("/home")
@login_required
def home():
    return redirect(url_for('orders.list_orders'))