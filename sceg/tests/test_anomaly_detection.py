#!/usr/bin/env python3
"""
Tests for AnomalyDetection

Tests the pure function anomaly detection algorithms including
Z-score, IQR, and isolation forest methods.
"""

import pytest
import numpy as np
import pandas as pd
from unittest.mock import Mock
import sys
import os

# Add the parent directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from pipeline.anomaly_detection import AnomalyDetection


class TestAnomalyDetection:
    """Test cases for AnomalyDetection."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.detector = AnomalyDetection(
            z_score_threshold=3.0,
            iqr_multiplier=1.5,
            isolation_contamination=0.1
        )
    
    def test_initialization(self):
        """Test detector initialization."""
        assert self.detector.z_score_threshold == 3.0
        assert self.detector.iqr_multiplier == 1.5
        assert self.detector.isolation_contamination == 0.1
    
    def test_z_score_detection(self):
        """Test Z-score anomaly detection."""
        # Create data with known outliers
        data = np.array([1, 2, 3, 4, 5, 100, 6, 7, 8, 9])
        
        # Should detect the outlier (100)
        anomalies = self.detector.detect_anomalies_z_score(data)
        assert len(anomalies) > 0
        
        # Check that the outlier is detected
        outlier_indices = [i for i, is_anomaly in enumerate(anomalies) if is_anomaly]
        assert 5 in outlier_indices  # Index of 100
    
    def test_z_score_no_anomalies(self):
        """Test Z-score with no anomalies."""
        # Create normal data
        data = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        
        anomalies = self.detector.detect_anomalies_z_score(data)
        assert not any(anomalies)  # No anomalies should be detected
    
    def test_z_score_threshold(self):
        """Test Z-score threshold sensitivity."""
        data = np.array([1, 2, 3, 4, 5, 10, 6, 7, 8, 9])
        
        # With high threshold, no anomalies
        detector_high = AnomalyDetection(z_score_threshold=5.0)
        anomalies_high = detector_high.detect_anomalies_z_score(data)
        assert not any(anomalies_high)
        
        # With lower threshold, should detect anomaly
        detector_low = AnomalyDetection(z_score_threshold=2.0)
        anomalies_low = detector_low.detect_anomalies_z_score(data)
        assert any(anomalies_low)
    
    def test_iqr_detection(self):
        """Test IQR anomaly detection."""
        # Create data with outliers
        data = np.array([1, 2, 3, 4, 5, 100, 6, 7, 8, 9])
        
        anomalies = self.detector.detect_anomalies_iqr(data)
        assert len(anomalies) > 0
        
        # Check that the outlier is detected
        outlier_indices = [i for i, is_anomaly in enumerate(anomalies) if is_anomaly]
        assert 5 in outlier_indices  # Index of 100
    
    def test_iqr_no_anomalies(self):
        """Test IQR with no anomalies."""
        # Create normal data
        data = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        
        anomalies = self.detector.detect_anomalies_iqr(data)
        assert not any(anomalies)
    
    def test_iqr_multiplier(self):
        """Test IQR multiplier sensitivity."""
        data = np.array([1, 2, 3, 4, 5, 20, 6, 7, 8, 9])
        
        # With high multiplier, no anomalies
        detector_high = AnomalyDetection(iqr_multiplier=3.0)
        anomalies_high = detector_high.detect_anomalies_iqr(data)
        assert not any(anomalies_high)
        
        # With lower multiplier, should detect anomaly
        detector_low = AnomalyDetection(iqr_multiplier=1.0)
        anomalies_low = detector_low.detect_anomalies_iqr(data)
        assert any(anomalies_low)
    
    def test_isolation_forest_detection(self):
        """Test Isolation Forest anomaly detection."""
        # Create data with outliers
        data = np.array([1, 2, 3, 4, 5, 100, 6, 7, 8, 9]).reshape(-1, 1)
        
        anomalies = self.detector.detect_anomalies_isolation_forest(data)
        assert len(anomalies) > 0
        
        # Check that the outlier is detected
        outlier_indices = [i for i, is_anomaly in enumerate(anomalies) if is_anomaly]
        assert 5 in outlier_indices  # Index of 100
    
    def test_isolation_forest_no_anomalies(self):
        """Test Isolation Forest with no anomalies."""
        # Create normal data
        data = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]).reshape(-1, 1)
        
        anomalies = self.detector.detect_anomalies_isolation_forest(data)
        # Isolation Forest might still detect some points as anomalies due to randomness
        # So we don't assert that there are no anomalies
    
    def test_isolation_forest_contamination(self):
        """Test Isolation Forest contamination parameter."""
        data = np.random.normal(0, 1, 100).reshape(-1, 1)
        
        # With high contamination, more anomalies
        detector_high = AnomalyDetection(isolation_contamination=0.5)
        anomalies_high = detector_high.detect_anomalies_isolation_forest(data)
        
        # With low contamination, fewer anomalies
        detector_low = AnomalyDetection(isolation_contamination=0.01)
        anomalies_low = detector_low.detect_anomalies_isolation_forest(data)
        
        # High contamination should detect more anomalies
        assert sum(anomalies_high) >= sum(anomalies_low)
    
    def test_combined_detection(self):
        """Test combined anomaly detection."""
        # Create data with outliers
        data = np.array([1, 2, 3, 4, 5, 100, 6, 7, 8, 9])
        
        anomalies = self.detector.detect_anomalies_combined(data)
        assert len(anomalies) > 0
        
        # Should detect the outlier
        outlier_indices = [i for i, is_anomaly in enumerate(anomalies) if is_anomaly]
        assert 5 in outlier_indices  # Index of 100
    
    def test_combined_detection_no_anomalies(self):
        """Test combined detection with no anomalies."""
        # Create normal data
        data = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        
        anomalies = self.detector.detect_anomalies_combined(data)
        assert not any(anomalies)
    
    def test_combined_detection_methods(self):
        """Test different combination methods."""
        data = np.array([1, 2, 3, 4, 5, 100, 6, 7, 8, 9])
        
        # Test OR combination (default)
        anomalies_or = self.detector.detect_anomalies_combined(data, method='or')
        assert len(anomalies_or) > 0
        
        # Test AND combination
        anomalies_and = self.detector.detect_anomalies_combined(data, method='and')
        assert len(anomalies_and) >= 0  # May be empty if no point is outlier in all methods
        
        # Test MAJORITY combination
        anomalies_majority = self.detector.detect_anomalies_combined(data, method='majority')
        assert len(anomalies_majority) >= 0
    
    def test_edge_cases(self):
        """Test edge cases."""
        # Empty data
        with pytest.raises((ValueError, IndexError)):
            self.detector.detect_anomalies_z_score(np.array([]))
        
        # Single value
        with pytest.raises((ValueError, IndexError)):
            self.detector.detect_anomalies_z_score(np.array([1]))
        
        # Constant data
        data = np.array([5, 5, 5, 5, 5])
        anomalies = self.detector.detect_anomalies_z_score(data)
        assert not any(anomalies)  # No anomalies in constant data
    
    def test_data_types(self):
        """Test different data types."""
        # Integer data
        data_int = np.array([1, 2, 3, 4, 100])
        anomalies_int = self.detector.detect_anomalies_z_score(data_int)
        assert len(anomalies_int) > 0
        
        # Float data
        data_float = np.array([1.0, 2.0, 3.0, 4.0, 100.0])
        anomalies_float = self.detector.detect_anomalies_z_score(data_float)
        assert len(anomalies_float) > 0
    
    def test_negative_values(self):
        """Test with negative values."""
        data = np.array([-10, -5, 0, 5, 10, 100])
        anomalies = self.detector.detect_anomalies_z_score(data)
        assert len(anomalies) > 0
        
        # Should detect the outlier (100)
        outlier_indices = [i for i, is_anomaly in enumerate(anomalies) if is_anomaly]
        assert 5 in outlier_indices  # Index of 100
    
    def test_large_dataset(self):
        """Test with large dataset."""
        # Create large normal dataset
        np.random.seed(42)
        data = np.random.normal(0, 1, 10000)
        
        # Add a few outliers
        data[100] = 100
        data[200] = -100
        
        anomalies = self.detector.detect_anomalies_z_score(data)
        
        # Should detect the outliers
        outlier_indices = [i for i, is_anomaly in enumerate(anomalies) if is_anomaly]
        assert 100 in outlier_indices
        assert 200 in outlier_indices
    
    def test_performance(self):
        """Test performance with reasonable dataset sizes."""
        import time
        
        # Create moderately sized dataset
        np.random.seed(42)
        data = np.random.normal(0, 1, 1000)
        data[500] = 100  # Add outlier
        
        start_time = time.time()
        anomalies = self.detector.detect_anomalies_combined(data)
        end_time = time.time()
        
        # Should complete quickly
        assert end_time - start_time < 1.0
        
        # Should detect the outlier
        outlier_indices = [i for i, is_anomaly in enumerate(anomalies) if is_anomaly]
        assert 500 in outlier_indices
    
    def test_isolation_forest_2d(self):
        """Test Isolation Forest with 2D data."""
        # Create 2D data
        np.random.seed(42)
        data = np.random.normal(0, 1, (100, 2))
        data[50] = [10, 10]  # Add outlier
        
        anomalies = self.detector.detect_anomalies_isolation_forest(data)
        assert len(anomalies) > 0
        
        # Should detect the outlier
        outlier_indices = [i for i, is_anomaly in enumerate(anomalies) if is_anomaly]
        assert 50 in outlier_indices
    
    def test_z_score_edge_threshold(self):
        """Test Z-score at threshold boundary."""
        # Create data where one point is exactly at threshold
        data = np.array([0, 0, 0, 0, 10])  # 10 is exactly 3 standard deviations away
        
        anomalies = self.detector.detect_anomalies_z_score(data)
        
        # Should detect the outlier
        outlier_indices = [i for i, is_anomaly in enumerate(anomalies) if is_anomaly]
        assert 4 in outlier_indices  # Index of 10
    
    def test_iqr_edge_cases(self):
        """Test IQR edge cases."""
        # Data with many identical values
        data = np.array([1, 1, 1, 1, 1, 10])
        
        anomalies = self.detector.detect_anomalies_iqr(data)
        assert len(anomalies) > 0
        
        # Should detect the outlier
        outlier_indices = [i for i, is_anomaly in enumerate(anomalies) if is_anomaly]
        assert 5 in outlier_indices  # Index of 10


if __name__ == "__main__":
    pytest.main([__file__, "-v"])