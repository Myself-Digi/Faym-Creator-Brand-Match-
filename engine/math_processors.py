import os
import re
import pandas as pd

# Define path configurations
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

def parse_gender_split(split_str):
    """
    Parses a gender split string like '75% Female / 25% Male' or '55% Male / 45% Female'
    and returns the percentage of Female as a float.
    If no Female percentage is found, infers it from Male, or defaults to 50.0.
    """
    if not isinstance(split_str, str):
        return 50.0
    
    female_match = re.search(r'(\d+)%\s*Female', split_str, re.IGNORECASE)
    male_match = re.search(r'(\d+)%\s*Male', split_str, re.IGNORECASE)
    
    if female_match:
        return float(female_match.group(1))
    elif male_match:
        return 100.0 - float(male_match.group(1))
    
    return 50.0

def calculate_audience_fit(target_gender_split, audience_gender_split):
    """
    Compares target_gender_split from brand_briefs.csv to audience_gender_split from creators.csv.
    Extracts the Female percentage from both and calculates how close they are.
    If they match perfectly, returns a score of 100.0.
    Score = 100 - absolute_difference
    """
    target_female = parse_gender_split(target_gender_split)
    audience_female = parse_gender_split(audience_gender_split)
    
    diff = abs(target_female - audience_female)
    score = 100.0 - diff
    return round(max(0.0, min(100.0, score)), 2)

def calculate_engagement_quality(avg_engagement_rate_pct, engagement_quality_flag):
    """
    Calculates engagement quality score based on engagement rate and quality flag.
    - Base score is mapped from avg_engagement_rate_pct (assuming 5% or above is 100%).
    - If the flag is 'Inflated-Risk', penalizes the score heavily (80% reduction).
    - If the flag is 'Healthy', keeps it high (no penalty).
    - If the flag is 'Passive/Low', applies a moderate penalty (30% reduction).
    """
    try:
        rate = float(avg_engagement_rate_pct)
    except (ValueError, TypeError):
        rate = 0.0
        
    # Standard scale: 5% engagement is considered excellent (100.0)
    base_score = min(100.0, (rate / 5.0) * 100.0)
    
    flag = str(engagement_quality_flag).strip() if pd.notna(engagement_quality_flag) else ""
    
    if flag == "Healthy":
        score = base_score
    elif flag == "Inflated-Risk":
        score = base_score * 0.2
    elif flag == "Passive/Low":
        score = base_score * 0.7
    else:
        score = base_score
        
    return round(max(0.0, min(100.0, score)), 2)

def calculate_conversion_score(creator_conv_rate, benchmark_conv_rate):
    """
    Compares the creator's historical conversion rate with the category benchmark.
    - If creator_conv_rate >= benchmark_conv_rate, returns a high score (80 to 100).
      Reaches 100 when creator rate is 2x benchmark or higher.
    - Otherwise, returns a scaled score below 80.
    """
    try:
        c_rate = float(creator_conv_rate)
    except (ValueError, TypeError):
        c_rate = 0.0
        
    try:
        b_rate = float(benchmark_conv_rate)
    except (ValueError, TypeError):
        b_rate = 0.0
        
    if b_rate <= 0:
        return 100.0 if c_rate > 0 else 0.0
        
    ratio = c_rate / b_rate
    
    if ratio >= 1.0:
        # Performs better than baseline -> high score between 80 and 100
        score = 80.0 + 20.0 * min(1.0, (ratio - 1.0))
    else:
        # Performs worse than baseline -> score scaled down from 80
        score = 80.0 * ratio
        
    return round(max(0.0, min(100.0, score)), 2)

def load_data():
    """
    Loads all project CSV files.
    """
    creators_path = os.path.join(PROJECT_ROOT, "creators.csv")
    briefs_path = os.path.join(PROJECT_ROOT, "brand_briefs.csv")
    benchmarks_path = os.path.join(PROJECT_ROOT, "category_benchmarks.csv")
    
    creators_df = pd.read_csv(creators_path)
    briefs_df = pd.read_csv(briefs_path)
    benchmarks_df = pd.read_csv(benchmarks_path)
    
    return creators_df, briefs_df, benchmarks_df

if __name__ == "__main__":
    print("Loading data files...")
    try:
        creators, briefs, benchmarks = load_data()
        print(f"Loaded {len(creators)} creators, {len(briefs)} briefs, and {len(benchmarks)} benchmarks.")
        
        # Displaying a sample calculation
        print("\n--- Running Sample Score Calculation ---")
        sample_brief = briefs.iloc[0]
        sample_creator = creators.iloc[0]
        
        # Get category benchmark
        matching_bench = benchmarks[benchmarks['category'] == sample_brief['category']]
        bench_rate = matching_bench['avg_conversion_rate_benchmark_pct'].values[0] if not matching_bench.empty else 0.0
        
        fit = calculate_audience_fit(
            sample_brief['target_gender_split'], 
            sample_creator['audience_gender_split']
        )
        eng = calculate_engagement_quality(
            sample_creator['avg_engagement_rate_pct'], 
            sample_creator['engagement_quality_flag']
        )
        conv = calculate_conversion_score(
            sample_creator['historical_conversion_rate_pct'], 
            bench_rate
        )
        
        print(f"Brand Brief: {sample_brief['brand_name']} ({sample_brief['category']})")
        print(f"  Target Gender Split: {sample_brief['target_gender_split']}")
        print(f"Creator: {sample_creator['creator_name']} ({sample_creator['handle']})")
        print(f"  Audience Gender Split: {sample_creator['audience_gender_split']}")
        print(f"  Engagement Rate: {sample_creator['avg_engagement_rate_pct']}% ({sample_creator['engagement_quality_flag']})")
        print(f"  Conversion Rate: {sample_creator['historical_conversion_rate_pct']}% (Benchmark: {bench_rate}%)")
        print(f"\nCalculated Scores:")
        print(f"  Audience Fit: {fit}/100")
        print(f"  Engagement Quality: {eng}/100")
        print(f"  Conversion Score: {conv}/100")
    except Exception as e:
        print(f"Error executing sample: {e}")
