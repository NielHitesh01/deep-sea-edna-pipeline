"""
Environmental Parameter Prediction for Marine eDNA Analysis
Predicts oceanographic conditions from microbial community composition
Uses ensemble methods and deep learning for environmental modeling
"""

import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
import xgboost as xgb
import lightgbm as lgb
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import ElasticNet, Ridge
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import optuna
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass, asdict
from datetime import datetime
import logging
import pickle
import json

logger = logging.getLogger(__name__)

@dataclass
class EnvironmentalTarget:
    """Environmental parameter to predict"""
    parameter_name: str
    unit: str
    min_value: float
    max_value: float
    prediction_type: str  # 'regression', 'classification'
    importance_weight: float = 1.0

@dataclass
class PredictionResult:
    """Environmental prediction results"""
    parameter_name: str
    predicted_value: float
    confidence_interval: Tuple[float, float]
    prediction_confidence: float
    feature_importance: Dict[str, float]
    model_ensemble_weights: Dict[str, float]
    timestamp: datetime

class EnvironmentalPredictor:
    """
    Advanced environmental parameter prediction from microbial community data
    """
    
    def __init__(self, use_gpu: bool = True):
        """
        Initialize environmental predictor
        
        Args:
            use_gpu: Whether to use GPU acceleration
        """
        self.use_gpu = use_gpu and tf.config.list_physical_devices('GPU')
        
        # Initialize models
        self.models = {}
        self.scalers = {}
        self.feature_selectors = {}
        self.training_history = {}
        
        # Environmental targets
        self.environmental_targets = {
            'temperature': EnvironmentalTarget(
                parameter_name='temperature_celsius',
                unit='°C',
                min_value=-2.0,
                max_value=35.0,
                prediction_type='regression',
                importance_weight=1.5
            ),
            'salinity': EnvironmentalTarget(
                parameter_name='salinity_psu',
                unit='PSU',
                min_value=30.0,
                max_value=38.0,
                prediction_type='regression',
                importance_weight=1.3
            ),
            'depth': EnvironmentalTarget(
                parameter_name='depth_meters',
                unit='m',
                min_value=0.0,
                max_value=11000.0,
                prediction_type='regression',
                importance_weight=1.8
            ),
            'ph': EnvironmentalTarget(
                parameter_name='ph',
                unit='pH units',
                min_value=7.5,
                max_value=8.5,
                prediction_type='regression',
                importance_weight=1.2
            ),
            'dissolved_oxygen': EnvironmentalTarget(
                parameter_name='dissolved_oxygen_ml_l',
                unit='ml/L',
                min_value=0.0,
                max_value=15.0,
                prediction_type='regression',
                importance_weight=1.4
            ),
            'nitrate': EnvironmentalTarget(
                parameter_name='nitrate_umol_l',
                unit='μmol/L',
                min_value=0.0,
                max_value=50.0,
                prediction_type='regression',
                importance_weight=1.1
            ),
            'phosphate': EnvironmentalTarget(
                parameter_name='phosphate_umol_l',
                unit='μmol/L',
                min_value=0.0,
                max_value=5.0,
                prediction_type='regression',
                importance_weight=1.1
            ),
            'chlorophyll': EnvironmentalTarget(
                parameter_name='chlorophyll_a_mg_m3',
                unit='mg/m³',
                min_value=0.0,
                max_value=100.0,
                prediction_type='regression',
                importance_weight=1.3
            )
        }
        
        logger.info(f"Environmental predictor initialized with {len(self.environmental_targets)} target parameters")
        if self.use_gpu:
            logger.info(f"GPU acceleration enabled: {tf.config.list_physical_devices('GPU')}")
    
    def create_deep_learning_model(
        self,
        input_dim: int,
        target_name: str,
        architecture: str = 'feedforward'
    ) -> keras.Model:
        """
        Create deep learning model for environmental prediction
        
        Args:
            input_dim: Number of input features
            target_name: Name of target parameter
            architecture: Model architecture ('feedforward', 'autoencoder', 'attention')
            
        Returns:
            keras.Model: Compiled model
        """
        target = self.environmental_targets[target_name]
        
        if architecture == 'feedforward':
            model = keras.Sequential([
                layers.Input(shape=(input_dim,)),
                layers.BatchNormalization(),
                
                # First hidden layer
                layers.Dense(512, activation='relu'),
                layers.Dropout(0.3),
                layers.BatchNormalization(),
                
                # Second hidden layer
                layers.Dense(256, activation='relu'),
                layers.Dropout(0.2),
                layers.BatchNormalization(),
                
                # Third hidden layer
                layers.Dense(128, activation='relu'),
                layers.Dropout(0.2),
                layers.BatchNormalization(),
                
                # Fourth hidden layer
                layers.Dense(64, activation='relu'),
                layers.Dropout(0.1),
                
                # Output layer
                layers.Dense(1, activation='linear' if target.prediction_type == 'regression' else 'sigmoid')
            ])
            
        elif architecture == 'autoencoder':
            # Encoder
            encoder_input = layers.Input(shape=(input_dim,))
            encoded = layers.Dense(256, activation='relu')(encoder_input)
            encoded = layers.BatchNormalization()(encoded)
            encoded = layers.Dropout(0.2)(encoded)
            encoded = layers.Dense(128, activation='relu')(encoded)
            encoded = layers.BatchNormalization()(encoded)
            encoded = layers.Dropout(0.2)(encoded)
            encoded = layers.Dense(64, activation='relu')(encoded)
            
            # Decoder (for regularization)
            decoded = layers.Dense(128, activation='relu')(encoded)
            decoded = layers.Dense(256, activation='relu')(decoded)
            decoded = layers.Dense(input_dim, activation='sigmoid')(decoded)
            
            # Prediction head
            prediction = layers.Dense(32, activation='relu')(encoded)
            prediction = layers.Dropout(0.1)(prediction)
            prediction = layers.Dense(1, activation='linear')(prediction)
            
            model = keras.Model(encoder_input, [prediction, decoded])
            
        elif architecture == 'attention':
            # Input processing
            input_layer = layers.Input(shape=(input_dim,))
            
            # Reshape for attention
            reshaped = layers.Reshape((input_dim // 16, 16))(input_layer)
            
            # Multi-head attention
            attention_output = layers.MultiHeadAttention(
                num_heads=8,
                key_dim=16
            )(reshaped, reshaped)
            
            # Global average pooling
            pooled = layers.GlobalAveragePooling1D()(attention_output)
            
            # Dense layers
            dense = layers.Dense(256, activation='relu')(pooled)
            dense = layers.BatchNormalization()(dense)
            dense = layers.Dropout(0.2)(dense)
            dense = layers.Dense(128, activation='relu')(dense)
            dense = layers.Dropout(0.1)(dense)
            
            # Output
            output = layers.Dense(1, activation='linear')(dense)
            
            model = keras.Model(input_layer, output)
        
        # Compile model
        if target.prediction_type == 'regression':
            model.compile(
                optimizer=keras.optimizers.Adam(learning_rate=0.001),
                loss='mse',
                metrics=['mae', 'mse']
            )
        else:
            model.compile(
                optimizer=keras.optimizers.Adam(learning_rate=0.001),
                loss='binary_crossentropy',
                metrics=['accuracy']
            )
        
        return model
    
    def create_ensemble_models(self, target_name: str) -> Dict[str, Any]:
        """
        Create ensemble of traditional ML models
        
        Args:
            target_name: Name of target parameter
            
        Returns:
            Dict[str, Any]: Dictionary of models
        """
        models = {}
        
        # Random Forest
        models['random_forest'] = RandomForestRegressor(
            n_estimators=200,
            max_depth=15,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        )
        
        # XGBoost
        models['xgboost'] = xgb.XGBRegressor(
            n_estimators=200,
            max_depth=8,
            learning_rate=0.1,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            n_jobs=-1
        )
        
        # LightGBM
        models['lightgbm'] = lgb.LGBMRegressor(
            n_estimators=200,
            max_depth=8,
            learning_rate=0.1,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            n_jobs=-1,
            verbose=-1
        )
        
        # Gradient Boosting
        models['gradient_boosting'] = GradientBoostingRegressor(
            n_estimators=200,
            max_depth=8,
            learning_rate=0.1,
            subsample=0.8,
            random_state=42
        )
        
        # Elastic Net
        models['elastic_net'] = ElasticNet(
            alpha=1.0,
            l1_ratio=0.5,
            random_state=42
        )
        
        # Ridge Regression
        models['ridge'] = Ridge(
            alpha=1.0,
            random_state=42
        )
        
        return models
    
    def feature_engineering(
        self,
        microbial_data: pd.DataFrame,
        environmental_data: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Engineer features from microbial community data
        
        Args:
            microbial_data: Microbial abundance data
            environmental_data: Environmental parameters
            
        Returns:
            pd.DataFrame: Engineered features
        """
        features = pd.DataFrame()
        
        # Basic abundance features
        features['total_abundance'] = microbial_data.sum(axis=1)
        features['species_richness'] = (microbial_data > 0).sum(axis=1)
        features['simpson_diversity'] = self._calculate_simpson_diversity(microbial_data)
        features['shannon_diversity'] = self._calculate_shannon_diversity(microbial_data)
        features['pielou_evenness'] = features['shannon_diversity'] / np.log(features['species_richness'])
        
        # Dominant species features
        features['dominant_species_abundance'] = microbial_data.max(axis=1)
        features['dominant_species_proportion'] = features['dominant_species_abundance'] / features['total_abundance']
        
        # Rare species features
        rare_threshold = 0.01
        rare_species = (microbial_data / microbial_data.sum(axis=1).values[:, None]) < rare_threshold
        features['rare_species_count'] = rare_species.sum(axis=1)
        features['rare_species_proportion'] = features['rare_species_count'] / features['species_richness']
        
        # Taxonomic group features (if available)
        if 'taxonomy' in microbial_data.columns:
            # Extract major taxonomic groups
            kingdom_counts = self._extract_taxonomic_features(microbial_data, 'Kingdom')
            phylum_counts = self._extract_taxonomic_features(microbial_data, 'Phylum')
            class_counts = self._extract_taxonomic_features(microbial_data, 'Class')
            
            features = pd.concat([features, kingdom_counts, phylum_counts, class_counts], axis=1)
        
        # Functional group features (marine-specific)
        marine_groups = {
            'phototrophs': ['Cyanobacteria', 'Chlorophyta', 'Bacillariophyta'],
            'chemotrophs': ['Proteobacteria', 'Firmicutes'],
            'archaea': ['Euryarchaeota', 'Thaumarchaeota', 'Crenarchaeota'],
            'heterotrophs': ['Bacteroidetes', 'Actinobacteria'],
            'methanogens': ['Methanobacteria', 'Methanococci', 'Methanomicrobia']
        }
        
        for group_name, taxa in marine_groups.items():
            if any(taxon in microbial_data.columns for taxon in taxa):
                group_abundance = microbial_data[[col for col in microbial_data.columns if any(taxon in col for taxon in taxa)]].sum(axis=1)
                features[f'{group_name}_abundance'] = group_abundance
                features[f'{group_name}_proportion'] = group_abundance / features['total_abundance']
        
        # Statistical features
        features['abundance_mean'] = microbial_data.mean(axis=1)
        features['abundance_std'] = microbial_data.std(axis=1)
        features['abundance_skew'] = microbial_data.skew(axis=1)
        features['abundance_kurtosis'] = microbial_data.kurtosis(axis=1)
        
        # Correlation features (if environmental data available for training)
        if environmental_data is not None:
            for param in self.environmental_targets.keys():
                if param in environmental_data.columns:
                    # Calculate correlation between microbial abundance and environmental parameter
                    correlations = []
                    for species in microbial_data.columns:
                        if species != 'taxonomy':
                            corr = np.corrcoef(microbial_data[species], environmental_data[param])[0, 1]
                            correlations.append(corr if not np.isnan(corr) else 0)
                    
                    features[f'{param}_max_correlation'] = max(correlations) if correlations else 0
                    features[f'{param}_mean_correlation'] = np.mean(correlations) if correlations else 0
        
        # Handle missing values
        features = features.fillna(0)
        
        logger.info(f"Generated {features.shape[1]} engineered features")
        
        return features
    
    def _calculate_simpson_diversity(self, data: pd.DataFrame) -> pd.Series:
        """Calculate Simpson diversity index"""
        proportions = data.div(data.sum(axis=1), axis=0)
        return 1 - (proportions ** 2).sum(axis=1)
    
    def _calculate_shannon_diversity(self, data: pd.DataFrame) -> pd.Series:
        """Calculate Shannon diversity index"""
        proportions = data.div(data.sum(axis=1), axis=0)
        # Avoid log(0) by replacing 0 with small value
        proportions = proportions.replace(0, 1e-10)
        return -(proportions * np.log(proportions)).sum(axis=1)
    
    def _extract_taxonomic_features(self, data: pd.DataFrame, level: str) -> pd.DataFrame:
        """Extract features for specific taxonomic level"""
        # This is a simplified version - in practice would parse full taxonomy strings
        taxonomic_features = pd.DataFrame()
        
        # Count major taxonomic groups (simplified)
        major_groups = ['Bacteria', 'Archaea', 'Eukaryota']
        for group in major_groups:
            group_cols = [col for col in data.columns if group in str(col)]
            if group_cols:
                taxonomic_features[f'{level}_{group}_count'] = data[group_cols].sum(axis=1)
        
        return taxonomic_features
    
    def hyperparameter_optimization(
        self,
        X: np.ndarray,
        y: np.ndarray,
        target_name: str,
        n_trials: int = 100
    ) -> Dict[str, Any]:
        """
        Optimize hyperparameters using Optuna
        
        Args:
            X: Feature matrix
            y: Target values
            target_name: Name of target parameter
            n_trials: Number of optimization trials
            
        Returns:
            Dict[str, Any]: Best hyperparameters for each model
        """
        best_params = {}
        
        def objective_xgboost(trial):
            params = {
                'n_estimators': trial.suggest_int('n_estimators', 50, 500),
                'max_depth': trial.suggest_int('max_depth', 3, 15),
                'learning_rate': trial.suggest_float('learning_rate', 0.01, 0.3),
                'subsample': trial.suggest_float('subsample', 0.6, 1.0),
                'colsample_bytree': trial.suggest_float('colsample_bytree', 0.6, 1.0),
                'reg_alpha': trial.suggest_float('reg_alpha', 0, 10),
                'reg_lambda': trial.suggest_float('reg_lambda', 0, 10)
            }
            
            model = xgb.XGBRegressor(**params, random_state=42, n_jobs=-1)
            scores = cross_val_score(model, X, y, cv=5, scoring='neg_mean_squared_error')
            return -scores.mean()
        
        def objective_lightgbm(trial):
            params = {
                'n_estimators': trial.suggest_int('n_estimators', 50, 500),
                'max_depth': trial.suggest_int('max_depth', 3, 15),
                'learning_rate': trial.suggest_float('learning_rate', 0.01, 0.3),
                'subsample': trial.suggest_float('subsample', 0.6, 1.0),
                'colsample_bytree': trial.suggest_float('colsample_bytree', 0.6, 1.0),
                'reg_alpha': trial.suggest_float('reg_alpha', 0, 10),
                'reg_lambda': trial.suggest_float('reg_lambda', 0, 10)
            }
            
            model = lgb.LGBMRegressor(**params, random_state=42, n_jobs=-1, verbose=-1)
            scores = cross_val_score(model, X, y, cv=5, scoring='neg_mean_squared_error')
            return -scores.mean()
        
        def objective_rf(trial):
            params = {
                'n_estimators': trial.suggest_int('n_estimators', 50, 300),
                'max_depth': trial.suggest_int('max_depth', 5, 25),
                'min_samples_split': trial.suggest_int('min_samples_split', 2, 20),
                'min_samples_leaf': trial.suggest_int('min_samples_leaf', 1, 10),
                'max_features': trial.suggest_categorical('max_features', ['sqrt', 'log2', None])
            }
            
            model = RandomForestRegressor(**params, random_state=42, n_jobs=-1)
            scores = cross_val_score(model, X, y, cv=5, scoring='neg_mean_squared_error')
            return -scores.mean()
        
        # Optimize XGBoost
        logger.info("Optimizing XGBoost hyperparameters...")
        study = optuna.create_study(direction='minimize')
        study.optimize(objective_xgboost, n_trials=n_trials // 3)
        best_params['xgboost'] = study.best_params
        
        # Optimize LightGBM
        logger.info("Optimizing LightGBM hyperparameters...")
        study = optuna.create_study(direction='minimize')
        study.optimize(objective_lightgbm, n_trials=n_trials // 3)
        best_params['lightgbm'] = study.best_params
        
        # Optimize Random Forest
        logger.info("Optimizing Random Forest hyperparameters...")
        study = optuna.create_study(direction='minimize')
        study.optimize(objective_rf, n_trials=n_trials // 3)
        best_params['random_forest'] = study.best_params
        
        logger.info(f"Hyperparameter optimization completed for {target_name}")
        
        return best_params
    
    def train_environmental_models(
        self,
        microbial_data: pd.DataFrame,
        environmental_data: pd.DataFrame,
        target_parameter: str,
        validation_split: float = 0.2,
        optimize_hyperparameters: bool = True
    ) -> Dict[str, Any]:
        """
        Train ensemble models for environmental parameter prediction
        
        Args:
            microbial_data: Microbial community abundance data
            environmental_data: Environmental parameters
            target_parameter: Parameter to predict
            validation_split: Fraction for validation
            optimize_hyperparameters: Whether to optimize hyperparameters
            
        Returns:
            Dict[str, Any]: Training results
        """
        if target_parameter not in self.environmental_targets:
            raise ValueError(f"Unknown target parameter: {target_parameter}")
        
        target = self.environmental_targets[target_parameter]
        
        # Feature engineering
        logger.info(f"Engineering features for {target_parameter} prediction...")
        features = self.feature_engineering(microbial_data, environmental_data)
        
        # Prepare target values
        y = environmental_data[target.parameter_name].values
        X = features.values
        
        # Scale features
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        self.scalers[target_parameter] = scaler
        
        # Split data
        X_train, X_val, y_train, y_val = train_test_split(
            X_scaled, y, test_size=validation_split, random_state=42
        )
        
        results = {
            'target_parameter': target_parameter,
            'feature_names': features.columns.tolist(),
            'n_features': X.shape[1],
            'n_samples': X.shape[0],
            'models': {},
            'ensemble_weights': {},
            'validation_scores': {}
        }
        
        # Hyperparameter optimization
        if optimize_hyperparameters:
            logger.info("Performing hyperparameter optimization...")
            best_params = self.hyperparameter_optimization(X_train, y_train, target_parameter)
        else:
            best_params = {}
        
        # Train ensemble models
        logger.info("Training ensemble models...")
        ensemble_models = self.create_ensemble_models(target_parameter)
        
        for model_name, model in ensemble_models.items():
            logger.info(f"Training {model_name}...")
            
            # Apply optimized hyperparameters if available
            if model_name in best_params:
                model.set_params(**best_params[model_name])
            
            # Train model
            model.fit(X_train, y_train)
            
            # Evaluate
            y_pred = model.predict(X_val)
            mse = mean_squared_error(y_val, y_pred)
            mae = mean_absolute_error(y_val, y_pred)
            r2 = r2_score(y_val, y_pred)
            
            results['models'][model_name] = model
            results['validation_scores'][model_name] = {
                'mse': mse,
                'mae': mae,
                'r2': r2,
                'rmse': np.sqrt(mse)
            }
            
            logger.info(f"{model_name} - R²: {r2:.4f}, RMSE: {np.sqrt(mse):.4f}")
        
        # Train deep learning model
        logger.info("Training deep learning model...")
        dl_model = self.create_deep_learning_model(X.shape[1], target_parameter)
        
        # Callbacks
        callbacks = [
            keras.callbacks.EarlyStopping(patience=20, restore_best_weights=True),
            keras.callbacks.ReduceLROnPlateau(patience=10, factor=0.5)
        ]
        
        # Train
        history = dl_model.fit(
            X_train, y_train,
            validation_data=(X_val, y_val),
            epochs=200,
            batch_size=32,
            callbacks=callbacks,
            verbose=0
        )
        
        # Evaluate deep learning model
        y_pred_dl = dl_model.predict(X_val, verbose=0).flatten()
        mse_dl = mean_squared_error(y_val, y_pred_dl)
        mae_dl = mean_absolute_error(y_val, y_pred_dl)
        r2_dl = r2_score(y_val, y_pred_dl)
        
        results['models']['deep_learning'] = dl_model
        results['validation_scores']['deep_learning'] = {
            'mse': mse_dl,
            'mae': mae_dl,
            'r2': r2_dl,
            'rmse': np.sqrt(mse_dl)
        }
        
        logger.info(f"Deep Learning - R²: {r2_dl:.4f}, RMSE: {np.sqrt(mse_dl):.4f}")
        
        # Calculate ensemble weights based on validation performance
        scores = [results['validation_scores'][model]['r2'] for model in results['models'].keys()]
        weights = np.array(scores) / np.sum(scores)
        
        for i, model_name in enumerate(results['models'].keys()):
            results['ensemble_weights'][model_name] = weights[i]
        
        # Store models and results
        self.models[target_parameter] = results
        
        logger.info(f"Model training completed for {target_parameter}")
        logger.info(f"Best individual model: {max(results['validation_scores'], key=lambda x: results['validation_scores'][x]['r2'])}")
        
        return results
    
    def predict_environmental_parameters(
        self,
        microbial_data: pd.DataFrame,
        target_parameters: Optional[List[str]] = None
    ) -> Dict[str, PredictionResult]:
        """
        Predict environmental parameters from microbial data
        
        Args:
            microbial_data: Microbial community data
            target_parameters: Parameters to predict (None for all)
            
        Returns:
            Dict[str, PredictionResult]: Predictions for each parameter
        """
        if target_parameters is None:
            target_parameters = list(self.models.keys())
        
        predictions = {}
        
        # Engineer features
        features = self.feature_engineering(microbial_data, None)
        
        for param in target_parameters:
            if param not in self.models:
                logger.warning(f"No trained model for parameter: {param}")
                continue
            
            logger.info(f"Predicting {param}...")
            
            model_results = self.models[param]
            scaler = self.scalers[param]
            
            # Scale features
            X_scaled = scaler.transform(features.values)
            
            # Get predictions from each model
            model_predictions = {}
            
            for model_name, model in model_results['models'].items():
                if model_name == 'deep_learning':
                    pred = model.predict(X_scaled, verbose=0).flatten()
                else:
                    pred = model.predict(X_scaled)
                
                model_predictions[model_name] = pred
            
            # Ensemble prediction (weighted average)
            ensemble_pred = np.zeros(len(microbial_data))
            for model_name, pred in model_predictions.items():
                weight = model_results['ensemble_weights'][model_name]
                ensemble_pred += weight * pred
            
            # Calculate prediction confidence (based on model agreement)
            pred_std = np.std(list(model_predictions.values()), axis=0)
            confidence = 1.0 / (1.0 + pred_std)  # Higher agreement = higher confidence
            
            # Calculate confidence intervals (simplified)
            confidence_lower = ensemble_pred - 1.96 * pred_std
            confidence_upper = ensemble_pred + 1.96 * pred_std
            
            # Feature importance (from best tree-based model)
            best_tree_model = None
            best_score = -np.inf
            
            for model_name in ['random_forest', 'xgboost', 'lightgbm']:
                if model_name in model_results['validation_scores']:
                    score = model_results['validation_scores'][model_name]['r2']
                    if score > best_score:
                        best_score = score
                        best_tree_model = model_results['models'][model_name]
            
            feature_importance = {}
            if best_tree_model is not None and hasattr(best_tree_model, 'feature_importances_'):
                for i, importance in enumerate(best_tree_model.feature_importances_):
                    feature_importance[model_results['feature_names'][i]] = importance
            
            # Create prediction results
            for i in range(len(microbial_data)):
                pred_result = PredictionResult(
                    parameter_name=param,
                    predicted_value=ensemble_pred[i],
                    confidence_interval=(confidence_lower[i], confidence_upper[i]),
                    prediction_confidence=confidence[i],
                    feature_importance=feature_importance,
                    model_ensemble_weights=model_results['ensemble_weights'],
                    timestamp=datetime.now()
                )
                
                predictions[f"{param}_{i}"] = pred_result
        
        logger.info(f"Prediction completed for {len(target_parameters)} parameters")
        
        return predictions
    
    def save_models(self, filepath: str):
        """Save trained models"""
        with open(filepath, 'wb') as f:
            pickle.dump({
                'models': self.models,
                'scalers': self.scalers,
                'environmental_targets': self.environmental_targets
            }, f)
        
        logger.info(f"Models saved to {filepath}")
    
    def load_models(self, filepath: str):
        """Load trained models"""
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
            
            self.models = data['models']
            self.scalers = data['scalers']
            self.environmental_targets = data['environmental_targets']
        
        logger.info(f"Models loaded from {filepath}")


# Demo function
def demo_environmental_prediction():
    """Demonstrate environmental parameter prediction"""
    print("=== Environmental Parameter Prediction Demo ===")
    
    try:
        # Create demo microbial data
        np.random.seed(42)
        n_samples = 100
        n_species = 50
        
        # Simulate microbial abundance data
        microbial_data = pd.DataFrame(
            np.random.lognormal(0, 2, (n_samples, n_species)),
            columns=[f'Species_{i}' for i in range(n_species)]
        )
        
        print(f"✓ Created demo microbial data: {microbial_data.shape}")
        
        # Create demo environmental data with realistic correlations
        environmental_data = pd.DataFrame()
        
        # Temperature (correlated with some species)
        temp_corr_species = microbial_data.iloc[:, :10].sum(axis=1)
        environmental_data['temperature_celsius'] = 2 + 0.001 * temp_corr_species + np.random.normal(0, 2, n_samples)
        environmental_data['temperature_celsius'] = np.clip(environmental_data['temperature_celsius'], -2, 35)
        
        # Depth (correlated with different species)
        depth_corr_species = microbial_data.iloc[:, 10:20].sum(axis=1)
        environmental_data['depth_meters'] = 100 + 0.5 * depth_corr_species + np.random.normal(0, 1000, n_samples)
        environmental_data['depth_meters'] = np.clip(environmental_data['depth_meters'], 0, 11000)
        
        # Salinity (less variation)
        environmental_data['salinity_psu'] = 34 + np.random.normal(0, 1, n_samples)
        environmental_data['salinity_psu'] = np.clip(environmental_data['salinity_psu'], 30, 38)
        
        print(f"✓ Created demo environmental data: {environmental_data.shape}")
        
        # Initialize predictor
        predictor = EnvironmentalPredictor(use_gpu=False)  # Disable GPU for demo
        print(f"✓ Environmental predictor initialized")
        print(f"  Target parameters: {list(predictor.environmental_targets.keys())}")
        
        # Train models for temperature prediction
        print("✓ Training models for temperature prediction...")
        training_results = predictor.train_environmental_models(
            microbial_data=microbial_data,
            environmental_data=environmental_data,
            target_parameter='temperature',
            validation_split=0.3,
            optimize_hyperparameters=False  # Disable for demo speed
        )
        
        print(f"✓ Training completed!")
        print(f"  Features generated: {training_results['n_features']}")
        print(f"  Models trained: {list(training_results['models'].keys())}")
        
        # Display model performance
        print("\n  Model Performance (R²):")
        for model_name, scores in training_results['validation_scores'].items():
            print(f"    {model_name}: {scores['r2']:.4f} (RMSE: {scores['rmse']:.2f})")
        
        # Test predictions
        test_microbial_data = microbial_data.iloc[:5]  # Use first 5 samples
        predictions = predictor.predict_environmental_parameters(
            test_microbial_data,
            target_parameters=['temperature']
        )
        
        print(f"\n✓ Predictions generated: {len(predictions)} results")
        
        # Display sample predictions
        print("  Sample Predictions:")
        for i in range(5):
            pred_key = f"temperature_{i}"
            if pred_key in predictions:
                pred = predictions[pred_key]
                actual = environmental_data.iloc[i]['temperature_celsius']
                print(f"    Sample {i+1}: Predicted={pred.predicted_value:.2f}°C, Actual={actual:.2f}°C, Confidence={pred.prediction_confidence:.3f}")
        
        # Save models
        model_path = "environmental_predictor_models.pkl"
        predictor.save_models(model_path)
        print(f"✓ Models saved to {model_path}")
        
        print("\n=== Environmental Prediction Features ===")
        print("1. Multi-Parameter Prediction:")
        print("   - Temperature, salinity, depth, pH, dissolved oxygen")
        print("   - Nutrients: nitrate, phosphate, chlorophyll-a")
        print("   - Custom environmental parameters")
        
        print("\n2. Advanced Feature Engineering:")
        print("   - Diversity indices (Shannon, Simpson, Pielou)")
        print("   - Taxonomic group abundances")
        print("   - Functional group classifications")
        print("   - Statistical abundance features")
        
        print("\n3. Ensemble Learning:")
        print("   - Random Forest, XGBoost, LightGBM")
        print("   - Deep neural networks with attention")
        print("   - Weighted ensemble predictions")
        
        print("\n4. Model Optimization:")
        print("   - Hyperparameter tuning with Optuna")
        print("   - Cross-validation and early stopping")
        print("   - Feature importance analysis")
        
        print("\n5. Prediction Confidence:")
        print("   - Model agreement-based confidence")
        print("   - Confidence intervals")
        print("   - Uncertainty quantification")
        
        return True
        
    except Exception as e:
        print(f"✗ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    demo_environmental_prediction()