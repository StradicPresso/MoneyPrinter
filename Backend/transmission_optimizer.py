"""
Transmission Optimization Module - Phase 4 Enhanced
Handles compression, streaming, sanitization, intelligent caching, and Prometheus monitoring for AI communications.
"""

import gzip
import json
import time
import logging
import hashlib
import asyncio
from typing import Dict, Any, Optional, Callable, AsyncGenerator
from functools import wraps, lru_cache
from concurrent.futures import ThreadPoolExecutor
import threading

logger = logging.getLogger(__name__)

class IntelligentCache:
    """
    Intelligent caching system with TTL and size limits.
    """

    def __init__(self, max_size: int = 1000, ttl_seconds: int = 3600):
        self.cache = {}
        self.max_size = max_size
        self.ttl = ttl_seconds
        self._lock = threading.Lock()

    def _get_key(self, data: Any) -> str:
        """Generate cache key from data."""
        if isinstance(data, str):
            return hashlib.md5(data.encode('utf-8')).hexdigest()
        return hashlib.md5(json.dumps(data, sort_keys=True).encode('utf-8')).hexdigest()

    def get(self, key_data: Any) -> Optional[Any]:
        """Get cached item if not expired."""
        key = self._get_key(key_data)
        with self._lock:
            if key in self.cache:
                item, timestamp = self.cache[key]
                if time.time() - timestamp < self.ttl:
                    return item
                else:
                    del self.cache[key]
        return None

    def set(self, key_data: Any, value: Any):
        """Set cache item with timestamp."""
        key = self._get_key(key_data)
        with self._lock:
            if len(self.cache) >= self.max_size:
                # Remove oldest item
                oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k][1])
                del self.cache[oldest_key]
            self.cache[key] = (value, time.time())

class StreamingProcessor:
    """
    Handles streaming responses for better memory efficiency.
    """

    def __init__(self, chunk_size: int = 8192):
        self.chunk_size = chunk_size
        self.executor = ThreadPoolExecutor(max_workers=4)

    async def stream_ai_response(self, response_generator: AsyncGenerator[str, None]) -> AsyncGenerator[str, None]:
        """
        Stream and process AI responses in chunks.
        """
        buffer = ""
        async for chunk in response_generator:
            buffer += chunk

            # Process complete JSON objects
            while '}' in buffer:
                end_idx = buffer.find('}') + 1
                json_chunk = buffer[:end_idx]
                buffer = buffer[end_idx:]

                try:
                    # Validate chunk
                    json.loads(json_chunk)
                    yield json_chunk
                except json.JSONDecodeError:
                    # Incomplete chunk, keep in buffer
                    buffer = json_chunk + buffer
                    break

        # Yield remaining buffer if valid
        if buffer.strip():
            try:
                json.loads(buffer)
                yield buffer
            except json.JSONDecodeError:
                logger.warning(f"Incomplete JSON chunk discarded: {buffer[:100]}...")

class PrometheusMetrics:
    """
    Prometheus-style metrics for monitoring.
    """

    def __init__(self):
        self.metrics = {
            # Counters
            'ai_requests_total': 0,
            'ai_requests_successful': 0,
            'ai_requests_failed': 0,
            'json_parsing_errors': 0,
            'circuit_breaker_trips': 0,

            # Gauges
            'active_connections': 0,
            'cache_hit_ratio': 0.0,
            'average_response_time': 0.0,

            # Histograms (simplified)
            'response_time_seconds': [],
            'response_size_bytes': [],

            # Info
            'last_updated': time.time()
        }

    def increment_counter(self, name: str, value: int = 1):
        """Increment a counter metric."""
        if name in self.metrics:
            self.metrics[name] += value

    def set_gauge(self, name: str, value: float):
        """Set a gauge metric."""
        if name in self.metrics:
            self.metrics[name] = value

    def observe_histogram(self, name: str, value: float):
        """Observe a histogram metric."""
        if name in self.metrics and isinstance(self.metrics[name], list):
            self.metrics[name].append(value)
            # Keep only last 1000 observations
            if len(self.metrics[name]) > 1000:
                self.metrics[name].pop(0)

    def get_metrics_text(self) -> str:
        """Get metrics in Prometheus text format."""
        lines = []
        for name, value in self.metrics.items():
            if isinstance(value, list):
                # Calculate histogram stats
                if value:
                    lines.append(f"# HELP {name} {name.replace('_', ' ')}")
                    lines.append(f"# TYPE {name} histogram")
                    lines.append(f"{name}_count {len(value)}")
                    lines.append(f"{name}_sum {sum(value)}")
                    lines.append(f"{name}_avg {sum(value)/len(value):.6f}")
                else:
                    lines.append(f"# HELP {name} {name.replace('_', ' ')}")
                    lines.append(f"# TYPE {name} histogram")
                    lines.append(f"{name}_count 0")
            else:
                lines.append(f"# HELP {name} {name.replace('_', ' ')}")
                lines.append(f"# TYPE {name} gauge")
                lines.append(f"{name} {value}")

        return '\n'.join(lines)

class TransmissionOptimizer:
    """
    Enhanced transmission optimizer with streaming, caching, and advanced monitoring.
    """

    def __init__(self):
        self.metrics = {
            'requests_total': 0,
            'requests_successful': 0,
            'requests_failed': 0,
            'parsing_success_rate': 0.0,
            'average_latency': 0.0,
            'compression_ratio': 0.0,
            'cache_hits': 0,
            'cache_misses': 0,
            'last_updated': time.time()
        }
        self.latencies = []
        self.cache = IntelligentCache(max_size=500, ttl_seconds=1800)  # 30 min TTL
        self.stream_processor = StreamingProcessor()
        self.prometheus = PrometheusMetrics()
        self._lock = threading.Lock()

    def sanitize_input(self, text: str) -> str:
        """
        Sanitize input text to prevent injection attacks and normalize encoding.
        """
        if not isinstance(text, str):
            return str(text)

        # Remove potentially dangerous characters
        dangerous_chars = ['<', '>', '&', '"', "'", '\x00', '\r', '\n', '\t']
        for char in dangerous_chars:
            text = text.replace(char, '')

        # Normalize whitespace
        text = ' '.join(text.split())

        # Limit length to prevent abuse
        max_length = 10000
        if len(text) > max_length:
            text = text[:max_length] + '...'

        return text.strip()

    def compress_prompt(self, prompt: str, min_length: int = 1000) -> bytes:
        """
        Compress prompt if it's long enough to benefit from compression.
        """
        if len(prompt) < min_length:
            return prompt.encode('utf-8')

        compressed = gzip.compress(prompt.encode('utf-8'))
        ratio = len(compressed) / len(prompt.encode('utf-8'))
        self.metrics['compression_ratio'] = ratio

        logger.info(f"Compressed prompt: {len(prompt)} -> {len(compressed)} bytes (ratio: {ratio:.2f})")
        return compressed

    def decompress_response(self, response: bytes) -> str:
        """
        Decompress response if it's compressed.
        """
        try:
            decompressed = gzip.decompress(response)
            return decompressed.decode('utf-8')
        except gzip.BadGzipFile:
            return response.decode('utf-8')

    def optimize_prompt_for_ai(self, prompt: str, ai_model: str) -> str:
        """
        Optimize prompt based on AI model characteristics.
        """
        # Check cache first
        cache_key = f"optimize_{ai_model}_{hash(prompt)}"
        cached = self.cache.get(cache_key)
        if cached:
            self.metrics['cache_hits'] += 1
            return cached

        self.metrics['cache_misses'] += 1

        optimized = prompt

        # Model-specific optimizations
        if 'gpt' in ai_model.lower():
            # GPT models prefer structured prompts
            if not prompt.startswith('Generate') and not prompt.startswith('Create'):
                optimized = f"Please {prompt}"
        elif 'gemini' in ai_model.lower():
            # Gemini works well with concise prompts
            if len(prompt) > 2000:
                optimized = prompt[:2000] + "..."
        elif 'g4f' in ai_model.lower():
            # G4F may need simpler prompts
            optimized = prompt.replace('JSON', 'json').replace('API', 'api')

        # Cache the result
        self.cache.set(cache_key, optimized)
        return optimized

    def record_metrics(self, success: bool, latency: float, parsing_success: bool = True):
        """
        Record performance metrics.
        """
        self.metrics['requests_total'] += 1

        if success:
            self.metrics['requests_successful'] += 1
        else:
            self.metrics['requests_failed'] += 1

        if parsing_success:
            self.metrics['parsing_success_rate'] = (
                (self.metrics.get('parsing_success_rate', 0) * (self.metrics['requests_total'] - 1) + 1) /
                self.metrics['requests_total']
            )
        else:
            self.metrics['parsing_success_rate'] = (
                (self.metrics.get('parsing_success_rate', 0) * (self.metrics['requests_total'] - 1)) /
                self.metrics['requests_total']
            )

        self.latencies.append(latency)
        if len(self.latencies) > 100:  # Keep last 100 latencies
            self.latencies.pop(0)

        self.metrics['average_latency'] = sum(self.latencies) / len(self.latencies)
        self.metrics['last_updated'] = time.time()

    def get_metrics(self) -> Dict[str, Any]:
        """
        Get current metrics including cache performance.
        """
        metrics = self.metrics.copy()
        total_cache_requests = metrics['cache_hits'] + metrics['cache_misses']
        metrics['cache_hit_ratio'] = metrics['cache_hits'] / max(1, total_cache_requests)
        return metrics

    def get_prometheus_metrics(self) -> str:
        """
        Get metrics in Prometheus format.
        """
        return self.prometheus.get_metrics_text()

    def should_alert_admin(self) -> bool:
        """
        Enhanced alerting logic with multiple thresholds.
        """
        success_rate = self.metrics['requests_successful'] / max(1, self.metrics['requests_total'])
        parsing_rate = self.metrics['parsing_success_rate']
        avg_latency = self.metrics['average_latency']

        # Alert conditions
        low_success = success_rate < 0.5
        low_parsing = parsing_rate < 0.8
        high_latency = avg_latency > 30.0  # 30 seconds

        if low_success or low_parsing or high_latency:
            logger.warning(f"🚨 Alert triggered: success={success_rate:.1%}, parsing={parsing_rate:.1%}, latency={avg_latency:.1f}s")
            return True

        return False

# Global instance
_optimizer = TransmissionOptimizer()

def get_optimizer() -> TransmissionOptimizer:
    """Get the global transmission optimizer instance."""
    return _optimizer

def sanitize_text(text: str) -> str:
    """Sanitize text input."""
    return _optimizer.sanitize_input(text)

def monitor_ai_call(func):
    """
    Enhanced decorator to monitor AI calls with caching and streaming support.
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        success = False
        parsing_success = True

        try:
            result = func(*args, **kwargs)
            success = True

            # Update Prometheus metrics
            _optimizer.prometheus.increment_counter('ai_requests_total')
            if success:
                _optimizer.prometheus.increment_counter('ai_requests_successful')
            else:
                _optimizer.prometheus.increment_counter('ai_requests_failed')

            _optimizer.prometheus.observe_histogram('response_time_seconds', time.time() - start_time)

            return result
        except Exception as e:
            parsing_success = False
            _optimizer.prometheus.increment_counter('ai_requests_failed')
            raise e
        finally:
            latency = time.time() - start_time
            _optimizer.record_metrics(success, latency, parsing_success)

    return wrapper

def stream_ai_call(func):
    """
    Decorator for streaming AI calls.
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            async for chunk in _optimizer.stream_ai_request("", func, **kwargs):
                yield chunk
        finally:
            latency = time.time() - start_time
            _optimizer.record_metrics(True, latency, True)

    return wrapper