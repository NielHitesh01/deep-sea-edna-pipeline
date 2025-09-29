"""
Job Management System for Deep-Sea eDNA Pipeline
Handles job scheduling, tracking, and resource management
"""

import uuid
import json
from datetime import datetime
from pathlib import Path
from enum import Enum
import threading
import queue
import time

class JobStatus(Enum):
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class JobPriority(Enum):
    LOW = 0
    NORMAL = 1
    HIGH = 2

class Job:
    def __init__(self, name, job_type, parameters, user_id, project_id=None, priority=JobPriority.NORMAL):
        self.id = str(uuid.uuid4())
        self.name = name
        self.type = job_type
        self.parameters = parameters
        self.user_id = user_id
        self.project_id = project_id
        self.priority = priority
        self.status = JobStatus.PENDING
        self.created_at = datetime.now().isoformat()
        self.started_at = None
        self.completed_at = None
        self.progress = 0
        self.error = None
        self.result = None
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "parameters": self.parameters,
            "user_id": self.user_id,
            "project_id": self.project_id,
            "priority": self.priority.name,
            "status": self.status.name,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "progress": self.progress,
            "error": self.error,
            "result": self.result
        }

class JobQueue:
    def __init__(self):
        self.queue = queue.PriorityQueue()
        self._jobs = {}
        self.max_concurrent_jobs = 4
        self.running_jobs = set()
        self._load_jobs()
        
        # Start job processing thread
        self.running = True
        self.process_thread = threading.Thread(target=self._process_jobs)
        self.process_thread.daemon = True
        self.process_thread.start()
    
    def _load_jobs(self):
        jobs_file = Path("config/jobs.json")
        if jobs_file.exists():
            with open(jobs_file, 'r') as f:
                jobs_data = json.load(f)
                for job_dict in jobs_data:
                    job = Job(
                        job_dict["name"],
                        job_dict["type"],
                        job_dict["parameters"],
                        job_dict["user_id"],
                        job_dict["project_id"],
                        JobPriority[job_dict["priority"]]
                    )
                    job.id = job_dict["id"]
                    job.status = JobStatus[job_dict["status"]]
                    job.created_at = job_dict["created_at"]
                    job.started_at = job_dict["started_at"]
                    job.completed_at = job_dict["completed_at"]
                    job.progress = job_dict["progress"]
                    job.error = job_dict["error"]
                    job.result = job_dict["result"]
                    
                    self._jobs[job.id] = job
                    if job.status == JobStatus.PENDING:
                        self.queue.put((-job.priority.value, job.id))
    
    def _save_jobs(self):
        jobs_file = Path("config/jobs.json")
        jobs_file.parent.mkdir(parents=True, exist_ok=True)
        with open(jobs_file, 'w') as f:
            json.dump([job.to_dict() for job in self._jobs.values()], f, indent=4)
    
    def submit_job(self, job):
        self._jobs[job.id] = job
        self.queue.put((-job.priority.value, job.id))
        self._save_jobs()
        return job.id
    
    def get_job(self, job_id):
        return self._jobs.get(job_id)
    
    def get_user_jobs(self, user_id):
        return [job for job in self._jobs.values() if job.user_id == user_id]
    
    def get_project_jobs(self, project_id):
        return [job for job in self._jobs.values() if job.project_id == project_id]
    
    def update_job_progress(self, job_id, progress, error=None, result=None):
        if job_id in self._jobs:
            job = self._jobs[job_id]
            job.progress = progress
            if error:
                job.error = error
                job.status = JobStatus.FAILED
            if result:
                job.result = result
            if progress >= 100 and not error:
                job.status = JobStatus.COMPLETED
                job.completed_at = datetime.now().isoformat()
            self._save_jobs()
    
    def cancel_job(self, job_id):
        if job_id in self._jobs:
            job = self._jobs[job_id]
            job.status = JobStatus.CANCELLED
            job.completed_at = datetime.now().isoformat()
            self._save_jobs()
    
    def _process_jobs(self):
        while self.running:
            if len(self.running_jobs) < self.max_concurrent_jobs:
                try:
                    # Get next job from queue
                    _, job_id = self.queue.get_nowait()
                    job = self._jobs[job_id]
                    
                    if job.status == JobStatus.PENDING:
                        job.status = JobStatus.RUNNING
                        job.started_at = datetime.now().isoformat()
                        self.running_jobs.add(job_id)
                        
                        # Start job processing in a new thread
                        thread = threading.Thread(
                            target=self._run_job,
                            args=(job,)
                        )
                        thread.daemon = True
                        thread.start()
                        
                except queue.Empty:
                    pass
            
            time.sleep(1)
    
    def _run_job(self, job):
        try:
            # Simulate job processing
            total_steps = 10
            for step in range(total_steps):
                if job.status == JobStatus.CANCELLED:
                    break
                
                progress = (step + 1) * 100 // total_steps
                self.update_job_progress(job.id, progress)
                time.sleep(2)  # Simulate work
            
            if job.status != JobStatus.CANCELLED:
                self.update_job_progress(
                    job.id,
                    100,
                    result={"status": "success", "message": "Job completed successfully"}
                )
        
        except Exception as e:
            self.update_job_progress(job.id, job.progress, error=str(e))
        
        finally:
            self.running_jobs.remove(job.id)
            self._save_jobs()

# Singleton instance for job queue
_job_queue = None

def get_job_queue():
    global _job_queue
    if _job_queue is None:
        _job_queue = JobQueue()
    return _job_queue