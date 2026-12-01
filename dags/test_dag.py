"""
Test DAG to verify that Airflow is installed, healthy, and able to execute tasks.
Pipeline structure:
    start -> hello_airflow -> finish
"""
from datetime import datetime, timedelta
import logging
from airflow import DAG
from airflow.operators.empty import EmptyOperator
from airflow.operators.python import PythonOperator

def say_hello():
    """Simple task function writing to Airflow logs."""
    logging.info("==================================================")
    logging.info("🎉 Hello Airflow! The test DAG is executing cleanly.")
    logging.info("Environment and Celery/Local workers are operational.")
    logging.info("==================================================")
    print("Airflow test task finished successfully.")

default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=1),
}

with DAG(
    dag_id="test_dag",
    default_args=default_args,
    description="A simple test DAG to verify Airflow container and scheduler execution",
    schedule=None,  # Manual trigger only
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["test", "verification"],
) as dag:

    start = EmptyOperator(task_id="start")

    hello_airflow = PythonOperator(
        task_id="hello_airflow",
        python_callable=say_hello,
    )

    finish = EmptyOperator(task_id="finish")

    start >> hello_airflow >> finish
