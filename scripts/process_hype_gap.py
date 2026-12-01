"""
Data Processing and Hype-Gap Calculation Module.
Implements cleaning, merging, min-max normalization, and Hype Gap score calculation using Pandas.
Outputs the final summary to data/processed/hype_gap_summary.csv.
"""
import os
import logging
from datetime import datetime
import pandas as pd
import numpy as np

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

RAW_DIR = "data/raw"
PROCESSED_DIR = "data/processed"

def min_max_normalize(series: pd.Series) -> pd.Series:
    """
    Min-max normalization scaling numeric values between 0.0 and 1.0.
    Handles zero-variance edge cases safely.
    """
    min_val = series.min()
    max_val = series.max()
    if pd.isna(min_val) or pd.isna(max_val) or max_val == min_val:
        return pd.Series(0.5, index=series.index)
    return (series - min_val) / (max_val - min_val)

def clean_data():
    """
    Read raw CSV outputs, fill missing values, strip whitespace, and validate schemas.
    Saves cleaned intermediate dataframes.
    """
    logging.info("Starting data cleaning step...")
    gt_path = os.path.join(RAW_DIR, "google_trends.csv")
    reddit_path = os.path.join(RAW_DIR, "reddit_activity.csv")
    github_path = os.path.join(RAW_DIR, "github_activity.csv")

    for path in [gt_path, reddit_path, github_path]:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Required raw data file not found: {path}")

    # Clean Google Trends
    df_gt = pd.read_csv(gt_path)
    df_gt["topic"] = df_gt["topic"].astype(str).str.strip()
    df_gt["google_trends_score"] = pd.to_numeric(df_gt["google_trends_score"], errors="coerce").fillna(0.0)
    df_gt = df_gt.drop_duplicates(subset=["topic"])

    # Clean Reddit
    df_reddit = pd.read_csv(reddit_path)
    df_reddit["topic"] = df_reddit["topic"].astype(str).str.strip()
    for col in ["reddit_posts", "reddit_upvotes", "reddit_comments", "reddit_activity"]:
        if col in df_reddit.columns:
            df_reddit[col] = pd.to_numeric(df_reddit[col], errors="coerce").fillna(0)
    df_reddit = df_reddit.drop_duplicates(subset=["topic"])

    # Clean GitHub
    df_github = pd.read_csv(github_path)
    df_github["topic"] = df_github["topic"].astype(str).str.strip()
    for col in ["github_repos", "github_stars", "github_activity"]:
        if col in df_github.columns:
            df_github[col] = pd.to_numeric(df_github[col], errors="coerce").fillna(0)
    df_github = df_github.drop_duplicates(subset=["topic"])

    logging.info(f"Cleaned records - GT: {len(df_gt)}, Reddit: {len(df_reddit)}, GitHub: {len(df_github)}")
    return df_gt, df_reddit, df_github

def merge_data():
    """
    Merge the cleaned datasets from Google Trends, Reddit, and GitHub on 'topic'.
    """
    logging.info("Starting data merge step...")
    df_gt, df_reddit, df_github = clean_data()

    merged = df_gt[["topic", "google_trends_score"]].merge(
        df_reddit[["topic", "reddit_activity"]],
        on="topic",
        how="outer"
    ).merge(
        df_github[["topic", "github_activity"]],
        on="topic",
        how="outer"
    )

    merged["google_trends_score"] = merged["google_trends_score"].fillna(0.0)
    merged["reddit_activity"] = merged["reddit_activity"].fillna(0)
    merged["github_activity"] = merged["github_activity"].fillna(0)

    logging.info(f"Successfully merged data for {len(merged)} topics.")
    return merged

def calculate_hype_gap():
    """
    Calculate normalized metrics and the Hype Gap Score.
    Formula:
      Hype Gap = Normalized Google Trends - Combined Normalized (Reddit + GitHub) Activity
    """
    logging.info("Starting Hype Gap calculation...")
    df = merge_data()

    # Min-max normalization for each individual signal
    df["norm_gt"] = min_max_normalize(df["google_trends_score"])
    df["norm_reddit"] = min_max_normalize(df["reddit_activity"])
    df["norm_github"] = min_max_normalize(df["github_activity"])

    # Combined social activity score (50% Reddit community, 50% GitHub developer engagement)
    df["social_activity_score"] = round(0.5 * df["norm_reddit"] + 0.5 * df["norm_github"], 4)

    # Calculate the Hype Gap score
    # High positive value: high general search curiosity, low developer/social presence
    # Negative value: high developer/social chatter, lower broad search curiosity
    df["hype_gap_score"] = round(df["norm_gt"] - df["social_activity_score"], 4)
    df["timestamp"] = datetime.utcnow().isoformat()

    logging.info("Hype Gap calculations complete:")
    for _, row in df.iterrows():
        logging.info(
            f"Topic: {row['topic']:<20} | GT: {row['google_trends_score']:>5.1f} | "
            f"Reddit: {row['reddit_activity']:>6.0f} | GitHub: {row['github_activity']:>6.0f} | "
            f"Social Score: {row['social_activity_score']:.4f} | Hype Gap: {row['hype_gap_score']:+.4f}"
        )

    return df

def generate_csv(output_path=os.path.join(PROCESSED_DIR, "hype_gap_summary.csv")):
    """
    Produce the final clean CSV artifact with all required fields.
    """
    logging.info(f"Generating final CSV output at {output_path}...")
    df = calculate_hype_gap()

    final_columns = [
        "topic",
        "google_trends_score",
        "reddit_activity",
        "github_activity",
        "social_activity_score",
        "hype_gap_score",
        "timestamp"
    ]

    output_df = df[final_columns].sort_values(by="hype_gap_score", ascending=False)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    output_df.to_csv(output_path, index=False)

    logging.info(f"🎉 Successfully generated Hype Gap summary CSV with {len(output_df)} rows.")
    return output_path

if __name__ == "__main__":
    generate_csv()
