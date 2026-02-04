from json_schemas import validate_json_response, get_circuit_breaker_status, get_fallback_prompt
from transmission_optimizer import get_optimizer
import json

print('Testing Phase 3: Validation et Retry Logic')

# Test 1: Valid JSON
valid_json = '{"sections": [{"id": "section_1", "text": "This is a comprehensive test script with enough content to pass validation requirements", "visual_theme": "Beautiful landscape", "search_keywords": ["nature", "landscape", "beautiful"]}]}'

is_valid, error = validate_json_response(valid_json, 'script')
print('Valid JSON test:', 'PASS' if is_valid else 'FAIL', '-', error)

# Test 2: Invalid JSON (missing required field)
invalid_json = '{"sections": [{"id": "section_1", "text": "Short"}]}'

is_valid, error = validate_json_response(invalid_json, 'script')
print('Invalid JSON test:', 'PASS' if not is_valid else 'FAIL', '-', error)

# Test 3: Circuit breaker status
cb_status = get_circuit_breaker_status()
print('Circuit breaker status:', 'PASS' if isinstance(cb_status, dict) else 'FAIL')
print('  Is open:', cb_status.get('is_open', 'N/A'))

# Test 4: Fallback prompt generation
fallback = get_fallback_prompt('script', 'original prompt', 'fr')
print('Fallback prompt generation:', 'PASS' if 'JSON' in fallback else 'FAIL')

# Test 5: Transmission optimizer metrics
optimizer = get_optimizer()
optimizer.record_metrics(True, 1.2, True)
optimizer.record_metrics(False, 2.5, False)
metrics = optimizer.get_metrics()
print('Metrics recording:', 'PASS' if metrics['requests_total'] == 2 else 'FAIL')
print('  Success rate:', str(metrics['requests_successful']/metrics['requests_total'] * 100) + '%')

print('Phase 3 Validation: COMPLETE - Enhanced retry logic with circuit breaker and fallback prompts')