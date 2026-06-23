import streamlit as st
import pandas as pd
import os
from engine.math_processors import (
    calculate_audience_fit,
    calculate_engagement_quality,
    calculate_conversion_score,
    load_data
)
from engine.ai_processor import evaluate_content_alignment

# Set page configuration with a premium look
st.set_page_config(
    page_title="Faym Creator Matchmaker AI",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom premium CSS styling for the cards and layout
st.markdown("""
<style>
    /* Styling for style badges */
    .style-tag {
        display: inline-block;
        background: rgba(255, 255, 255, 0.08);
        border: 1px solid rgba(255, 255, 255, 0.15);
        border-radius: 12px;
        padding: 2px 10px;
        font-size: 0.78rem;
        margin-right: 5px;
        margin-bottom: 5px;
        color: #E5E7EB;
        font-weight: 500;
    }
    
    /* Global layout adjustments */
    .main-title {
        background: linear-gradient(90deg, #60A5FA 0%, #A78BFA 50%, #F43F5E 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
        font-size: 2.8rem;
        margin-bottom: 0.5rem;
    }
    .subtitle {
        color: #9CA3AF;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
</style>
""", unsafe_allow_html=True)

# Title Header
st.markdown('<div class="main-title">✨ Faym Creator Matchmaker AI</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Evaluate and match content creators to brand briefs using mathematical analytics and Gemini AI style alignment.</div>', unsafe_allow_html=True)

# Load data files
try:
    creators_df, briefs_df, benchmarks_df = load_data()
except Exception as e:
    st.error(f"Error loading datasets: {e}")
    st.stop()

# Sidebar: Brand Brief Selection
st.sidebar.image("https://img.icons8.com/nolan/96/artificial-intelligence.png", width=70)
st.sidebar.title("Brand Campaign Briefs")

# Check if API Key is already set in environment
env_key = os.environ.get("GEMINI_API_KEY", "")

# Text input for GEMINI_API_KEY
user_api_key = st.sidebar.text_input(
    "🔑 Enter GEMINI_API_KEY",
    value=env_key,
    type="password",
    help="You can get a Gemini API key from Google AI Studio. The key is processed locally and not stored."
)

st.sidebar.write("Select a campaign brief to analyze matches:")

# Create drop-down options
brief_options = [f"{row['brief_id']} - {row['brand_name']}" for _, row in briefs_df.iterrows()]
selected_brief_str = st.sidebar.selectbox("Select Brand Brief", brief_options)

# Get selected brief data
selected_brief_id = selected_brief_str.split(" - ")[0]
brief = briefs_df[briefs_df['brief_id'] == selected_brief_id].iloc[0]

# Display target details in the sidebar nicely
st.sidebar.markdown("---")
st.sidebar.markdown(f"### 🏷️ {brief['brand_name']}")
st.sidebar.markdown(f"**Category:** `{brief['category']}`")
st.sidebar.markdown(f"**Campaign Goal:** {brief['campaign_goal']}")
st.sidebar.markdown(f"**Target Gender:** {brief['target_gender_split']}")
st.sidebar.markdown(f"**Target Age Group:** {brief['target_age_range']}")
st.sidebar.markdown(f"**Target Location:** {brief['target_location_tier']}")
st.sidebar.markdown(f"**Target Income:** {brief['target_income_tier']}")
st.sidebar.markdown(f"**Budget Range:** {brief['budget_range_inr']}")
st.sidebar.markdown(f"**Brand Tone Tags:** `{brief['brand_tone_tags']}`")

# Sidebar Notes
if pd.notna(brief['notes']):
    with st.sidebar.expander("Campaign Notes"):
        st.write(brief['notes'])

# Main Window: Campaign Details Card
st.markdown("### Selected Campaign Target Summary")
col1, col2, col3 = st.columns(3)
with col1:
    st.metric(label="Brand Category", value=brief['category'])
with col2:
    st.metric(label="Campaign Goal", value=brief['campaign_goal'])
with col3:
    st.metric(label="Budget", value=brief['budget_range_inr'])

# Check for API key and display warning if missing
if not user_api_key:
    st.info("💡 **Tip:** Enter your `GEMINI_API_KEY` in the sidebar to enable live, expert-level AI style matching and rationales with Gemini.")

# Get conversion rate benchmark for the brief's category
matching_bench = benchmarks_df[benchmarks_df['category'] == brief['category']]
bench_rate = matching_bench['avg_conversion_rate_benchmark_pct'].values[0] if not matching_bench.empty else 2.0

# 1. Run all creators through the 3 mathematical functions
math_results = []
for _, creator in creators_df.iterrows():
    fit_score = calculate_audience_fit(brief['target_gender_split'], creator['audience_gender_split'])
    eng_score = calculate_engagement_quality(creator['avg_engagement_rate_pct'], creator['engagement_quality_flag'])
    conv_score = calculate_conversion_score(creator['historical_conversion_rate_pct'], bench_rate)
    
    # Math compatibility is the average of these three scores
    math_avg = (fit_score + eng_score + conv_score) / 3.0
    
    math_results.append({
        'creator': creator,
        'audience_fit': fit_score,
        'engagement_quality': eng_score,
        'conversion_score': conv_score,
        'math_score': math_avg
    })

# Convert to DataFrame and sort by math compatibility
math_results_df = pd.DataFrame(math_results)
math_results_df = math_results_df.sort_values(by='math_score', ascending=False).reset_index(drop=True)

# 2. Extract Top 5 creators for Gemini analysis
top_5_math = math_results_df.head(5).copy()

# 3. Call Gemini to get content style alignment for the top 5
st.markdown("### 🏆 Top Creator Matches")

# Set the environment variable dynamically for the engine to pick it up automatically
if user_api_key:
    os.environ["GEMINI_API_KEY"] = user_api_key

with st.spinner("Analyzing content alignment for top creators using Gemini..."):
    final_matches = []
    for idx, row in top_5_math.iterrows():
        creator = row['creator']
        
        # Call the AI evaluator
        ai_res = evaluate_content_alignment(
            brand_tone_tags=brief['brand_tone_tags'],
            creator_style_tags=creator['content_style_tags']
        )
        
        ai_score = ai_res['content_alignment_score']
        rationale = ai_res['natural_language_rationale']
        
        # Calculate final combined score (average of the 4 scores)
        final_score = (row['audience_fit'] + row['engagement_quality'] + row['conversion_score'] + ai_score) / 4.0
        
        final_matches.append({
            **row,
            'content_alignment_score': ai_score,
            'natural_language_rationale': rationale,
            'final_score': round(final_score, 2)
        })

# Create DataFrame of final matches and sort by final combined match score
final_matches_df = pd.DataFrame(final_matches)
final_matches_df = final_matches_df.sort_values(by='final_score', ascending=False).reset_index(drop=True)

# 4. Display ranked top 5 creators in clean visual profile cards
for idx, row in final_matches_df.iterrows():
    creator = row['creator']
    
    # Format tags and values
    style_tags_list = creator['content_style_tags'].split(',')
    style_tags_html = "".join([f'<span class="style-tag">{tag.strip()}</span>' for tag in style_tags_list])
    past_brands = creator['past_brands_worked_with'] if pd.notna(creator['past_brands_worked_with']) else "None"
    
    # Determine visual color indicators based on final score
    score = row['final_score']
    if score >= 85:
        score_color = "#10B981"  # Emerald/Green
        badge_style = "background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.3);"
    elif score >= 70:
        score_color = "#3B82F6"  # Blue
        badge_style = "background: rgba(59, 130, 246, 0.1); border: 1px solid rgba(59, 130, 246, 0.3);"
    else:
        score_color = "#F59E0B"  # Amber
        badge_style = "background: rgba(245, 158, 11, 0.1); border: 1px solid rgba(245, 158, 11, 0.3);"

    # HTML Card template without blank lines to prevent markdown code block parsing
    card_html = f"""<div style="background: rgba(255, 255, 255, 0.04); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 16px; padding: 24px; margin-bottom: 24px; box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15); backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);">
<div style="display: flex; justify-content: space-between; align-items: start; flex-wrap: wrap; gap: 10px;">
<div>
<span style="font-size: 1.1rem; font-weight: bold; color: #9CA3AF; margin-right: 8px;">#{idx+1}</span>
<h3 style="display: inline-block; margin: 0; color: #FFFFFF; font-size: 1.45rem;">{creator['creator_name']}</h3>
<div style="color: #60A5FA; font-weight: 500; font-size: 0.92rem; margin-top: 2px;">{creator['handle']}</div>
</div>
<div style="text-align: right; min-width: 100px;">
<div style="font-size: 2.1rem; font-weight: 800; color: {score_color}; line-height: 1.1; margin: 0;">{score}%</div>
<div style="font-size: 0.72rem; color: #9CA3AF; text-transform: uppercase; letter-spacing: 0.06em;">Match Score</div>
</div>
</div>
<div style="margin-top: 14px; display: flex; flex-wrap: wrap; gap: 8px;">
<span style="background: rgba(96, 165, 250, 0.12); border: 1px solid rgba(96, 165, 250, 0.2); color: #60A5FA; padding: 3px 12px; border-radius: 20px; font-size: 0.78rem; font-weight: 600;">🎯 {creator['niche']}</span>
<span style="background: rgba(244, 63, 94, 0.12); border: 1px solid rgba(244, 63, 94, 0.2); color: #F43F5E; padding: 3px 12px; border-radius: 20px; font-size: 0.78rem; font-weight: 600;">📊 {creator['follower_tier']} Tier</span>
<span style="background: rgba(16, 185, 129, 0.12); border: 1px solid rgba(16, 185, 129, 0.2); color: #10B981; padding: 3px 12px; border-radius: 20px; font-size: 0.78rem; font-weight: 600;">📍 {creator['city_base']}</span>
<span style="background: rgba(167, 139, 250, 0.12); border: 1px solid rgba(167, 139, 250, 0.2); color: #C084FC; padding: 3px 12px; border-radius: 20px; font-size: 0.78rem; font-weight: 600;">👥 {creator['audience_age_range']}</span>
</div>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(100px, 1fr)); gap: 12px; margin-top: 20px; background: rgba(0, 0, 0, 0.25); padding: 14px; border-radius: 10px; border: 1px solid rgba(255, 255, 255, 0.05);">
<div style="text-align: center;">
<div style="font-size: 0.75rem; color: #9CA3AF; margin-bottom: 2px;">Audience Fit</div>
<div style="font-size: 1.15rem; font-weight: 700; color: #FFFFFF;">{row['audience_fit']}%</div>
<div style="font-size: 0.65rem; color: #6B7280; font-style: italic;">Gender Split</div>
</div>
<div style="text-align: center; border-left: 1px solid rgba(255, 255, 255, 0.1);">
<div style="font-size: 0.75rem; color: #9CA3AF; margin-bottom: 2px;">Engagement</div>
<div style="font-size: 1.15rem; font-weight: 700; color: #FFFFFF;">{row['engagement_quality']}%</div>
<div style="font-size: 0.65rem; color: #6B7280; font-style: italic;">{creator['avg_engagement_rate_pct']}% ({creator['engagement_quality_flag']})</div>
</div>
<div style="text-align: center; border-left: 1px solid rgba(255, 255, 255, 0.1);">
<div style="font-size: 0.75rem; color: #9CA3AF; margin-bottom: 2px;">Conversion</div>
<div style="font-size: 1.15rem; font-weight: 700; color: #FFFFFF;">{row['conversion_score']}%</div>
<div style="font-size: 0.65rem; color: #6B7280; font-style: italic;">{creator['historical_conversion_rate_pct']}% vs {bench_rate}%</div>
</div>
<div style="text-align: center; border-left: 1px solid rgba(255, 255, 255, 0.1);">
<div style="font-size: 0.75rem; color: #9CA3AF; margin-bottom: 2px;">AI Tone Match</div>
<div style="font-size: 1.15rem; font-weight: 700; color: #FFFFFF;">{row['content_alignment_score']}%</div>
<div style="font-size: 0.65rem; color: #6B7280; font-style: italic;">Gemini Evaluated</div>
</div>
</div>
<div style="margin-top: 16px;">
<div style="font-size: 0.75rem; color: #9CA3AF; margin-bottom: 6px; font-weight: 600; letter-spacing: 0.05em; text-transform: uppercase;">Content Style Tags</div>
<div>{style_tags_html}</div>
</div>
<div style="margin-top: 16px; background: rgba(59, 130, 246, 0.07); border-left: 4px solid #3B82F6; padding: 14px; border-radius: 4px;">
<div style="font-size: 0.75rem; color: #60A5FA; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 5px;">AI Match Rationale</div>
<div style="font-size: 0.88rem; color: #E5E7EB; line-height: 1.45; font-style: italic;">"{row['natural_language_rationale']}"</div>
</div>
<div style="margin-top: 16px; font-size: 0.78rem; color: #9CA3AF;">
<strong>Collaborations:</strong> <span style="color: #D1D5DB;">{past_brands}</span>
</div>
</div>"""
    st.markdown(card_html, unsafe_allow_html=True)

# Expander for all other creators based on math score alone
st.markdown("---")
with st.expander("🔍 View All Creators Ranked by Mathematical Compatibility"):
    # Format the data for clean tabular display
    table_data = []
    for idx, row in math_results_df.iterrows():
        creator = row['creator']
        table_data.append({
            "Rank": idx + 1,
            "Name": creator['creator_name'],
            "Handle": creator['handle'],
            "Niche": creator['niche'],
            "Follower Tier": creator['follower_tier'],
            "Audience Fit Score": f"{row['audience_fit']}%",
            "Engagement Score": f"{row['engagement_quality']}%",
            "Conversion Score": f"{row['conversion_score']}%",
            "Math Compatibility": f"{round(row['math_score'], 2)}%"
        })
    st.dataframe(pd.DataFrame(table_data), use_container_width=True, hide_index=True)
