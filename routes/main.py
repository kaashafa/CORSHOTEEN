from flask import Blueprint, render_template, request, current_app
from sqlalchemy import or_

from extensions import db
from models import Product, Artist, Category

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    artists = Artist.query.order_by(Artist.id).all()
    featured = Product.query.filter_by(is_featured=True).order_by(Product.created_at.desc()).limit(8).all()
    new_arrivals = Product.query.order_by(Product.created_at.desc()).limit(8).all()
    categories = Category.query.all()
    return render_template(
        "index.html",
        artists=artists,
        featured=featured,
        new_arrivals=new_arrivals,
        categories=categories,
    )


@main_bp.route("/artist/<slug>")
def artist_page(slug):
    artist = Artist.query.filter_by(slug=slug).first_or_404()
    products = Product.query.filter_by(artist_id=artist.id).order_by(Product.created_at.desc()).all()
    return render_template("artist.html", artist=artist, products=products)


@main_bp.route("/catalog")
def catalog():
    page = request.args.get("page", 1, type=int)
    q = request.args.get("q", "", type=str).strip()
    artist_slug = request.args.get("artist", "", type=str)
    category_slug = request.args.get("category", "", type=str)
    min_price = request.args.get("min_price", type=int)
    max_price = request.args.get("max_price", type=int)
    sort = request.args.get("sort", "newest")

    query = Product.query.join(Artist).join(Category)

    if q:
        like = f"%{q}%"
        query = query.filter(or_(Product.name.ilike(like), Product.description.ilike(like)))

    if artist_slug:
        query = query.filter(Artist.slug == artist_slug)

    if category_slug:
        query = query.filter(Category.slug == category_slug)

    if min_price is not None:
        query = query.filter(Product.price >= min_price)
    if max_price is not None:
        query = query.filter(Product.price <= max_price)

    if sort == "price_asc":
        query = query.order_by(Product.price.asc())
    elif sort == "price_desc":
        query = query.order_by(Product.price.desc())
    elif sort == "name":
        query = query.order_by(Product.name.asc())
    else:
        query = query.order_by(Product.created_at.desc())

    pagination = query.paginate(page=page, per_page=current_app.config["ITEMS_PER_PAGE"], error_out=False)

    artists = Artist.query.order_by(Artist.name).all()
    categories = Category.query.order_by(Category.name).all()

    return render_template(
        "catalog.html",
        pagination=pagination,
        products=pagination.items,
        artists=artists,
        categories=categories,
        q=q,
        artist_slug=artist_slug,
        category_slug=category_slug,
        min_price=min_price,
        max_price=max_price,
        sort=sort,
    )


@main_bp.route("/product/<slug>")
def product_detail(slug):
    product = Product.query.filter_by(slug=slug).first_or_404()
    related = (
        Product.query.filter(Product.artist_id == product.artist_id, Product.id != product.id)
        .limit(4)
        .all()
    )
    reviews = sorted(product.reviews, key=lambda r: r.created_at, reverse=True)
    return render_template("product_detail.html", product=product, related=related, reviews=reviews)
