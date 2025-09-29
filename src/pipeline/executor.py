"""
Pipeline Executor for Deep-Sea eDNA Analysis
"""

import os
from pathlib import Path
import json
import logging
from enum import Enum
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from .quality_control import QualityControl
from ..pipeline.job_manager import get_job_queue, JobStatus

class PipelineStage(Enum):
    QUALITY_CONTROL = "quality_control"
    TAXONOMY_ANALYSIS = "taxonomy_analysis"
    DIVERSITY_ANALYSIS = "diversity_analysis"

class PipelineExecutor:
    def __init__(self, workspace_dir):
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        self.temp_dir = self.workspace_dir / "temp"
        self.results_dir = self.workspace_dir / "results"
        self.logs_dir = self.workspace_dir / "logs"
        
        for directory in [self.temp_dir, self.results_dir, self.logs_dir]:
            directory.mkdir(exist_ok=True)
        
        # Set up logging
        self._setup_logging()
        
        # Initialize job queue
        self.job_queue = get_job_queue()
    
    def _setup_logging(self):
        """Configure logging for the pipeline"""
        log_file = self.logs_dir / f"pipeline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger("PipelineExecutor")
    
    def execute_job(self, job_id):
        """Execute a pipeline job"""
        try:
            # Get job details
            job = self.job_queue.get_job(job_id)
            if not job:
                raise ValueError(f"Job {job_id} not found")
            
            self.logger.info(f"Starting execution of job {job_id}: {job.name}")
            
            # Create job workspace
            job_dir = self.workspace_dir / job_id
            job_dir.mkdir(exist_ok=True)
            
            # Execute pipeline stages based on job type
            if job.type == "Quality Control":
                self._execute_quality_control(job, job_dir)
            elif job.type == "Full Pipeline":
                self._execute_full_pipeline(job, job_dir)
            else:
                raise ValueError(f"Unknown job type: {job.type}")
            
            self.logger.info(f"Job {job_id} completed successfully")
            
            # Update job status
            self.job_queue.update_job_progress(
                job_id,
                100,
                result={"status": "success", "output_dir": str(job_dir)}
            )
        
        except Exception as e:
            self.logger.error(f"Error executing job {job_id}: {str(e)}", exc_info=True)
            self.job_queue.update_job_progress(job_id, job.progress, error=str(e))
    
    def _execute_quality_control(self, job, job_dir):
        """Execute quality control stage"""
        self.logger.info("Starting Quality Control stage")
        
        # Get parameters
        params = job.parameters
        min_quality = params.get("min_quality", 20)
        min_length = params.get("min_length", 100)
        
        # Initialize QC
        qc = QualityControl(min_quality=min_quality, min_length=min_length)
        
        # Process file
        input_file = params["input_file"]
        output_file = job_dir / "filtered_sequences.fastq.gz"
        stats_file = job_dir / "qc_stats.json"
        
        def progress_callback(progress):
            self.job_queue.update_job_progress(job.id, progress)
        
        qc.process_file(input_file, output_file, progress_callback)
        
        # Save statistics
        qc.save_stats(stats_file)
        
        self.logger.info("Quality Control stage completed")
        return {
            "output_file": str(output_file),
            "stats_file": str(stats_file)
        }
    
    def _execute_full_pipeline(self, job, job_dir):
        """Execute full analysis pipeline"""
        self.logger.info("Starting Full Pipeline execution")
        
        # Track progress for each stage
        total_stages = len(PipelineStage)
        current_stage = 0
        
        # Quality Control
        current_stage += 1
        progress = (current_stage / total_stages) * 100
        self.job_queue.update_job_progress(job.id, progress)
        
        qc_results = self._execute_quality_control(job, job_dir / "quality_control")
        
        # Future stages will be added here
        # - Taxonomy Analysis
        # - Diversity Analysis
        
        self.logger.info("Full Pipeline execution completed")
        return {
            "quality_control": qc_results,
            # Additional results will be added here
        }
    
    def get_job_results(self, job_id):
        """Get results for a completed job"""
        job = self.job_queue.get_job(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")
        
        if job.status != JobStatus.COMPLETED:
            raise ValueError(f"Job {job_id} is not completed")
        
        job_dir = self.workspace_dir / job_id
        if not job_dir.exists():
            raise ValueError(f"Results directory for job {job_id} not found")
        
        results = {
            "job_id": job_id,
            "job_name": job.name,
            "job_type": job.type,
            "completion_time": job.completed_at,
            "output_files": []
        }
        
        # Collect output files
        for file_path in job_dir.rglob("*"):
            if file_path.is_file():
                results["output_files"].append({
                    "path": str(file_path.relative_to(job_dir)),
                    "size": file_path.stat().st_size,
                    "modified": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
                })
        
        return results

# Example usage
if __name__ == "__main__":
    # Initialize pipeline executor
    executor = PipelineExecutor("workspace")
    
    # Example job parameters
    job_params = {
        "input_file": "test_data/sample.fastq.gz",
        "min_quality": 20,
        "min_length": 100
    }
    
    # Create and submit a job
    job_queue = get_job_queue()
    job = job_queue.submit_job("Test QC", "Quality Control", job_params, "test_user")
    
    # Execute the job
    executor.execute_job(job.id)
    
    # Get results
    results = executor.get_job_results(job.id)
    print(json.dumps(results, indent=2))