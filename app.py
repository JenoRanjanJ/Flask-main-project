from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, abort 
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

app = Flask(__name__, static_folder="static", template_folder="templates")
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///ecommerce.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

# ---------------- Models ---------------- #

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(120), unique=True, nullable=False)
    email = db.Column(db.String(200))
    password_hash = db.Column(db.String(200))
    is_admin = db.Column(db.Boolean, default=False)
    cart_items = db.relationship("CartItem", back_populates="user", cascade="all, delete-orphan")
    orders = db.relationship("Order", back_populates="user", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(250), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    image_url = db.Column(db.String(500))
    stock = db.Column(db.Integer, default=0)
    cart_items = db.relationship("CartItem", back_populates="product")


class CartItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"))
    quantity = db.Column(db.Integer, default=1)
    user = db.relationship("User", back_populates="cart_items")
    product = db.relationship("Product", back_populates="cart_items")


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    total = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    items = db.relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    user = db.relationship("User", back_populates="orders")


class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"))
    product_id = db.Column(db.Integer)
    product_title = db.Column(db.String(250))
    unit_price = db.Column(db.Float)
    quantity = db.Column(db.Integer)
    order = db.relationship("Order", back_populates="items")


# ---------------- Login ---------------- #

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ---------------- Database Setup ---------------- #
with app.app_context():
    db.create_all()
    if not User.query.filter_by(username="admin").first():
        admin = User(username="admin", email="admin@example.com", is_admin=True)
        admin.set_password("adminpass")
        db.session.add(admin)
    if not Product.query.first():
        p1 = Product(title="Wireless Headphones", description="Comfortable over-ear wireless headphones", price=79.99, image_url="https://via.placeholder.com/400x300", stock=10)
        p2 = Product(title="Mechanical Keyboard", description="Tactile mechanical keyboard", price=129.00, image_url="https://via.placeholder.com/400x300", stock=15)
        p3 = Product(title="4K Monitor", description="27 inch 4K monitor", price=349.99, image_url="https://via.placeholder.com/400x300", stock=5)
        db.session.add_all([p1, p2, p3])
    db.session.commit()


# ---------------- Routes ---------------- #

@app.route("/")
def index():
    products = Product.query.all()
    return render_template("index.html", products=products)


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        if not username or not password:
            flash("Missing fields")
            return redirect(url_for("register"))
        if User.query.filter_by(username=username).first():
            flash("Username already exists")
            return redirect(url_for("register"))
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        return redirect(url_for("index"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("index"))
        flash("Invalid credentials")
        return redirect(url_for("login"))
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))


@app.route("/product/<int:product_id>")
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template("product_detail.html", product=product)


# ---------------- Cart ---------------- #

@app.route("/cart")
@login_required
def cart():
    items = CartItem.query.filter_by(user_id=current_user.id).all()
    total = sum(item.product.price * item.quantity for item in items) if items else 0
    return render_template("cart.html", items=items, total=total)


@app.context_processor
def inject_cart_count():
    if current_user.is_authenticated:
        count = db.session.query(db.func.sum(CartItem.quantity)).filter_by(user_id=current_user.id).scalar() or 0
    else:
        count = 0
    return dict(cart_count=count)


@app.route("/add_to_cart/<int:product_id>", methods=["POST"])
@login_required
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    item = CartItem.query.filter_by(user_id=current_user.id, product_id=product.id).first()
    if item:
        if item.quantity < product.stock:
            item.quantity += 1
        else:
            flash("Not enough stock")
            return redirect(url_for("cart"))
    else:
        if product.stock < 1:
            flash("Out of stock")
            return redirect(url_for("cart"))
        item = CartItem(user_id=current_user.id, product_id=product.id, quantity=1)
        db.session.add(item)
    db.session.commit()
    flash(f"{product.title} added to cart")
    return redirect(url_for("cart"))


@app.route("/update_cart/<int:item_id>", methods=["POST"])
@login_required
def update_cart(item_id):
    item = CartItem.query.get_or_404(item_id)
    if item.user_id != current_user.id:
        abort(403)
    quantity = int(request.form.get("quantity", 1))
    if quantity <= 0:
        db.session.delete(item)
    elif quantity <= item.product.stock:
        item.quantity = quantity
    else:
        flash("Not enough stock")
    db.session.commit()
    return redirect(url_for("cart"))


@app.route("/remove_from_cart/<int:item_id>", methods=["POST"])
@login_required
def remove_from_cart(item_id):
    item = CartItem.query.get_or_404(item_id)
    if item.user_id != current_user.id:
        abort(403)
    db.session.delete(item)
    db.session.commit()
    flash("Item removed from cart")
    return redirect(url_for("cart"))


# ---------------- Checkout ---------------- #

@app.route("/checkout", methods=["POST"])
@login_required
def checkout():
    items = CartItem.query.filter_by(user_id=current_user.id).all()
    if not items:
        flash("Cart is empty")
        return redirect(url_for("cart"))
    total = sum(it.product.price * it.quantity for it in items)
    order = Order(user_id=current_user.id, total=total)
    db.session.add(order)
    db.session.commit()
    for it in items:
        oi = OrderItem(
            order_id=order.id,
            product_id=it.product_id,
            product_title=it.product.title,
            unit_price=it.product.price,
            quantity=it.quantity
        )
        db.session.add(oi)
        db.session.delete(it)
    db.session.commit()
    flash("Order placed")
    return redirect(url_for("profile"))


@app.route("/profile")
@login_required
def profile():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template("profile.html", orders=orders)


if __name__ == "__main__":
    app.run(debug=True)
