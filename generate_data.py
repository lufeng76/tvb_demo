#!/usr/bin/env python3
"""Generate TVB demo mock data and batch-upload to BigQuery."""

import argparse
import sys

from google.cloud import bigquery

from generators.broadcast import generate_broadcast_logs
from generators.crm import generate_members, generate_transactions
from generators.ga4 import generate_ga4_events
from generators.schema import (
    BROADCAST_LOGS_SCHEMA,
    CRM_MEMBERS_SCHEMA,
    CRM_TRANSACTIONS_SCHEMA,
    GA4_EVENTS_SCHEMA,
)


def upload(client, project, dataset, table_id, rows, schema):
    table_ref = f"{project}.{dataset}.{table_id}"
    job_config = bigquery.LoadJobConfig(
        schema=schema,
        write_disposition="WRITE_TRUNCATE",
    )
    job = client.load_table_from_json(rows, table_ref, job_config=job_config)
    job.result()
    print(f"  {table_id}: {len(rows):,} rows loaded.")


def main():
    parser = argparse.ArgumentParser(description="Load TVB demo data into BigQuery")
    parser.add_argument("--project", required=True, help="GCP project ID")
    parser.add_argument("--dataset", default="tvb_demo", help="BigQuery dataset name")
    args = parser.parse_args()

    client = bigquery.Client(project=args.project)
    dataset_obj = bigquery.Dataset(f"{args.project}.{args.dataset}")
    dataset_obj.location = "US"
    client.create_dataset(dataset_obj, exists_ok=True)
    print(f"Dataset {args.project}.{args.dataset} ready.")

    print("Generating and uploading crm_members (2,000 rows)...")
    members = generate_members(2000)
    upload(client, args.project, args.dataset, "crm_members", members, CRM_MEMBERS_SCHEMA)

    print("Generating and uploading crm_transactions (5,000 rows)...")
    transactions = generate_transactions(members, 5000)
    upload(client, args.project, args.dataset, "crm_transactions", transactions,
           CRM_TRANSACTIONS_SCHEMA)

    print("Generating and uploading broadcast_logs (~800 rows)...")
    broadcast_logs = generate_broadcast_logs(30)
    upload(client, args.project, args.dataset, "broadcast_logs", broadcast_logs,
           BROADCAST_LOGS_SCHEMA)

    print("Generating and uploading ga4_events (30,000 rows)...")
    events = generate_ga4_events(members, broadcast_logs,
                                 n_baseline=28000, n_correlated=2000)
    upload(client, args.project, args.dataset, "ga4_events", events, GA4_EVENTS_SCHEMA)

    print("Done. Run the SQL files in BigQuery Console to explore the use cases.")


if __name__ == "__main__":
    main()
