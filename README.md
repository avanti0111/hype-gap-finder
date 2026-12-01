# Hype-Gap Finder

An automated ETL pipeline built with **Apache Airflow**, **Docker Compose**, and **Pandas** that compares **Google Trends** search interest against developer and community activity on **GitHub** and **Reddit** to measure the "Hype Gap" for emerging tech topics.

## How It Works

The main Airflow DAG (`hype_gap_finder_dag`) runs three extractors in parallel and then processes the results:

1. **Extract (Parallel)**:
   - `Google_Trends`: Fetches 30-day search interest via `pytrends` (`scripts/extract_google_trends.py`).
   - `Reddit`: Collects post, upvote, and comment counts via PRAW or Reddit public JSON search (`scripts/extract_reddit.py`).
   - `GitHub`: Queries GitHub's repository search API for repo count and star totals (`scripts/extract_github.py`).
2. **Transform & Load**:
   - `Clean_Data` -> `Merge_Data` -> `Calculate_Hype_Gap` -> `Generate_CSV` (`scripts/process_hype_gap.py`).
   - Normalizes signals with min-max scaling and computes:
     - `social_activity_score = 0.5 * norm_reddit + 0.5 * norm_github`
     - `hype_gap_score = norm_gt - social_activity_score`
   - Outputs `data/processed/hype_gap_summary.csv`.

## Project Structure

```text
hype-gap-finder/
├── dags/
│   ├── hype_gap_dag.py       # Main ETL pipeline DAG
│   └── test_dag.py           # Simple verification DAG
├── scripts/
│   ├── extract_google_trends.py
│   ├── extract_reddit.py
│   ├── extract_github.py
│   └── process_hype_gap.py
├── config/                   # Airflow configuration directory
├── plugins/                  # Custom Airflow plugins directory
├── docker-compose.yaml       # Apache Airflow + Postgres + Redis stack
├── requirements.txt          # Python dependencies
├── .env.example              # Template for environment variables
└── README.md
```

## Setup & Usage

### 1. Prerequisites
- **Docker** and **Docker Compose** (on Windows: Docker Desktop with WSL 2 enabled)

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your values (for example, `FERNET_KEY` and optional `GITHUB_TOKEN` / Reddit credentials):

```bash
cp .env.example .env
```

### 3. Initialize and Start Airflow
```bash
docker compose up airflow-init
docker compose up -d
```

### 4. Run the Pipeline
1. Open the Airflow UI at `http://localhost:8080` (default credentials: `airflow` / `airflow`).
2. Enable and trigger `test_dag` to verify Airflow is healthy, or trigger `hype_gap_finder_dag` directly.
3. Check the generated output in `data/processed/hype_gap_summary.csv`.
