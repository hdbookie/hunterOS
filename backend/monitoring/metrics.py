"""
Metrics module for HunterOS
Prometheus metrics for monitoring
"""

from prometheus_client import Counter, Histogram, Gauge
import time

# Define metrics
request_count = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint'])
request_duration = Histogram('http_request_duration_seconds', 'HTTP request duration', ['method', 'endpoint'])
active_connections = Gauge('websocket_connections_active', 'Active WebSocket connections')
agent_executions = Counter('agent_executions_total', 'Total agent executions', ['agent'])
memory_operations = Counter('memory_operations_total', 'Total memory operations', ['operation'])

def setup_metrics():
    """Initialize metrics collectors"""
    # Set initial values
    active_connections.set(0)
    
    # Any other initialization
    print("📊 Metrics initialized")