from decimal import Decimal

from src.scraper.parser import parse_product_page


def test_parse_product_page_extracts_title_price_and_availability() -> None:
    html = """
    <html>
      <span id="productTitle">Example Product</span>
      <span class="a-price">
        <span class="a-offscreen">$19.99</span>
      </span>
      <div id="availability">In Stock</div>
    </html>
    """

    result = parse_product_page(html)

    assert result.title == "Example Product"
    assert result.price == Decimal("19.99")
    assert result.availability == "In Stock"
