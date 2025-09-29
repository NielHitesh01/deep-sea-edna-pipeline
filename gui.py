#!/usr/bin/env python3

"""
Deep Sea eDNA Pipeline - Graphical User Interface
A complete GUI for the deep-sea eDNA analysis pipeline
"""

import os
import sys
from typing import Dict, Any
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QSpinBox, QDoubleSpinBox,
    QFileDialog, QTabWidget, QProgressBar, QTextEdit, QMessageBox,
    QComboBox, QGroupBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont, QIcon

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.training.real_world_pipeline import RealWorldTrainingPipeline

class PipelineWorker(QThread):
    """Worker thread for running pipeline operations"""
    progress = pyqtSignal(str)
    finished = pyqtSignal(bool, str)

    def __init__(self, pipeline, operation, **kwargs):
        super().__init__()
        self.pipeline = pipeline
        self.operation = operation
        self.kwargs = kwargs

    def run(self):
        try:
            if self.operation == "process":
                self.progress.emit("Processing FASTQ files...")
                self.pipeline.process_files(self.kwargs.get('fastq_dir'))
                
            elif self.operation == "train":
                self.progress.emit("Training model...")
                self.pipeline.train_model()
                
            elif self.operation == "analyze":
                self.progress.emit("Running analysis...")
                self.pipeline.analyze_samples()
                
            self.finished.emit(True, "Operation completed successfully!")
            
        except Exception as e:
            self.finished.emit(False, f"Error: {str(e)}")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Deep Sea eDNA Pipeline")
        self.setMinimumSize(800, 600)
        
        # Initialize main widget and layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)
        
        # Create tab widget
        tabs = QTabWidget()
        layout.addWidget(tabs)
        
        # Add tabs
        tabs.addTab(self.create_config_tab(), "Configuration")
        tabs.addTab(self.create_process_tab(), "Process Data")
        tabs.addTab(self.create_analysis_tab(), "Analysis")
        tabs.addTab(self.create_results_tab(), "Results")
        
        # Status bar
        self.statusBar().showMessage("Ready")
        
        # Initialize pipeline
        self.pipeline = None
        self.config = self.get_default_config()

    def create_config_tab(self) -> QWidget:
        """Create the configuration tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Pipeline Parameters Group
        param_group = QGroupBox("Pipeline Parameters")
        param_layout = QVBoxLayout(param_group)
        
        # K-mer length
        kmer_layout = QHBoxLayout()
        kmer_layout.addWidget(QLabel("K-mer Length:"))
        self.kmer_spin = QSpinBox()
        self.kmer_spin.setRange(4, 12)
        self.kmer_spin.setValue(6)
        kmer_layout.addWidget(self.kmer_spin)
        param_layout.addLayout(kmer_layout)
        
        # Quality score
        quality_layout = QHBoxLayout()
        quality_layout.addWidget(QLabel("Min Quality Score:"))
        self.quality_spin = QSpinBox()
        self.quality_spin.setRange(0, 40)
        self.quality_spin.setValue(25)
        quality_layout.addWidget(self.quality_spin)
        param_layout.addLayout(quality_layout)
        
        # Training Parameters Group
        train_group = QGroupBox("Training Parameters")
        train_layout = QVBoxLayout(train_group)
        
        # Epochs
        epochs_layout = QHBoxLayout()
        epochs_layout.addWidget(QLabel("Epochs:"))
        self.epochs_spin = QSpinBox()
        self.epochs_spin.setRange(1, 1000)
        self.epochs_spin.setValue(100)
        epochs_layout.addWidget(self.epochs_spin)
        train_layout.addLayout(epochs_layout)
        
        # Batch size
        batch_layout = QHBoxLayout()
        batch_layout.addWidget(QLabel("Batch Size:"))
        self.batch_spin = QSpinBox()
        self.batch_spin.setRange(1, 256)
        self.batch_spin.setValue(64)
        batch_layout.addWidget(self.batch_spin)
        train_layout.addLayout(batch_layout)
        
        # Add groups to layout
        layout.addWidget(param_group)
        layout.addWidget(train_group)
        
        # Save button
        save_btn = QPushButton("Save Configuration")
        save_btn.clicked.connect(self.save_config)
        layout.addWidget(save_btn)
        
        layout.addStretch()
        return tab

    def create_process_tab(self) -> QWidget:
        """Create the data processing tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # File Selection Group
        files_group = QGroupBox("Input Files")
        files_layout = QVBoxLayout(files_group)
        
        # FASTQ directory
        fastq_layout = QHBoxLayout()
        fastq_layout.addWidget(QLabel("FASTQ Directory:"))
        self.fastq_edit = QLineEdit()
        fastq_layout.addWidget(self.fastq_edit)
        fastq_btn = QPushButton("Browse")
        fastq_btn.clicked.connect(lambda: self.browse_directory(self.fastq_edit))
        fastq_layout.addWidget(fastq_btn)
        files_layout.addLayout(fastq_layout)
        
        # Labels file
        labels_layout = QHBoxLayout()
        labels_layout.addWidget(QLabel("Labels File:"))
        self.labels_edit = QLineEdit()
        labels_layout.addWidget(self.labels_edit)
        labels_btn = QPushButton("Browse")
        labels_btn.clicked.connect(lambda: self.browse_file(self.labels_edit))
        labels_layout.addWidget(labels_btn)
        files_layout.addLayout(labels_layout)
        
        layout.addWidget(files_group)
        
        # Process button
        process_btn = QPushButton("Process Data")
        process_btn.clicked.connect(self.process_data)
        layout.addWidget(process_btn)
        
        # Progress
        self.process_progress = QProgressBar()
        self.process_progress.setTextVisible(False)
        layout.addWidget(self.process_progress)
        
        # Log
        self.process_log = QTextEdit()
        self.process_log.setReadOnly(True)
        layout.addWidget(self.process_log)
        
        return tab

    def create_analysis_tab(self) -> QWidget:
        """Create the analysis tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Analysis Options Group
        analysis_group = QGroupBox("Analysis Options")
        analysis_layout = QVBoxLayout(analysis_group)
        
        # Analysis type
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("Analysis Type:"))
        self.analysis_combo = QComboBox()
        self.analysis_combo.addItems([
            "Taxonomic Classification",
            "Biodiversity Analysis",
            "Novel Species Detection"
        ])
        type_layout.addWidget(self.analysis_combo)
        analysis_layout.addLayout(type_layout)
        
        layout.addWidget(analysis_group)
        
        # Run Analysis button
        analyze_btn = QPushButton("Run Analysis")
        analyze_btn.clicked.connect(self.run_analysis)
        layout.addWidget(analyze_btn)
        
        # Progress
        self.analysis_progress = QProgressBar()
        self.analysis_progress.setTextVisible(False)
        layout.addWidget(self.analysis_progress)
        
        # Log
        self.analysis_log = QTextEdit()
        self.analysis_log.setReadOnly(True)
        layout.addWidget(self.analysis_log)
        
        return tab

    def create_results_tab(self) -> QWidget:
        """Create the results tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Results display
        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        layout.addWidget(self.results_text)
        
        # Export button
        export_btn = QPushButton("Export Results")
        export_btn.clicked.connect(self.export_results)
        layout.addWidget(export_btn)
        
        return tab

    def get_default_config(self) -> Dict[str, Any]:
        """Get default pipeline configuration"""
        return {
            'kmer_length': 6,
            'min_quality': 25,
            'min_kmer_frequency': 10,
            'output_dir': 'results',
            'epochs': 100,
            'batch_size': 64,
            'validation_split': 0.2
        }

    def save_config(self):
        """Save current configuration"""
        self.config.update({
            'kmer_length': self.kmer_spin.value(),
            'min_quality': self.quality_spin.value(),
            'epochs': self.epochs_spin.value(),
            'batch_size': self.batch_spin.value()
        })
        
        self.pipeline = RealWorldTrainingPipeline(self.config)
        QMessageBox.information(self, "Success", "Configuration saved!")

    def browse_directory(self, line_edit):
        """Open directory browser"""
        directory = QFileDialog.getExistingDirectory(self, "Select Directory")
        if directory:
            line_edit.setText(directory)

    def browse_file(self, line_edit):
        """Open file browser"""
        file_name, _ = QFileDialog.getOpenFileName(self, "Select File")
        if file_name:
            line_edit.setText(file_name)

    def process_data(self):
        """Start data processing"""
        if not self.pipeline:
            QMessageBox.warning(self, "Error", "Please save configuration first!")
            return
            
        self.process_progress.setRange(0, 0)
        worker = PipelineWorker(
            self.pipeline,
            "process",
            fastq_dir=self.fastq_edit.text()
        )
        worker.progress.connect(lambda msg: self.process_log.append(msg))
        worker.finished.connect(self.process_finished)
        worker.start()

    def process_finished(self, success, message):
        """Handle process completion"""
        self.process_progress.setRange(0, 100)
        self.process_progress.setValue(100 if success else 0)
        self.process_log.append(message)

    def run_analysis(self):
        """Start analysis"""
        if not self.pipeline:
            QMessageBox.warning(self, "Error", "Please save configuration first!")
            return
            
        self.analysis_progress.setRange(0, 0)
        worker = PipelineWorker(self.pipeline, "analyze")
        worker.progress.connect(lambda msg: self.analysis_log.append(msg))
        worker.finished.connect(self.analysis_finished)
        worker.start()

    def analysis_finished(self, success, message):
        """Handle analysis completion"""
        self.analysis_progress.setRange(0, 100)
        self.analysis_progress.setValue(100 if success else 0)
        self.analysis_log.append(message)
        
        if success:
            self.load_results()

    def load_results(self):
        """Load and display results"""
        try:
            # Load results from pipeline
            results = self.pipeline.get_results()
            self.results_text.setText(str(results))
        except Exception as e:
            self.results_text.setText(f"Error loading results: {str(e)}")

    def export_results(self):
        """Export results to file"""
        file_name, _ = QFileDialog.getSaveFileName(
            self,
            "Export Results",
            "",
            "JSON files (*.json);;CSV files (*.csv);;All files (*.*)"
        )
        if file_name:
            try:
                self.pipeline.export_results(file_name)
                QMessageBox.information(self, "Success", "Results exported successfully!")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to export results: {str(e)}")

def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # Modern look across platforms
    
    # Set application-wide font
    font = QFont("Segoe UI", 9)
    app.setFont(font)
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()