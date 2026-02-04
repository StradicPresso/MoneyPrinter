from gpt import generate_structured_script, get_section_specific_search_terms, generate_metadata
from json_schemas import get_circuit_breaker_status
import time

def test_retry_logic():
    print('Testing Enhanced Retry Logic in GPT Functions')

    # Test 1: Script generation with retry
    print('\n1. Testing script generation with retry...')
    try:
        script = generate_structured_script(
            video_subject="Test video about technology",
            paragraph_number=3,
            ai_model="g4f",
            voice="en_us_001",
            customPrompt="",
            video_duration=120,
            script_language="en"
        )
        print('   Script generation: PASS' if script else '   Script generation: FAIL')
        if script:
            print(f'   Generated {len(script.get("sections", []))} sections')
    except Exception as e:
        print(f'   Script generation: FAIL - {str(e)}')

    # Test 2: Search terms generation with retry
    print('\n2. Testing search terms generation with retry...')
    try:
        # First create a script to get search terms for
        script = generate_structured_script(
            video_subject="Beautiful sunset",
            paragraph_number=2,
            ai_model="g4f",
            voice="en_us_001",
            customPrompt="",
            video_duration=60,
            script_language="en"
        )
        if script:
            search_terms = get_section_specific_search_terms(script, "g4f")
            print('   Search terms generation: PASS' if search_terms else '   Search terms generation: FAIL')
            if search_terms:
                first_section_terms = list(search_terms.values())[0] if search_terms else []
                print(f'   Generated terms for first section: {first_section_terms[:3] if first_section_terms else []}...')
        else:
            print('   Search terms generation: FAIL - Could not generate script first')
    except Exception as e:
        print(f'   Search terms generation: FAIL - {str(e)}')

    # Test 3: Metadata generation with retry
    print('\n3. Testing metadata generation with retry...')
    try:
        metadata = generate_metadata(
            video_subject="AI Technology",
            script="This is a test script about artificial intelligence and its applications in modern technology.",
            ai_model="g4f"
        )
        print('   Metadata generation: PASS' if metadata else '   Metadata generation: FAIL')
        if metadata:
            title, description, keywords = metadata
            print(f'   Title: {title[:50]}...' if title else '   Title: N/A')
    except Exception as e:
        print(f'   Metadata generation: FAIL - {str(e)}')

    # Test 4: Circuit breaker status after retries
    print('\n4. Checking circuit breaker status after tests...')
    cb_status = get_circuit_breaker_status()
    print(f'   Circuit breaker open: {cb_status["is_open"]}')
    print(f'   Recent attempts: {cb_status["recent_attempts"]}')
    print(f'   Failure rate: {cb_status["failure_rate"]:.1%}')

    print('\nEnhanced Retry Logic Test: COMPLETE')

if __name__ == "__main__":
    test_retry_logic()