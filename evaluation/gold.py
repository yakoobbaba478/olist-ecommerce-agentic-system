from src.database import db


def late_delivery_one_star_category():

    sql = """
    WITH late_orders AS (
        SELECT
            order_id
        FROM orders
        WHERE
            order_delivered_customer_date IS NOT NULL
            AND order_estimated_delivery_date IS NOT NULL
            AND
            CAST(
                order_delivered_customer_date AS TIMESTAMP
            )
            >
            CAST(
                order_estimated_delivery_date AS TIMESTAMP
            ) + INTERVAL '3 days'
    ),

    category_reviews AS (
        SELECT
            COALESCE(
                ct.product_category_name_english,
                p.product_category_name
            ) AS category,
            COUNT(*) AS total_reviews,
            SUM(
                CASE
                    WHEN r.review_score = 1
                    THEN 1
                    ELSE 0
                END
            ) AS one_star_reviews

        FROM late_orders lo

        JOIN reviews r
            ON lo.order_id = r.order_id

        JOIN order_items oi
            ON lo.order_id = oi.order_id

        JOIN products p
            ON oi.product_id = p.product_id

        LEFT JOIN category_translation ct
            ON p.product_category_name =
               ct.product_category_name

        GROUP BY 1
    )

    SELECT
        category,
        total_reviews,
        one_star_reviews,
        ROUND(
            one_star_reviews * 100.0
            / NULLIF(total_reviews, 0),
            2
        ) AS one_star_percentage

    FROM category_reviews

    WHERE total_reviews >= 30

    ORDER BY
        one_star_percentage DESC

    LIMIT 1
    """

    return db.execute(
        sql
    ).to_dict(
        orient="records"
    )