"""
Monitoring and Alerting System
Provides real-time metrics and admin alerts for the AI pipeline.
"""

import time
import json
import logging
from typing import Dict, Any
from transmission_optimizer import get_optimizer
from datetime import datetime

logger = logging.getLogger(__name__)

class MonitoringSystem:
    """
    Monitors AI pipeline performance and alerts administrators of issues.
    """

    def __init__(self, alert_thresholds: Dict[str, float] = None):
        self.alert_thresholds = alert_thresholds or {
            'success_rate': 0.8,  # 80% success rate
            'parsing_rate': 0.9,  # 90% parsing success
            'max_latency': 30.0,  # 30 seconds max latency
            'min_requests_per_hour': 10  # At least 10 requests per hour
        }
        self.alerts = []
        self.last_check = time.time()

    def check_health(self) -> Dict[str, Any]:
        """
        Check system health and return status.

        Returns:
            Dict[str, Any]: Health status with metrics and alerts
        """
        optimizer = get_optimizer()
        metrics = optimizer.get_metrics()

        current_time = time.time()
        time_since_last_check = current_time - self.last_check
        self.last_check = current_time

        # Calculate rates
        success_rate = metrics.get('requests_successful', 0) / max(1, metrics.get('requests_total', 1))
        parsing_rate = metrics.get('parsing_success_rate', 1.0)
        avg_latency = metrics.get('average_latency', 0.0)

        # Check thresholds
        alerts = []

        if success_rate < self.alert_thresholds['success_rate']:
            alerts.append({
                'level': 'CRITICAL',
                'message': f'Success rate too low: {success_rate:.2%} < {self.alert_thresholds["success_rate"]:.0%}',
                'metric': 'success_rate',
                'value': success_rate
            })

        if parsing_rate < self.alert_thresholds['parsing_rate']:
            alerts.append({
                'level': 'WARNING',
                'message': f'Parsing success rate low: {parsing_rate:.2%} < {self.alert_thresholds["parsing_rate"]:.0%}',
                'metric': 'parsing_rate',
                'value': parsing_rate
            })

        if avg_latency > self.alert_thresholds['max_latency']:
            alerts.append({
                'level': 'WARNING',
                'message': f'Average latency too high: {avg_latency:.2f}s > {self.alert_thresholds["max_latency"]}s',
                'metric': 'latency',
                'value': avg_latency
            })

        # Store alerts
        self.alerts.extend(alerts)

        # Keep only recent alerts (last 100)
        if len(self.alerts) > 100:
            self.alerts = self.alerts[-100:]

        health_status = {
            'status': 'HEALTHY' if not any(a['level'] == 'CRITICAL' for a in alerts) else 'CRITICAL',
            'timestamp': datetime.now().isoformat(),
            'metrics': metrics,
            'alerts': alerts[-10:],  # Last 10 alerts
            'thresholds': self.alert_thresholds
        }

        return health_status

    def get_prometheus_metrics(self) -> str:
        """
        Generate Prometheus-compatible metrics output.

        Returns:
            str: Prometheus metrics string
        """
        optimizer = get_optimizer()
        metrics = optimizer.get_metrics()

        prometheus_output = f"""# HELP ai_requests_total Total number of AI requests
# TYPE ai_requests_total counter
ai_requests_total {metrics.get('requests_total', 0)}

# HELP ai_requests_successful Number of successful AI requests
# TYPE ai_requests_successful counter
ai_requests_successful {metrics.get('requests_successful', 0)}

# HELP ai_requests_failed Number of failed AI requests
# TYPE ai_requests_failed counter
ai_requests_failed {metrics.get('requests_failed', 0)}

# HELP ai_parsing_success_rate Rate of successful JSON parsing
# TYPE ai_parsing_success_rate gauge
ai_parsing_success_rate {metrics.get('parsing_success_rate', 0)}

# HELP ai_average_latency Average request latency in seconds
# TYPE ai_average_latency gauge
ai_average_latency {metrics.get('average_latency', 0)}

# HELP ai_compression_ratio Average compression ratio
# TYPE ai_compression_ratio gauge
ai_compression_ratio {metrics.get('compression_ratio', 0)}
"""

        return prometheus_output

    def log_health_report(self):
        """Log a health report to the logger."""
        health = self.check_health()

        logger.info(f"Health Status: {health['status']}")
        logger.info(f"Metrics: {json.dumps(health['metrics'], indent=2)}")

        if health['alerts']:
            logger.warning(f"Active Alerts: {len(health['alerts'])}")
            for alert in health['alerts']:
                logger.warning(f"[{alert['level']}] {alert['message']}")
        else:
            logger.info("No active alerts")

# Global instance
_monitor = MonitoringSystem()

def get_monitor() -> MonitoringSystem:
    """Get the global monitoring system instance."""
    return _monitor

def health_check_endpoint() -> Dict[str, Any]:
    """
    Health check endpoint for web services.

    Returns:
        Dict[str, Any]: Health status for HTTP response
    """
    return get_monitor().check_health()

def prometheus_metrics_endpoint() -> str:
    """
    Prometheus metrics endpoint.

    Returns:
        str: Prometheus metrics
    """
    return get_monitor().get_prometheus_metrics()