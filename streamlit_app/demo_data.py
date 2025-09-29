"""
Demo data manager for the Deep-Sea eDNA Pipeline
"""

import pandas as pd
import numpy as np
import random
import time
from datetime import datetime, timedelta

class DemoDataManager:
    @staticmethod
    def get_sample_analysis_results():
        """Get sample analysis results data"""
        return pd.DataFrame({
            "Species": ["Architeuthis dux", "Vampyroteuthis infernalis", "Mesonychoteuthis hamiltoni", 
                       "Dosidicus gigas", "Thysanoteuthis rhombus"],
            "Confidence": [0.95, 0.87, 0.92, 0.89, 0.85],
            "Abundance": [45, 30, 25, 20, 15],
            "Read_Count": [1500, 1200, 1000, 800, 600],
            "Average_Quality": [35, 32, 34, 33, 31]
        })

    @staticmethod
    def get_quality_metrics():
        """Get sample quality metrics data"""
        return {
            "Q20_Rate": 0.95,
            "Q30_Rate": 0.85,
            "Average_Quality": 33,
            "GC_Content": 0.52,
            "Read_Length": {
                "min": 150,
                "max": 300,
                "mean": 225,
                "std": 25
            }
        }

    @staticmethod
    def get_diversity_indices():
        """Get sample diversity analysis data"""
        return {
            "Shannon_Index": 3.45,
            "Simpson_Index": 0.92,
            "Species_Richness": 157,
            "Evenness": 0.78,
            "Chao1_Estimate": 185.5
        }

    @staticmethod
    def get_recent_analyses():
        """Get list of recent analyses"""
        current_date = datetime.now()
        return pd.DataFrame({
            "Analysis_ID": [f"AN{i:04d}" for i in range(1, 6)],
            "Dataset": ["Deep Sea Vent", "Abyssal Plain", "Coral Reef", "Hydrothermal Vent", "Seamount"],
            "Date": [(current_date - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(5)],
            "Status": ["Completed", "Completed", "Completed", "Completed", "In Progress"],
            "Species_Found": [25, 18, 32, 15, 12],
            "Success_Rate": [0.98, 0.95, 0.97, 0.96, 0.94]
        })

    def get_performance_metrics(self):
        """Generate dynamic performance metrics that simulate real system load."""
        if not hasattr(self, '_last_metrics'):
            # Initialize with random values
            self._last_metrics = {
                'Processing_Rate': random.uniform(100, 500),
                'Active_Jobs': random.randint(0, 10),
                'Queue_Length': random.randint(0, 20),
                'CPU_Usage': random.uniform(20, 60),
                'Memory_Usage': random.uniform(30, 70),
                'GPU_Usage': random.uniform(0, 80),
                'timestamp': time.time()
            }
        
        current_time = time.time()
        time_diff = current_time - self._last_metrics['timestamp']
        
        # Simulate gradual changes in metrics
        new_metrics = {}
        for key in ['CPU_Usage', 'Memory_Usage', 'GPU_Usage']:
            # Add small random variations
            change = random.uniform(-5, 5) * time_diff
            current_value = self._last_metrics[key]
            new_value = max(0, min(100, current_value + change))
            new_metrics[key] = new_value
        
        # Update other metrics
        new_metrics.update({
            'Processing_Rate': max(0, self._last_metrics['Processing_Rate'] + random.uniform(-50, 50)),
            'Active_Jobs': max(0, self._last_metrics['Active_Jobs'] + random.randint(-2, 2)),
            'Queue_Length': max(0, self._last_metrics['Queue_Length'] + random.randint(-3, 3)),
            'timestamp': current_time
        })
        
        self._last_metrics = new_metrics
        return new_metrics

    @staticmethod
    def get_quality_distribution():
        """Get quality score distribution data"""
        positions = list(range(1, 301))
        quality_scores = []
        for pos in positions:
            base_quality = 35
            # Add some realistic variation
            variation = np.sin(pos / 30) * 3  # Sinusoidal variation
            dropoff = pos / 300 * 5           # Quality dropoff towards end
            noise = np.random.normal(0, 1)    # Random noise
            quality = base_quality + variation - dropoff + noise
            quality_scores.append(max(0, min(40, quality)))  # Clip between 0 and 40
            
        return pd.DataFrame({
            "Position": positions,
            "Quality": quality_scores
        })

    @staticmethod
    def get_taxonomy_distribution():
        """Get taxonomic distribution data"""
        return pd.DataFrame({
            "Taxon": ["Cephalopoda", "Gastropoda", "Bivalvia", "Polyplacophora", "Scaphopoda"],
            "Count": [450, 320, 280, 150, 100],
            "Percentage": [34.6, 24.6, 21.5, 11.5, 7.8],
            "Unique_Species": [25, 18, 15, 8, 5]
        })

    @staticmethod
    def get_sample_metadata():
        """Get sample metadata"""
        return {
            "Collection_Date": "2025-09-15",
            "Location": "Pacific Ocean - Mariana Trench",
            "Depth": 8250,  # meters
            "Temperature": 2.3,  # Celsius
            "Pressure": 827,  # atmospheres
            "pH": 7.7,
            "Salinity": 34.8,  # PSU
            "Collection_Method": "ROV with sterile water sampling system",
            "Preservation_Method": "Immediate cold storage at -80°C",
            "Sequencing_Platform": "Illumina NovaSeq 6000",
            "Sequencing_Date": "2025-09-20"
        }