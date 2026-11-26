-- query: total_sales
SELECT COALESCE(SUM(sales), 0.0) AS total_sales
FROM sales;

-- query: total_profit
SELECT COALESCE(SUM(profit), 0.0) AS total_profit
FROM sales;

-- query: unique_orders
SELECT COUNT(DISTINCT order_id) AS unique_orders
FROM sales
WHERE order_id IS NOT NULL;

-- query: average_order_value
SELECT COALESCE(AVG(order_sales), 0.0) AS average_order_value
FROM (
    SELECT order_id, SUM(sales) AS order_sales
    FROM sales
    WHERE order_id IS NOT NULL
    GROUP BY order_id
);

-- query: profit_margin
SELECT CASE
    WHEN COALESCE(SUM(sales), 0.0) = 0.0 THEN 0.0
    ELSE COALESCE(SUM(profit), 0.0) * 100.0 / SUM(sales)
END AS profit_margin_percent
FROM sales;

-- query: monthly_sales
SELECT strftime('%Y-%m', order_date) AS month,
       SUM(sales) AS total_sales
FROM sales
WHERE order_date IS NOT NULL
GROUP BY strftime('%Y-%m', order_date)
ORDER BY month;

-- query: regional_sales
SELECT region, SUM(sales) AS total_sales
FROM sales
GROUP BY region
ORDER BY total_sales DESC, region;

-- query: category_sales
SELECT category, SUM(sales) AS total_sales
FROM sales
GROUP BY category
ORDER BY total_sales DESC, category;

-- query: top_10_products
SELECT product_name, SUM(sales) AS total_sales
FROM sales
GROUP BY product_name
ORDER BY total_sales DESC, product_name
LIMIT 10;
