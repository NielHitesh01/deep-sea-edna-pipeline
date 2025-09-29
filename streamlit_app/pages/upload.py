"""
File Upload and Management System for Deep-Sea eDNA Pipeline
"""

import streamlit as st
import pandas as pd
from pathlib import Path
import shutil
import json
import uuid
from datetime import datetime
import gzip
import os
from Bio import SeqIO
from src.pipeline.job_manager import get_job_queue, Job, JobPriority

class FileManager:
    def __init__(self):
        self.uploads_dir = Path("uploads")
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_file = self.uploads_dir / "metadata.json"
        self._load_metadata()
    
    def _load_metadata(self):
        if self.metadata_file.exists():
            with open(self.metadata_file, 'r') as f:
                self.metadata = json.load(f)
        else:
            self.metadata = {"files": {}}
            self._save_metadata()
    
    def _save_metadata(self):
        with open(self.metadata_file, 'w') as f:
            json.dump(self.metadata, f, indent=4)
    
    def save_file(self, file, user_id, project_id=None, description=None):
        """Save uploaded file and return file metadata"""
        file_id = str(uuid.uuid4())
        original_filename = file.name
        
        # Create user directory
        user_dir = self.uploads_dir / user_id
        user_dir.mkdir(exist_ok=True)
        
        # Determine file type and validate
        file_type = self._get_file_type(original_filename)
        if not file_type:
            raise ValueError("Unsupported file type. Please upload FASTQ or FASTA files.")
        
        # Save file
        file_path = user_dir / f"{file_id}{file_type}"
        with open(file_path, 'wb') as f:
            f.write(file.getbuffer())
        
        # Get file stats
        stats = self._analyze_file(file_path)
        
        # Update metadata
        metadata = {
            "id": file_id,
            "original_name": original_filename,
            "user_id": user_id,
            "project_id": project_id,
            "description": description,
            "upload_date": datetime.now().isoformat(),
            "file_type": file_type,
            "file_size": os.path.getsize(file_path),
            "stats": stats,
            "status": "ready",
            "processing_history": []
        }
        
        self.metadata["files"][file_id] = metadata
        self._save_metadata()
        
        return metadata
    
    def _get_file_type(self, filename):
        """Determine file type from filename"""
        lower_name = filename.lower()
        if lower_name.endswith(('.fastq', '.fq', '.fastq.gz', '.fq.gz')):
            return '.fastq.gz'
        elif lower_name.endswith(('.fasta', '.fa', '.fasta.gz', '.fa.gz')):
            return '.fasta.gz'
        return None
    
    def _analyze_file(self, file_path):
        """Analyze sequence file and return basic statistics"""
        stats = {
            "sequence_count": 0,
            "min_length": float('inf'),
            "max_length": 0,
            "total_bases": 0
        }
        
        # Determine if file is gzipped
        opener = gzip.open if str(file_path).endswith('.gz') else open
        
        # Determine file format
        file_format = 'fastq' if '.fastq' in str(file_path) else 'fasta'
        
        try:
            with opener(file_path, "rt") as handle:
                for record in SeqIO.parse(handle, file_format):
                    stats["sequence_count"] += 1
                    seq_length = len(record.seq)
                    stats["min_length"] = min(stats["min_length"], seq_length)
                    stats["max_length"] = max(stats["max_length"], seq_length)
                    stats["total_bases"] += seq_length
                    
                    # Sample first 1000 sequences only
                    if stats["sequence_count"] >= 1000:
                        stats["note"] = "Stats based on first 1000 sequences"
                        break
        
        except Exception as e:
            raise ValueError(f"Error analyzing file: {str(e)}")
        
        if stats["sequence_count"] > 0:
            stats["avg_length"] = stats["total_bases"] / stats["sequence_count"]
        
        return stats
    
    def get_user_files(self, user_id, project_id=None):
        """Get list of files for a user/project"""
        return [
            metadata for metadata in self.metadata["files"].values()
            if metadata["user_id"] == user_id and
            (project_id is None or metadata["project_id"] == project_id)
        ]
    
    def get_file_metadata(self, file_id):
        """Get metadata for a specific file"""
        return self.metadata["files"].get(file_id)
    
    def delete_file(self, file_id, user_id):
        """Delete file and its metadata"""
        if file_id in self.metadata["files"]:
            metadata = self.metadata["files"][file_id]
            
            # Check ownership
            if metadata["user_id"] != user_id:
                raise PermissionError("You don't have permission to delete this file")
            
            # Delete file
            file_path = self.uploads_dir / user_id / f"{file_id}{metadata['file_type']}"
            if file_path.exists():
                file_path.unlink()
            
            # Remove metadata
            del self.metadata["files"][file_id]
            self._save_metadata()
            return True
        return False
    
    def update_file_status(self, file_id, status, processing_info=None):
        """Update file status and processing history"""
        if file_id in self.metadata["files"]:
            self.metadata["files"][file_id]["status"] = status
            if processing_info:
                self.metadata["files"][file_id]["processing_history"].append({
                    "timestamp": datetime.now().isoformat(),
                    "status": status,
                    "info": processing_info
                })
            self._save_metadata()

def render_upload_page():
    st.title("File Upload and Management")
    
    # Initialize file manager
    file_manager = FileManager()
    job_queue = get_job_queue()
    
    # Check authentication
    if not st.session_state.get('logged_in'):
        st.warning("Please log in to upload files.")
        return
    
    # File Upload Section
    st.header("Upload Files")
    
    uploaded_file = st.file_uploader(
        "Choose a FASTQ/FASTA file",
        type=['fastq', 'fq', 'fasta', 'fa', 'gz']
    )
    
    description = st.text_area("File Description (optional)")
    
    if uploaded_file and st.button("Upload"):
        try:
            with st.spinner("Uploading and analyzing file..."):
                metadata = file_manager.save_file(
                    uploaded_file,
                    st.session_state.username,
                    description=description
                )
                
                # Create processing job
                job = Job(
                    name=f"Process {metadata['original_name']}",
                    job_type="Quality Control",
                    parameters={"file_id": metadata['id']},
                    user_id=st.session_state.username,
                    priority=JobPriority.NORMAL
                )
                job_queue.submit_job(job)
                
                st.success("File uploaded successfully!")
                st.rerun()
        
        except Exception as e:
            st.error(f"Error uploading file: {str(e)}")
    
    # File Management Section
    st.header("Your Files")
    
    user_files = file_manager.get_user_files(st.session_state.username)
    if not user_files:
        st.info("No files uploaded yet.")
    else:
        # File statistics
        st.subheader("File Statistics")
        stats_df = pd.DataFrame([
            {
                "Filename": f["original_name"],
                "Type": f["file_type"],
                "Size (MB)": f["file_size"] / (1024 * 1024),
                "Sequences": f["stats"]["sequence_count"],
                "Avg Length": round(f["stats"]["avg_length"], 2),
                "Status": f["status"]
            }
            for f in user_files
        ])
        
        st.dataframe(
            stats_df,
            column_config={
                "Size (MB)": st.column_config.NumberColumn(
                    "Size (MB)",
                    format="%.2f MB"
                ),
                "Status": st.column_config.TextColumn(
                    "Status",
                    help="Current status of the file"
                )
            },
            hide_index=True
        )
        
        # Individual file management
        st.subheader("File Details")
        for file_meta in user_files:
            with st.expander(f"📄 {file_meta['original_name']}"):
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.write("**Details:**")
                    st.write(f"Upload Date: {file_meta['upload_date']}")
                    st.write(f"File Type: {file_meta['file_type']}")
                    st.write(f"Status: {file_meta['status']}")
                    
                    if file_meta['description']:
                        st.write("Description:", file_meta['description'])
                
                with col2:
                    st.write("**Actions:**")
                    if st.button("Delete", key=f"del_{file_meta['id']}"):
                        if file_manager.delete_file(file_meta['id'], st.session_state.username):
                            st.success("File deleted successfully!")
                            st.rerun()
                        else:
                            st.error("Error deleting file")
                    
                    if file_meta['status'] == 'ready':
                        if st.button("Process", key=f"proc_{file_meta['id']}"):
                            job = Job(
                                name=f"Process {file_meta['original_name']}",
                                job_type="Quality Control",
                                parameters={"file_id": file_meta['id']},
                                user_id=st.session_state.username,
                                priority=JobPriority.NORMAL
                            )
                            job_queue.submit_job(job)
                            st.success("Processing job submitted!")
                            st.rerun()
                
                # Show processing history
                if file_meta['processing_history']:
                    st.write("**Processing History:**")
                    for entry in file_meta['processing_history']:
                        st.write(f"- {entry['timestamp']}: {entry['status']}")
                        if entry.get('info'):
                            st.write(f"  {entry['info']}")

if __name__ == "__main__":
    render_upload_page()