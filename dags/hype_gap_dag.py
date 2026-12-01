"""
Hype-Gap Finder DAG.
Automated data pipeline comparing Google Trends search interest with Reddit & GitHub activity.

Pipeline Dependency Structure:
                START
                  |
        ┌─────────┼─────────┐
        ↓         ↓         ↓
 Google Trends  Reddit    GitHub
        |         |         |
        └─────────┼─────────┘
                  ↓
             Clean Data
                  ↓
             Merge Data
                  ↓
          Calculate Hype Gap
                  ↓
            Generate CSV
                  ↓
                 END
"""
from datetime import datetime, timedelta
import sys
import logging

# Ensure scripts folder is importable within Airflow container
sys.path.extend(["/opt/airflow", "/opt/airflow/scripts"])

from airflow import DAG
try:
    from airflow.providers.standard.operators.empty import EmptyOperator
    from airflow.providers.standard.operators.python import PythonOperator
except ImportError:
    from airflow.operators.empty import EmptyOperator
    from airflow.operators.python import PythonOperator

# Default task arguments
default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=1),
}

# Task callable wrappers
def run_extract_google_trends():
    from extract_google_trends import extract_google_trends
    logging.info("Executing Google Trends extraction task...")
    return extract_google_trends()

def run_extract_reddit():
    from extract_reddit import extract_reddit
    logging.info("Executing Reddit activity extraction task...")
    return extract_reddit()

def run_extract_github():
    from extract_github import extract_github
    logging.info("Executing GitHub activity extraction task...")
    return extract_github()

def run_clean_data():
    from process_hype_gap import clean_data
    logging.info("Executing Data Cleaning task...")
    clean_data()

def run_merge_data():
    from process_hype_gap import merge_data
    logging.info("Executing Data Merging task...")
    merge_data()

def run_calculate_hype_gap():
    from process_hype_gap import calculate_hype_gap
    logging.info("Executing Hype Gap calculation task...")
    calculate_hype_gap()

def run_generate_csv():
    from process_hype_gap import generate_csv
    logging.info("Executing CSV generation task...")
    output_path = generate_csv()
    logging.info(f"Final summary generated successfully at: {output_path}")

with DAG(
    dag_id="hype_gap_finder_dag",
    default_args=default_args,
    description="Automated ETL pipeline comparing Google Trends with Reddit & GitHub activity to find the Hype Gap",
    schedule=None,  # Manual trigger or scheduled as desired
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["college_project", "hype_gap", "etl"],
) as dag:

    # 1. Start milestone
    start = EmptyOperator(task_id="START")

    # 2. Parallel extractions
    extract_gt_task = PythonOperator(
        task_id="Google_Trends",
        python_callable=run_extract_google_trends,
    )

    extract_reddit_task = PythonOperator(
        task_id="Reddit",
        python_callable=run_extract_reddit,
    )

    extract_github_task = PythonOperator(
        task_id="GitHub",
        python_callable=run_extract_github,
    )

    # 3. Data Processing & Calculation stages
    clean_data_task = PythonOperator(
        task_id="Clean_Data",
        python_callable=run_clean_data,
    )

    merge_data_task = PythonOperator(
        task_id="Merge_Data",
        python_callable=run_merge_data,
    )

    calculate_hype_gap_task = PythonOperator(
        task_id="Calculate_Hype_Gap",
        python_callable=run_calculate_hype_gap,
    )

    generate_csv_task = PythonOperator(
        task_id="Generate_CSV",
        python_callable=run_generate_csv,
    )

    # 4. End milestone
    end = EmptyOperator(task_id="END")

    # Wire DAG dependencies exactly as specified:
    start >> [extract_gt_task, extract_reddit_task, extract_github_task]
    [extract_gt_task, extract_reddit_task, extract_github_task] >> clean_data_task
    clean_data_task >> merge_data_task >> calculate_hype_gap_task >> generate_csv_task >> end
