"""
Job Management Interface for Deep-Sea eDNA Pipeline
"""

import streamlit as st
from src.pipeline.job_manager import get_job_queue, Job, JobStatus, JobPriority
import pandas as pd
import plotly.express as px
from datetime import datetime
import time

def format_duration(start_time, end_time=None):
    if not start_time:
        return "-"
    
    start = datetime.fromisoformat(start_time)
    end = datetime.fromisoformat(end_time) if end_time else datetime.now()
    duration = end - start
    
    hours = duration.seconds // 3600
    minutes = (duration.seconds % 3600) // 60
    seconds = duration.seconds % 60
    
    if hours > 0:
        return f"{hours}h {minutes}m"
    elif minutes > 0:
        return f"{minutes}m {seconds}s"
    else:
        return f"{seconds}s"

def render_jobs_page():
    st.title("Job Management")
    
    # Initialize job queue
    job_queue = get_job_queue()
    
    # Check authentication
    if not st.session_state.get('logged_in'):
        st.warning("Please log in to access job management.")
        return
    
    # Sidebar controls
    with st.sidebar:
        st.header("Job Controls")
        
        # New Job Form
        with st.form("new_job"):
            st.subheader("Create New Job")
            job_name = st.text_input("Job Name")
            job_type = st.selectbox(
                "Job Type",
                ["Quality Control", "Taxonomy Analysis", "Diversity Analysis", "Full Pipeline"]
            )
            priority = st.selectbox(
                "Priority",
                [p.name for p in JobPriority]
            )
            
            # Job parameters based on type
            parameters = {}
            if job_type == "Quality Control":
                parameters["min_quality"] = st.slider("Minimum Quality Score", 0, 40, 20)
                parameters["min_length"] = st.number_input("Minimum Read Length", 50, 1000, 100)
            elif job_type == "Taxonomy Analysis":
                parameters["confidence"] = st.slider("Confidence Threshold", 0.0, 1.0, 0.8)
                parameters["database"] = st.selectbox(
                    "Reference Database",
                    ["SILVA", "Greengenes", "UNITE"]
                )
            
            submitted = st.form_submit_button("Submit Job")
            if submitted and job_name:
                new_job = Job(
                    name=job_name,
                    job_type=job_type,
                    parameters=parameters,
                    user_id=st.session_state.username,
                    priority=JobPriority[priority]
                )
                job_id = job_queue.submit_job(new_job)
                st.success(f"Job submitted successfully! ID: {job_id}")
                time.sleep(2)
                st.rerun()
    
    # Main content area
    tab1, tab2 = st.tabs(["Active Jobs", "Job History"])
    
    with tab1:
        st.subheader("Active Jobs")
        
        # Get user's jobs
        user_jobs = job_queue.get_user_jobs(st.session_state.username)
        active_jobs = [
            job for job in user_jobs 
            if job.status in [JobStatus.PENDING, JobStatus.QUEUED, JobStatus.RUNNING]
        ]
        
        if not active_jobs:
            st.info("No active jobs")
        else:
            for job in active_jobs:
                with st.container():
                    col1, col2 = st.columns([3, 1])
                    
                    with col1:
                        st.markdown(f"**{job.name}** ({job.type})")
                        st.progress(job.progress)
                        st.caption(f"Started: {format_duration(job.started_at)}")
                    
                    with col2:
                        st.metric("Progress", f"{job.progress}%")
                        if job.status == JobStatus.RUNNING:
                            if st.button("Cancel", key=f"cancel_{job.id}"):
                                job_queue.cancel_job(job.id)
                                st.rerun()
    
    with tab2:
        st.subheader("Job History")
        
        # Filter controls
        col1, col2, col3 = st.columns(3)
        with col1:
            status_filter = st.multiselect(
                "Status",
                [status.name for status in JobStatus],
                default=[JobStatus.COMPLETED.name, JobStatus.FAILED.name]
            )
        with col2:
            type_filter = st.multiselect(
                "Job Type",
                list(set(job.type for job in user_jobs))
            )
        with col3:
            sort_by = st.selectbox(
                "Sort By",
                ["Newest First", "Oldest First", "Name", "Status"]
            )
        
        # Filter and sort jobs
        filtered_jobs = [
            job for job in user_jobs
            if (job.status.name in status_filter if status_filter else True) and
               (job.type in type_filter if type_filter else True)
        ]
        
        if sort_by == "Newest First":
            filtered_jobs.sort(key=lambda x: x.created_at, reverse=True)
        elif sort_by == "Oldest First":
            filtered_jobs.sort(key=lambda x: x.created_at)
        elif sort_by == "Name":
            filtered_jobs.sort(key=lambda x: x.name)
        else:  # Status
            filtered_jobs.sort(key=lambda x: x.status.name)
        
        # Display jobs table
        if not filtered_jobs:
            st.info("No jobs found matching the filters")
        else:
            job_data = []
            for job in filtered_jobs:
                job_data.append({
                    "Name": job.name,
                    "Type": job.type,
                    "Status": job.status.name,
                    "Created": job.created_at,
                    "Duration": format_duration(job.started_at, job.completed_at),
                    "Success": job.status == JobStatus.COMPLETED
                })
            
            df = pd.DataFrame(job_data)
            
            # Display summary charts
            col1, col2 = st.columns(2)
            
            with col1:
                fig = px.pie(
                    df,
                    names="Status",
                    title="Job Status Distribution"
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                fig = px.bar(
                    df,
                    x="Type",
                    color="Status",
                    title="Jobs by Type"
                )
                st.plotly_chart(fig, use_container_width=True)
            
            # Display detailed table
            st.dataframe(
                df,
                column_config={
                    "Name": st.column_config.TextColumn("Name"),
                    "Status": st.column_config.TextColumn("Status"),
                    "Success": st.column_config.CheckboxColumn("✓"),
                },
                hide_index=True
            )

if __name__ == "__main__":
    render_jobs_page()