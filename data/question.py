import psycopg2

## Bu değeri localinde çalışırken kendi passwordün yap. Ama kodu pushlarken 'postgres' olarak bırak.
password = 'postgres'

## Tabloları ayrı bir schema'ya kurduysan (README → "İpucu: Ayrı Schema Kullanmak") burayı o schema'nın adı yap.
## Pushlarken değiştirmene gerek yok.
schema = 'public'

def connect_db():
    return psycopg2.connect(
        host="localhost",
        port=5432,
        database="postgres",
        user="postgres",
        password=password,
        options=f"-c search_path={schema},public"
    )

# 1. Tamamlanmış siparişler VIEW'i
def create_view_completed_orders():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""CREATE OR REPLACE VIEW completed_orders AS
SELECT order_id, customer_id, product_id, order_date, quantity, status
FROM orders
WHERE status = 'completed';""")
            conn.commit()

# 2. Electronics ürünleri VIEW'i
def create_view_electronics_products():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""CREATE OR REPLACE VIEW electronics_products AS
SELECT product_id, product_name, price, category
FROM products
WHERE category = 'Electronics';""")
            conn.commit()

# 3. Müşteri başına toplam harcama (WITH)
def total_spending_per_customer():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""WITH customer_spending AS (
    SELECT
        o.customer_id,
        SUM(p.price * o.quantity) AS total_spending
    FROM orders o
    JOIN products p ON o.product_id = p.product_id
    GROUP BY o.customer_id
)
SELECT
    c.full_name,
    cs.total_spending
FROM customer_spending cs
JOIN customers c ON cs.customer_id = c.customer_id;""")
            return cur.fetchall()

# 4. Sipariş detayları ve toplam tutar (WITH)
def order_details_with_total():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""WITH order_totals AS (
    SELECT
        o.order_id,
        c.full_name,
        p.product_name,
        p.price * o.quantity AS total_price
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    JOIN products p ON o.product_id = p.product_id
)
SELECT
    order_id,
    full_name,
    product_name,
    total_price
FROM order_totals
ORDER BY order_id;""")
            return cur.fetchall()

# 5. En pahalı ürünü alan kişiler
def get_customer_who_bought_most_expensive_product():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""SELECT DISTINCT c.full_name
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN products p ON o.product_id = p.product_id
WHERE p.price = (
    SELECT MAX(price)
    FROM products
);""")
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result

# 6. Sipariş durumlarına göre açıklama
def get_order_status_descriptions():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""SELECT
    order_id,
    status,
    CASE
        WHEN status = 'completed' THEN 'Tamamlandı'
        WHEN status = 'cancelled' THEN 'İptal Edildi'
        ELSE 'Diğer'
    END AS status_description
FROM orders
ORDER BY order_id;""")
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result

# 7. Ortalama fiyatın üstündeki ürünler
def get_products_above_average_price():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""SELECT
    product_name,
    price
FROM products
WHERE price > (
    SELECT AVG(price)
    FROM products
);""")
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result

# 8. Müşteri kategorileri
def get_customer_categories():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""SELECT
    c.full_name,
    CASE
        WHEN COUNT(o.order_id) > 5 THEN 'Sadık Müşteri'
        WHEN COUNT(o.order_id) BETWEEN 2 AND 5 THEN 'Orta Seviye'
        ELSE 'Yeni Müşteri'
    END AS customer_category
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
GROUP BY c.customer_id, c.full_name;""")
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result

# 9. Son 30 gün içinde sipariş veren müşteriler
def get_recent_customers():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""SELECT DISTINCT c.full_name
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
WHERE o.order_date >= CURRENT_DATE - INTERVAL '30 days';""")
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result

# 10. En çok sipariş verilen ürün
def get_most_ordered_product():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""SELECT
    p.product_name,
    SUM(o.quantity) AS total_quantity_ordered
FROM orders o
JOIN products p ON o.product_id = p.product_id
GROUP BY p.product_id, p.product_name
ORDER BY total_quantity_ordered DESC
LIMIT 1;""")
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result

# 11. Ürün fiyatlarına göre etiketleme
def get_product_price_categories():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""SELECT
    product_name,
    price,
    CASE
        WHEN price > 1000 THEN 'Pahalı'
        WHEN price BETWEEN 500 AND 1000 THEN 'Orta'
        ELSE 'Ucuz'
    END AS price_category
FROM products;""")
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result