#!/usr/bin/env python3
"""
Energy Forecast Module

Implements lightweight forecasting for campus energy consumption using
rolling-window linear regression and AR(1) models. Designed for streaming updates
and minimal resource usage.
"""

import asyncio
import logging
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
import numpy as np
from sklearn.linear_model import SGDRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
import pickle
import os
from pathlib import Path

@dataclass
class ForecastResult:
    """Result of energy forecasting."""
    timestamp: str
    predicted_power_w: float
    confidence_interval: Tuple[float, float]  # (lower, upper)
    peak_time_prediction: Optional[str]  # ISO timestamp of predicted peak
    model_accuracy: float  # R² or similar metric
    metadata: Dict[str, Any]

class EnergyForecaster:
    """
    Lightweight energy forecaster for streaming data.
    
    Features:
    - Rolling window linear regression with SGD for online learning
    - AR(1) fallback model
    - Confidence intervals via rolling statistics
    - Peak time prediction
    """
    
    def __init__(
        self,
        window_size: int = 100,
        prediction_horizon: int = 10,  # Predict next 10 readings
        retrain_interval: int = 50,    # Retrain every N samples
        model_path: str = "data/energy_model.pkl"
    ):
        """
        Initialize the forecaster.
        
        Args:
            window_size: Size of rolling window for training
            prediction_horizon: Number of steps to predict ahead
            retrain_interval: How often to retrain the model
            model_path: Path to save/load model
        """
        self.window_size = window_size
        self.prediction_horizon = prediction_horizon
        self.retrain_interval = retrain_interval
        self.model_path = Path(model_path)
        
        # Data storage
        self.power_history: List[float] = []
        self.timestamp_history: List[datetime] = []
        self.sample_count = 0
        
        # Models
        self.linear_model = Pipeline([
            ('scaler', StandardScaler()),
            ('regressor', SGDRegressor(
                learning_rate='adaptive',
                eta0=0.01,
                max_iter=1000,
                tol=1e-3
            ))
        ])
        self.ar_model_params: Optional[Tuple[float, float]] = None  # (phi, sigma)
        
        # Training state
        self.needs_retrain = True
        self.last_retrain = 0
        
        # Create model directory
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        
    def add_sample(self, power_w: float, timestamp: Optional[datetime] = None):
        """
        Add a new power sample to the forecaster.
        
        Args:
            power_w: Power consumption in watts
            timestamp: Optional timestamp (defaults to now)
        """
        if timestamp is None:
            timestamp = datetime.utcnow()
            
        self.power_history.append(power_w)
        self.timestamp_history.append(timestamp)
        self.sample_count += 1
        
        # Maintain rolling window
        if len(self.power_history) > self.window_size:
            self.power_history.pop(0)
            self.timestamp_history.pop(0)
            
        # Schedule retraining
        if self.sample_count - self.last_retrain >= self.retrain_interval:
            self.needs_retrain = True
            
    def _prepare_features(self, history: List[float]) -> np.ndarray:
        """
        Prepare features for linear regression.
        
        Features:
        - Lagged values (t-1, t-2, t-3)
        - Rolling mean
        - Rolling std
        - Time of day (hour)
        """
        if len(history) < 5:
            return np.array([[0, 0, 0, 0, 0]])  # Placeholder
            
        # Lagged features
        lag1 = history[-1] if len(history) >= 1 else 0
        lag2 = history[-2] if len(history) >= 2 else 0
        lag3 = history[-3] if len(history) >= 3 else 0
        
        # Rolling statistics
        window = min(10, len(history))
        rolling_mean = np.mean(history[-window:])
        rolling_std = np.std(history[-window:])
        
        # Time features
        current_time = self.timestamp_history[-1] if self.timestamp_history else datetime.utcnow()
        hour_of_day = current_time.hour
        
        return np.array([[lag1, lag2, lag3, rolling_mean, hour_of_day]])
    
    def _fit_linear_model(self):
        """Fit the linear regression model."""
        if len(self.power_history) < 10:
            return
            
        X, y = [], []
        
        # Create training data
        for i in range(5, len(self.power_history)):
            features = self._prepare_features(self.power_history[:i])
            target = self.power_history[i]
            
            X.append(features[0])
            y.append(target)
            
        if len(X) < 5:
            return
            
        X = np.array(X)
        y = np.array(y)
        
        try:
            # Partial fit for online learning
            if self.needs_retrain:
                self.linear_model.fit(X, y)
                self.needs_retrain = False
                self.last_retrain = self.sample_count
            else:
                self.linear_model.partial_fit(X, y)
                
            logging.info(f"Linear model trained on {len(X)} samples")
        except Exception as e:
            logging.error(f"Error training linear model: {e}")
    
    def _fit_ar_model(self):
        """Fit AR(1) model as fallback."""
        if len(self.power_history) < 10:
            return
            
        # AR(1): X_t = phi * X_{t-1} + epsilon
        y = np.array(self.power_history[1:])
        X = np.array(self.power_history[:-1])
        
        # Linear regression to estimate phi
        if np.var(X) > 0:
            phi = np.cov(X, y)[0, 1] / np.var(X)
            residuals = y - phi * X
            sigma = np.std(residuals)
            
            self.ar_model_params = (phi, sigma)
            logging.info(f"AR(1) model fitted: phi={phi:.3f}, sigma={sigma:.3f}")
    
    def _calculate_confidence_interval(self, prediction: float, history: List[float]) -> Tuple[float, float]:
        """Calculate confidence interval based on recent prediction errors."""
        if len(history) < 10:
            # Wide interval for limited data
            return (prediction * 0.5, prediction * 1.5)
            
        # Use rolling standard deviation of recent values
        window = min(20, len(history))
        recent_std = np.std(history[-window:])
        
        # 95% confidence interval approximation
        margin = 1.96 * recent_std
        
        return (max(0, prediction - margin), prediction + margin)
    
    def predict(self, steps_ahead: Optional[int] = None) -> Optional[ForecastResult]:
        """
        Generate energy forecast.
        
        Args:
            steps_ahead: Number of steps to predict (defaults to prediction_horizon)
            
        Returns:
            ForecastResult or None if insufficient data
        """
        if not self.power_history:
            return None
            
        if steps_ahead is None:
            steps_ahead = self.prediction_horizon
            
        # Retrain models if needed
        if self.needs_retrain:
            self._fit_linear_model()
            self._fit_ar_model()
            
        current_time = datetime.utcnow()
        predictions = []
        
        # Generate multi-step forecast
        temp_history = self.power_history.copy()
        
        for step in range(steps_ahead):
            # Try linear model first
            if self.linear_model is not None:
                try:
                    features = self._prepare_features(temp_history)
                    pred = self.linear_model.predict(features)[0]
                except:
                    pred = None
            else:
                pred = None
                
            # Fallback to AR(1) model
            if pred is None and self.ar_model_params is not None:
                phi, sigma = self.ar_model_params
                last_value = temp_history[-1] if temp_history else 0
                pred = phi * last_value
                
            # Fallback to naive prediction
            if pred is None:
                pred = temp_history[-1] if temp_history else 0
                
            predictions.append(pred)
            temp_history.append(pred)  # Use prediction for next step
            
        # Calculate final prediction and confidence
        final_prediction = predictions[-1] if predictions else 0
        confidence_interval = self._calculate_confidence_interval(final_prediction, self.power_history)
        
        # Predict peak time (simple heuristic: highest predicted value)
        peak_idx = np.argmax(predictions) if predictions else 0
        peak_time = (current_time + timedelta(minutes=peak_idx)).isoformat()
        
        # Calculate model accuracy (R² on recent predictions)
        accuracy = self._calculate_model_accuracy()
        
        return ForecastResult(
            timestamp=current_time.isoformat(),
            predicted_power_w=final_prediction,
            confidence_interval=confidence_interval,
            peak_time_prediction=peak_time,
            model_accuracy=accuracy,
            metadata={
                "steps_ahead": steps_ahead,
                "model_used": "linear" if self.linear_model is not None else "ar",
                "history_length": len(self.power_history)
            }
        )
    
    def _calculate_model_accuracy(self) -> float:
        """Calculate model accuracy using recent predictions."""
        if len(self.power_history) < 20:
            return 0.0
            
        # Use last 10 samples for validation
        validation_size = min(10, len(self.power_history) // 2)
        validation_data = self.power_history[-validation_size:]
        
        # Generate predictions for validation
        predictions = []
        for i in range(len(validation_data) - 1):
            temp_history = self.power_history[:-(validation_size-i)]
            if temp_history:
                try:
                    features = self._prepare_features(temp_history)
                    pred = self.linear_model.predict(features)[0]
                    predictions.append(pred)
                except:
                    predictions.append(temp_history[-1])
        
        if not predictions:
            return 0.0
            
        # Calculate R²
        actual = validation_data[1:len(predictions)+1]
        if len(actual) != len(predictions):
            return 0.0
            
        actual = np.array(actual)
        pred = np.array(predictions)
        
        ss_res = np.sum((actual - pred) ** 2)
        ss_tot = np.sum((actual - np.mean(actual)) ** 2)
        
        r2 = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
        
        return max(0, min(1, r2))  # Clamp to [0, 1]
    
    def save_model(self):
        """Save the trained model to disk."""
        try:
            model_data = {
                'linear_model': self.linear_model,
                'ar_params': self.ar_model_params,
                'sample_count': self.sample_count,
                'last_retrain': self.last_retrain
            }
            
            with open(self.model_path, 'wb') as f:
                pickle.dump(model_data, f)
                
            logging.info(f"Model saved to {self.model_path}")
        except Exception as e:
            logging.error(f"Error saving model: {e}")
    
    def load_model(self):
        """Load a trained model from disk."""
        if not self.model_path.exists():
            return False
            
        try:
            with open(self.model_path, 'rb') as f:
                model_data = pickle.load(f)
                
            self.linear_model = model_data.get('linear_model', self.linear_model)
            self.ar_model_params = model_data.get('ar_params', self.ar_model_params)
            self.sample_count = model_data.get('sample_count', 0)
            self.last_retrain = model_data.get('last_retrain', 0)
            
            logging.info(f"Model loaded from {self.model_path}")
            return True
        except Exception as e:
            logging.error(f"Error loading model: {e}")
            return False

# Utility functions for integration

def create_forecaster_from_config(config: Dict[str, Any]) -> EnergyForecaster:
    """Create a forecaster from configuration dictionary."""
    return EnergyForecaster(
        window_size=config.get('window_size', 100),
        prediction_horizon=config.get('prediction_horizon', 10),
        retrain_interval=config.get('retrain_interval', 50),
        model_path=config.get('model_path', 'data/energy_model.pkl')
    )

def format_forecast_for_dashboard(forecast: Optional[ForecastResult]) -> Dict[str, Any]:
    """Format forecast result for dashboard display."""
    if forecast is None:
        return {
            "status": "insufficient_data",
            "message": "Need more data for accurate forecasting"
        }
        
    lower, upper = forecast.confidence_interval
    
    return {
        "status": "success",
        "current_prediction_w": round(forecast.predicted_power_w, 2),
        "confidence_interval": {
            "lower": round(lower, 2),
            "upper": round(upper, 2)
        },
        "peak_time": forecast.peak_time_prediction,
        "model_accuracy": round(forecast.model_accuracy, 3),
        "metadata": forecast.metadata
    }