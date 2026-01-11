"""
Metrics tracking for PriceSurge-X
"""
from prometheus_client import Counter, Histogram, Gauge
from typing import Dict, List
import numpy as np


class PricingMetrics:
    """Track pricing-related metrics"""
    
    # Counters
    predictions_total = Counter(
        'pricing_predictions_total',
        'Total number of pricing predictions'
    )
    
    fairness_violations = Counter(
        'pricing_fairness_violations_total',
        'Total fairness constraint violations',
        ['violation_type']
    )
    
    # Histograms
    price_change_pct = Histogram(
        'pricing_price_change_percent',
        'Distribution of price changes',
        buckets=[-20, -15, -10, -5, 0, 5, 10, 15, 20]
    )
    
    prediction_latency = Histogram(
        'pricing_prediction_latency_seconds',
        'Time taken for price prediction'
    )
    
    # Gauges
    active_products = Gauge(
        'pricing_active_products',
        'Number of products with active pricing'
    )
    
    avg_confidence = Gauge(
        'pricing_avg_confidence',
        'Average prediction confidence'
    )


class FairnessMetrics:
    """Track fairness-related metrics"""
    
    regional_variance = Gauge(
        'pricing_regional_variance',
        'Price variance across regions'
    )
    
    affordability_violations = Counter(
        'pricing_affordability_violations_total',
        'Affordability threshold violations'
    )
    
    price_stability_score = Gauge(
        'pricing_stability_score',
        'Price stability score (0-100)'
    )
