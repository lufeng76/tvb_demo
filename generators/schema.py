from google.cloud import bigquery

CRM_MEMBERS_SCHEMA = [
    bigquery.SchemaField("user_id", "STRING"),
    bigquery.SchemaField("tier", "STRING"),
    bigquery.SchemaField("subscription_status", "STRING"),
    bigquery.SchemaField("subscription_expiry", "DATE"),
    bigquery.SchemaField("registration_date", "DATE"),
    bigquery.SchemaField("preferred_content_type", "STRING"),
]

CRM_TRANSACTIONS_SCHEMA = [
    bigquery.SchemaField("transaction_id", "STRING"),
    bigquery.SchemaField("user_id", "STRING"),
    bigquery.SchemaField("product_category", "STRING"),
    bigquery.SchemaField("amount_hkd", "FLOAT64"),
    bigquery.SchemaField("transaction_timestamp", "TIMESTAMP"),
]

BROADCAST_LOGS_SCHEMA = [
    bigquery.SchemaField("log_id", "STRING"),
    bigquery.SchemaField("channel", "STRING"),
    bigquery.SchemaField("program_name", "STRING"),
    bigquery.SchemaField("segment_type", "STRING"),
    bigquery.SchemaField("ad_name", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("landing_page_slug", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("air_start_timestamp", "TIMESTAMP"),
    bigquery.SchemaField("duration_seconds", "INT64"),
]

GA4_EVENTS_SCHEMA = [
    bigquery.SchemaField("event_date", "STRING"),
    bigquery.SchemaField("event_timestamp", "INT64"),
    bigquery.SchemaField("event_name", "STRING"),
    bigquery.SchemaField("user_id", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("user_pseudo_id", "STRING"),
    bigquery.SchemaField(
        "event_params", "RECORD", mode="REPEATED",
        fields=[
            bigquery.SchemaField("key", "STRING"),
            bigquery.SchemaField(
                "value", "RECORD",
                fields=[
                    bigquery.SchemaField("string_value", "STRING", mode="NULLABLE"),
                    bigquery.SchemaField("int_value", "INT64", mode="NULLABLE"),
                    bigquery.SchemaField("float_value", "FLOAT64", mode="NULLABLE"),
                    bigquery.SchemaField("double_value", "FLOAT64", mode="NULLABLE"),
                ],
            ),
        ],
    ),
    bigquery.SchemaField(
        "device", "RECORD",
        fields=[
            bigquery.SchemaField("category", "STRING"),
            bigquery.SchemaField("operating_system", "STRING"),
            bigquery.SchemaField("mobile_brand_name", "STRING"),
        ],
    ),
    bigquery.SchemaField(
        "geo", "RECORD",
        fields=[
            bigquery.SchemaField("country", "STRING"),
            bigquery.SchemaField("city", "STRING"),
        ],
    ),
]
