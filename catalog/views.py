"""본사 화면: 홈과 상품 목록. 상품 상세·회원 등급·장바구니·주문 화면은 shop_views.py에 있다."""

from django.db.models import Count, OuterRef, Prefetch, Q, Subquery, Sum
from django.shortcuts import get_object_or_404, render

from .models import Category, Ingredient, Product, Review, Stock, Store


def category_nav():
    """종류 필터에 보여 줄 종류와 판매 중인 상품 수(쿼리 1번)."""
    return Category.objects.annotate(active_count=Count("products", filter=Q(products__is_active=True))).order_by(
        "display_order"
    )


def home(request):
    context = {
        "product_count": Product.objects.filter(is_active=True).count(),
        "store_count": Store.objects.count(),
        "open_store_count": Store.objects.filter(is_open=True).count(),
        "review_count": Review.objects.count(),
        "categories": category_nav(),
    }
    return render(request, "catalog/home.html", context)


def product_list(request):
    """본사 상품 목록. ?category=<slug>로 종류를 고른다. 판매 중지 상품은 보여 주지 않는다(R1)."""
    # 한 줄마다 쿼리를 보내지 않도록 종류 · 재료 · 재고 합 · 리뷰 합과 수를 한 번에 모아 온다.
    # 재고와 리뷰는 JOIN으로 함께 집계하면 행이 곱해지므로 상품마다 따로 계산하는 Subquery로 구한다.
    open_stocks = Stock.objects.filter(product=OuterRef("pk"), store__is_open=True).values("product")
    visible_reviews = Review.objects.filter(product=OuterRef("pk"), is_hidden=False).values("product")
    products = (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .prefetch_related(Prefetch("ingredients", queryset=Ingredient.objects.order_by("name")))
        .annotate(
            open_stock_sum=Subquery(open_stocks.annotate(total=Sum("quantity")).values("total")),
            visible_review_count=Subquery(visible_reviews.annotate(count=Count("id")).values("count")),
            visible_rating_sum=Subquery(visible_reviews.annotate(total=Sum("rating")).values("total")),
        )
        .order_by("category__display_order", "name")
    )
    selected = None
    slug = request.GET.get("category")
    if slug:
        selected = get_object_or_404(Category, slug=slug)
        products = products.filter(category=selected)
    context = {
        "products": products,
        "categories": category_nav(),
        "selected": selected,
    }
    return render(request, "catalog/product_list.html", context)
