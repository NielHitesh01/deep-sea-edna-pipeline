"""
Authentication and Project Management for Deep-Sea eDNA Pipeline
"""

import streamlit as st
import json
from pathlib import Path
from datetime import datetime
import hashlib
import uuid

class UserManager:
    def __init__(self):
        self.users_file = Path("config/users.json")
        self.users_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.users_file.exists():
            self._create_default_users()
    
    def _create_default_users(self):
        default_users = {
            "admin": {
                "password_hash": self._hash_password("admin123"),
                "role": "admin",
                "created_at": datetime.now().isoformat()
            }
        }
        with open(self.users_file, 'w') as f:
            json.dump(default_users, f, indent=4)
    
    def _hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()
    
    def authenticate(self, username, password):
        if not self.users_file.exists():
            return False
        
        with open(self.users_file, 'r') as f:
            users = json.load(f)
        
        if username in users:
            if users[username]["password_hash"] == self._hash_password(password):
                return True
        return False
    
    def create_user(self, username, password, role="user"):
        if not self.users_file.exists():
            users = {}
        else:
            with open(self.users_file, 'r') as f:
                users = json.load(f)
        
        if username in users:
            return False, "Username already exists"
        
        users[username] = {
            "password_hash": self._hash_password(password),
            "role": role,
            "created_at": datetime.now().isoformat()
        }
        
        with open(self.users_file, 'w') as f:
            json.dump(users, f, indent=4)
        return True, "User created successfully"

class ProjectManager:
    def __init__(self):
        self.projects_dir = Path("projects")
        self.projects_dir.mkdir(parents=True, exist_ok=True)
        self.projects_file = self.projects_dir / "projects.json"
        if not self.projects_file.exists():
            self._create_projects_file()
    
    def _create_projects_file(self):
        with open(self.projects_file, 'w') as f:
            json.dump({"projects": []}, f, indent=4)
    
    def create_project(self, name, description, owner):
        with open(self.projects_file, 'r') as f:
            data = json.load(f)
        
        project_id = str(uuid.uuid4())
        project = {
            "id": project_id,
            "name": name,
            "description": description,
            "owner": owner,
            "created_at": datetime.now().isoformat(),
            "status": "active",
            "collaborators": [],
            "samples": []
        }
        
        data["projects"].append(project)
        
        with open(self.projects_file, 'w') as f:
            json.dump(data, f, indent=4)
        
        # Create project directory
        project_dir = self.projects_dir / project_id
        project_dir.mkdir(parents=True, exist_ok=True)
        (project_dir / "samples").mkdir(exist_ok=True)
        (project_dir / "results").mkdir(exist_ok=True)
        
        return project_id
    
    def get_user_projects(self, username):
        with open(self.projects_file, 'r') as f:
            data = json.load(f)
        
        return [
            project for project in data["projects"]
            if project["owner"] == username or username in project["collaborators"]
        ]
    
    def add_collaborator(self, project_id, username):
        with open(self.projects_file, 'r') as f:
            data = json.load(f)
        
        for project in data["projects"]:
            if project["id"] == project_id:
                if username not in project["collaborators"]:
                    project["collaborators"].append(username)
                    with open(self.projects_file, 'w') as f:
                        json.dump(data, f, indent=4)
                    return True
        return False

def render_auth_page():
    st.title("Deep-Sea eDNA Pipeline")
    
    user_manager = UserManager()
    project_manager = ProjectManager()
    
    # Initialize session state
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    if 'username' not in st.session_state:
        st.session_state.username = None
    
    if not st.session_state.logged_in:
        # Login/Register tabs
        tab1, tab2 = st.tabs(["Login", "Register"])
        
        with tab1:
            st.subheader("Login")
            username = st.text_input("Username", key="login_username")
            password = st.text_input("Password", type="password", key="login_password")
            
            if st.button("Login"):
                if user_manager.authenticate(username, password):
                    st.session_state.logged_in = True
                    st.session_state.username = username
                    st.rerun()
                else:
                    st.error("Invalid username or password")
        
        with tab2:
            st.subheader("Register")
            new_username = st.text_input("Username", key="register_username")
            new_password = st.text_input("Password", type="password", key="register_password")
            confirm_password = st.text_input("Confirm Password", type="password")
            
            if st.button("Register"):
                if new_password != confirm_password:
                    st.error("Passwords do not match")
                else:
                    success, message = user_manager.create_user(new_username, new_password)
                    if success:
                        st.success(message)
                    else:
                        st.error(message)
    
    else:
        # Project Management Interface
        st.sidebar.title(f"Welcome, {st.session_state.username}")
        if st.sidebar.button("Logout"):
            st.session_state.logged_in = False
            st.session_state.username = None
            st.rerun()
        
        # Project List
        st.subheader("Your Projects")
        projects = project_manager.get_user_projects(st.session_state.username)
        
        if not projects:
            st.info("No projects found. Create your first project!")
        else:
            for project in projects:
                with st.expander(f"📁 {project['name']}"):
                    st.write(f"**Description:** {project['description']}")
                    st.write(f"**Created:** {project['created_at']}")
                    st.write(f"**Status:** {project['status']}")
                    st.write("**Collaborators:**")
                    for collab in project["collaborators"]:
                        st.write(f"- {collab}")
                    
                    # Project actions
                    col1, col2 = st.columns(2)
                    with col1:
                        st.button("Open Project", key=f"open_{project['id']}")
                    with col2:
                        st.button("Share", key=f"share_{project['id']}")
        
        # Create New Project
        st.subheader("Create New Project")
        with st.form("new_project"):
            project_name = st.text_input("Project Name")
            project_description = st.text_area("Description")
            submitted = st.form_submit_button("Create Project")
            
            if submitted and project_name:
                project_id = project_manager.create_project(
                    project_name,
                    project_description,
                    st.session_state.username
                )
                st.success(f"Project created successfully! ID: {project_id}")
                st.rerun()

if __name__ == "__main__":
    render_auth_page()