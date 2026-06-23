import os
import json
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

# Define target Pydantic schema for structured output from Gemini
class ContentAlignmentResult(BaseModel):
    content_alignment_score: float = Field(
        ...,
        description="A number between 0 and 100 representing how well the creator's style aligns with the brand's tone tags."
    )
    natural_language_rationale: str = Field(
        ...,
        description="A short, one-sentence explanation of why they match or mismatch (e.g., 'The creator's data-driven style clashes with the brand's soft aesthetic.')."
    )

def evaluate_content_alignment(brand_tone_tags, creator_style_tags):
    """
    Evaluates how well a creator's content style tags match a brand's tone tags.
    Uses the official google-genai SDK to request structured JSON output from Gemini.
    
    If the GEMINI_API_KEY environment variable is missing or the API call fails,
    returns a fallback dict gracefully.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
        
    try:
        # Initialize the GenAI Client with the provided API key
        client = genai.Client(api_key=api_key)
        
        prompt = f"""
        You are a marketing expert. Evaluate how well the creator's content style aligns with the brand's tone.

        Brand Tone Tags: {brand_tone_tags}
        Creator Content Style Tags: {creator_style_tags}

        Compare the brand's brand_tone_tags against the creator's content_style_tags.
        Determine a content alignment score between 0 and 100, where 100 is a perfect match/harmony, and 0 is complete contradiction/mismatch.
        Provide a short, one-sentence explanation of why they match or mismatch (e.g., 'The creator's data-driven style clashes with the brand's soft aesthetic.').
        """
        
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ContentAlignmentResult,
                temperature=0.2,
            ),
        )
        
        # Load and return the structured result
        result_dict = json.loads(response.text)
        return {
            "content_alignment_score": float(result_dict.get("content_alignment_score", 50.0)),
            "natural_language_rationale": str(result_dict.get("natural_language_rationale", ""))
        }
        
    except Exception as e:
        return {
            "content_alignment_score": 50.0,
            "natural_language_rationale": f"Fallback: Exception occurred while calling Gemini API: {str(e)}"
        }

if __name__ == "__main__":
    print("Testing evaluate_content_alignment function...")
    
    # Test case 1: Good alignment
    brand_tags_1 = "Soft & Aesthetic, Premium"
    creator_tags_1 = "Premium, Soft & Aesthetic"
    print(f"\nTest 1 (Expected Match):")
    print(f"  Brand: {brand_tags_1}")
    print(f"  Creator: {creator_tags_1}")
    res1 = evaluate_content_alignment(brand_tags_1, creator_tags_1)
    print(f"  Result: {res1}")
    
    # Test case 2: Clashing alignment
    brand_tags_2 = "Soft & Aesthetic, Premium"
    creator_tags_2 = "Humor-driven, Bold & Loud"
    print(f"\nTest 2 (Expected Clashing/Low Match):")
    print(f"  Brand: {brand_tags_2}")
    print(f"  Creator: {creator_tags_2}")
    res2 = evaluate_content_alignment(brand_tags_2, creator_tags_2)
    print(f"  Result: {res2}")
