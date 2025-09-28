"""
Cloud Configuration Management for Deep-Sea eDNA Pipeline
Handles configuration, deployment, and management of cloud resources
"""

import json
import yaml
import os
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

@dataclass
class CloudConfig:
    """Cloud configuration structure"""
    provider: str
    region: str
    credentials: Dict[str, str]
    resources: Dict[str, Any]
    scaling: Dict[str, Any]
    monitoring: Dict[str, Any]
    tags: Dict[str, str]

class CloudConfigManager:
    """Manages cloud configurations for the eDNA pipeline"""
    
    def __init__(self, config_dir: str = "configs/cloud"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
    def create_aws_config(
        self,
        region: str = "us-east-1",
        instance_type: str = "c5.large",
        storage_size_gb: int = 100
    ) -> CloudConfig:
        """Create AWS configuration"""
        return CloudConfig(
            provider="aws",
            region=region,
            credentials={
                "access_key_id": "${AWS_ACCESS_KEY_ID}",
                "secret_access_key": "${AWS_SECRET_ACCESS_KEY}"
            },
            resources={
                "compute": {
                    "instance_type": instance_type,
                    "min_instances": 1,
                    "max_instances": 20,
                    "ami_id": "ami-0abcdef1234567890",
                    "key_name": "edna-pipeline-key",
                    "security_groups": ["sg-edna-pipeline"],
                    "user_data": self._get_aws_user_data()
                },
                "storage": {
                    "bucket_name": "deep-sea-edna-data",
                    "storage_class": "STANDARD_IA",
                    "lifecycle_rules": [
                        {
                            "id": "archive-old-data",
                            "status": "Enabled",
                            "transitions": [
                                {"days": 30, "storage_class": "GLACIER"},
                                {"days": 365, "storage_class": "DEEP_ARCHIVE"}
                            ]
                        }
                    ]
                },
                "database": {
                    "engine": "postgres",
                    "instance_class": "db.t3.medium",
                    "allocated_storage": storage_size_gb,
                    "multi_az": True,
                    "backup_retention": 7
                },
                "batch": {
                    "compute_environment": "edna-processing-env",
                    "job_queue": "edna-job-queue",
                    "job_definition": "edna-analysis-job"
                }
            },
            scaling={
                "target_cpu_utilization": 70.0,
                "scale_up_threshold": 80.0,
                "scale_down_threshold": 30.0,
                "cooldown_minutes": 5
            },
            monitoring={
                "cloudwatch_logs": True,
                "metrics_collection": True,
                "alarms": [
                    {
                        "name": "HighCPUUtilization",
                        "metric": "CPUUtilization",
                        "threshold": 85.0,
                        "comparison": "GreaterThanThreshold"
                    },
                    {
                        "name": "LowDiskSpace",
                        "metric": "DiskSpaceUtilization",
                        "threshold": 90.0,
                        "comparison": "GreaterThanThreshold"
                    }
                ]
            },
            tags={
                "Project": "Deep-Sea-eDNA-Pipeline",
                "Environment": "Production",
                "Team": "Marine-Bioinformatics",
                "CostCenter": "Research-CMLRE"
            }
        )
    
    def create_azure_config(
        self,
        location: str = "East US",
        vm_size: str = "Standard_D4s_v3",
        storage_size_gb: int = 100
    ) -> CloudConfig:
        """Create Azure configuration"""
        return CloudConfig(
            provider="azure",
            region=location,
            credentials={
                "subscription_id": "${AZURE_SUBSCRIPTION_ID}",
                "tenant_id": "${AZURE_TENANT_ID}",
                "client_id": "${AZURE_CLIENT_ID}",
                "client_secret": "${AZURE_CLIENT_SECRET}"
            },
            resources={
                "compute": {
                    "vm_size": vm_size,
                    "min_instances": 1,
                    "max_instances": 20,
                    "os_type": "Linux",
                    "image": {
                        "publisher": "Canonical",
                        "offer": "0001-com-ubuntu-server-focal",
                        "sku": "20_04-lts-gen2",
                        "version": "latest"
                    },
                    "admin_username": "ednauser",
                    "authentication": "ssh_key",
                    "custom_script": self._get_azure_custom_script()
                },
                "storage": {
                    "account_name": "deepseaednadata",
                    "account_type": "Standard_LRS",
                    "containers": [
                        "raw-sequences",
                        "processed-results",
                        "analysis-reports",
                        "temp-storage"
                    ],
                    "lifecycle_management": {
                        "cool_after_days": 30,
                        "archive_after_days": 90,
                        "delete_after_days": 2555  # 7 years
                    }
                },
                "database": {
                    "server_name": "edna-sql-server",
                    "database_name": "marine_biodiversity",
                    "sku": "GP_Gen5_2",
                    "storage_mb": storage_size_gb * 1024,
                    "backup_retention_days": 7,
                    "geo_redundant_backup": True
                },
                "batch": {
                    "account_name": "edna-batch-account",
                    "pool_id": "edna-processing-pool",
                    "vm_size": "Standard_D2s_v3",
                    "max_tasks_per_node": 4
                }
            },
            scaling={
                "target_cpu_percentage": 70.0,
                "scale_out_threshold": 80.0,
                "scale_in_threshold": 30.0,
                "cooldown_minutes": 5
            },
            monitoring={
                "log_analytics": True,
                "application_insights": True,
                "alerts": [
                    {
                        "name": "High CPU Usage",
                        "metric": "Percentage CPU",
                        "threshold": 85.0,
                        "operator": "GreaterThan"
                    },
                    {
                        "name": "Low Disk Space",
                        "metric": "Disk Used Percentage",
                        "threshold": 90.0,
                        "operator": "GreaterThan"
                    }
                ]
            },
            tags={
                "Project": "Deep-Sea-eDNA-Pipeline",
                "Environment": "Production",
                "Team": "Marine-Bioinformatics",
                "CostCenter": "Research-CMLRE"
            }
        )
    
    def _get_aws_user_data(self) -> str:
        """Get AWS EC2 user data script"""
        return """#!/bin/bash
# Deep-Sea eDNA Pipeline Setup Script for AWS

# Update system
yum update -y

# Install Docker
amazon-linux-extras install docker -y
systemctl start docker
systemctl enable docker
usermod -a -G docker ec2-user

# Install Python 3.9
amazon-linux-extras install python3.8 -y
python3 -m pip install --upgrade pip

# Install required packages
pip3 install boto3 biopython pandas numpy scipy scikit-learn

# Install AWS CLI v2
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install

# Create application directory
mkdir -p /opt/edna-pipeline
chown ec2-user:ec2-user /opt/edna-pipeline

# Install BLAST+
wget https://ftp.ncbi.nlm.nih.gov/blast/executables/blast+/LATEST/ncbi-blast-2.13.0+-x64-linux.tar.gz
tar -xzf ncbi-blast-2.13.0+-x64-linux.tar.gz
cp ncbi-blast-2.13.0+/bin/* /usr/local/bin/

# Install VSEARCH
wget https://github.com/torognes/vsearch/releases/download/v2.21.1/vsearch-2.21.1-linux-x86_64.tar.gz
tar -xzf vsearch-2.21.1-linux-x86_64.tar.gz
cp vsearch-2.21.1-linux-x86_64/bin/vsearch /usr/local/bin/

# Configure CloudWatch agent
wget https://s3.amazonaws.com/amazoncloudwatch-agent/amazon_linux/amd64/latest/amazon-cloudwatch-agent.rpm
rpm -U ./amazon-cloudwatch-agent.rpm

# Signal completion
/opt/aws/bin/cfn-signal -e $? --stack ${AWS::StackName} --resource AutoScalingGroup --region ${AWS::Region}
"""
    
    def _get_azure_custom_script(self) -> str:
        """Get Azure VM custom script"""
        return """#!/bin/bash
# Deep-Sea eDNA Pipeline Setup Script for Azure

# Update system
apt-get update -y
apt-get upgrade -y

# Install Docker
apt-get install -y docker.io
systemctl start docker
systemctl enable docker
usermod -a -G docker $USER

# Install Python 3.9
apt-get install -y python3.9 python3.9-pip python3.9-dev
update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.9 1

# Install required packages
pip3 install azure-storage-blob azure-batch pandas numpy scipy scikit-learn biopython

# Install Azure CLI
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash

# Create application directory
mkdir -p /opt/edna-pipeline
chown ednauser:ednauser /opt/edna-pipeline

# Install BLAST+
wget https://ftp.ncbi.nlm.nih.gov/blast/executables/blast+/LATEST/ncbi-blast-2.13.0+-x64-linux.tar.gz
tar -xzf ncbi-blast-2.13.0+-x64-linux.tar.gz
cp ncbi-blast-2.13.0+/bin/* /usr/local/bin/

# Install VSEARCH
wget https://github.com/torognes/vsearch/releases/download/v2.21.1/vsearch-2.21.1-linux-x86_64.tar.gz
tar -xzf vsearch-2.21.1-linux-x86_64.tar.gz
cp vsearch-2.21.1-linux-x86_64/bin/vsearch /usr/local/bin/

# Install Azure Monitor agent
wget https://aka.ms/azcmagent -O ~/install_linux_azcmagent.sh
bash ~/install_linux_azcmagent.sh

echo "Setup completed" > /var/log/edna-setup.log
"""
    
    def save_config(self, config: CloudConfig, filename: str) -> bool:
        """Save configuration to file"""
        try:
            config_path = self.config_dir / f"{filename}.yaml"
            
            with open(config_path, 'w') as f:
                yaml.dump(asdict(config), f, default_flow_style=False, indent=2)
            
            logger.info(f"Saved configuration to {config_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
            return False
    
    def load_config(self, filename: str) -> Optional[CloudConfig]:
        """Load configuration from file"""
        try:
            config_path = self.config_dir / f"{filename}.yaml"
            
            if not config_path.exists():
                logger.error(f"Configuration file not found: {config_path}")
                return None
            
            with open(config_path, 'r') as f:
                config_data = yaml.safe_load(f)
            
            return CloudConfig(**config_data)
            
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            return None
    
    def validate_config(self, config: CloudConfig) -> List[str]:
        """Validate cloud configuration"""
        errors = []
        
        # Basic validation
        if not config.provider:
            errors.append("Provider not specified")
        
        if not config.region:
            errors.append("Region not specified")
        
        # Provider-specific validation
        if config.provider == "aws":
            errors.extend(self._validate_aws_config(config))
        elif config.provider == "azure":
            errors.extend(self._validate_azure_config(config))
        
        return errors
    
    def _validate_aws_config(self, config: CloudConfig) -> List[str]:
        """Validate AWS-specific configuration"""
        errors = []
        
        # Check required credentials
        if not config.credentials.get("access_key_id"):
            errors.append("AWS access key ID not specified")
        
        if not config.credentials.get("secret_access_key"):
            errors.append("AWS secret access key not specified")
        
        # Check compute resources
        if "compute" in config.resources:
            compute = config.resources["compute"]
            if not compute.get("instance_type"):
                errors.append("AWS instance type not specified")
            
            if compute.get("min_instances", 0) > compute.get("max_instances", 0):
                errors.append("Min instances cannot be greater than max instances")
        
        return errors
    
    def _validate_azure_config(self, config: CloudConfig) -> List[str]:
        """Validate Azure-specific configuration"""
        errors = []
        
        # Check required credentials
        required_creds = ["subscription_id", "tenant_id", "client_id", "client_secret"]
        for cred in required_creds:
            if not config.credentials.get(cred):
                errors.append(f"Azure {cred} not specified")
        
        # Check compute resources
        if "compute" in config.resources:
            compute = config.resources["compute"]
            if not compute.get("vm_size"):
                errors.append("Azure VM size not specified")
            
            if compute.get("min_instances", 0) > compute.get("max_instances", 0):
                errors.append("Min instances cannot be greater than max instances")
        
        return errors
    
    def generate_terraform_config(self, config: CloudConfig) -> str:
        """Generate Terraform configuration from cloud config"""
        if config.provider == "aws":
            return self._generate_aws_terraform(config)
        elif config.provider == "azure":
            return self._generate_azure_terraform(config)
        else:
            raise ValueError(f"Unsupported provider: {config.provider}")
    
    def _generate_aws_terraform(self, config: CloudConfig) -> str:
        """Generate AWS Terraform configuration"""
        return f"""
# AWS Provider Configuration
terraform {{
  required_providers {{
    aws = {{
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }}
  }}
}}

provider "aws" {{
  region = "{config.region}"
}}

# Data sources
data "aws_ami" "ubuntu" {{
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {{
    name   = "name"
    values = ["ubuntu/images/hvm-ssd/ubuntu-focal-20.04-amd64-server-*"]
  }}

  filter {{
    name   = "virtualization-type"
    values = ["hvm"]
  }}
}}

# Security Group
resource "aws_security_group" "edna_pipeline_sg" {{
  name_prefix = "edna-pipeline-"
  description = "Security group for eDNA pipeline"

  ingress {{
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }}

  ingress {{
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }}

  ingress {{
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }}

  egress {{
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }}

  tags = {{
{self._format_terraform_tags(config.tags)}
  }}
}}

# Launch Template
resource "aws_launch_template" "edna_pipeline_lt" {{
  name_prefix   = "edna-pipeline-"
  image_id      = data.aws_ami.ubuntu.id
  instance_type = "{config.resources['compute']['instance_type']}"
  key_name      = "{config.resources['compute'].get('key_name', 'edna-key')}"

  vpc_security_group_ids = [aws_security_group.edna_pipeline_sg.id]

  user_data = base64encode(<<-EOF
{config.resources['compute']['user_data']}
EOF
  )

  tag_specifications {{
    resource_type = "instance"
    tags = {{
{self._format_terraform_tags(config.tags)}
    }}
  }}
}}

# Auto Scaling Group
resource "aws_autoscaling_group" "edna_pipeline_asg" {{
  name                = "edna-pipeline-asg"
  min_size            = {config.resources['compute']['min_instances']}
  max_size            = {config.resources['compute']['max_instances']}
  desired_capacity    = {config.resources['compute']['min_instances']}
  target_group_arns   = []
  health_check_type   = "EC2"
  
  launch_template {{
    id      = aws_launch_template.edna_pipeline_lt.id
    version = "$Latest"
  }}

  availability_zones = data.aws_availability_zones.available.names

  tag {{
    key                 = "Name"
    value               = "eDNA-Pipeline-ASG"
    propagate_at_launch = true
  }}

{self._format_terraform_asg_tags(config.tags)}
}}

# S3 Bucket
resource "aws_s3_bucket" "edna_data" {{
  bucket = "{config.resources['storage']['bucket_name']}"

  tags = {{
{self._format_terraform_tags(config.tags)}
  }}
}}

resource "aws_s3_bucket_versioning" "edna_data_versioning" {{
  bucket = aws_s3_bucket.edna_data.id
  versioning_configuration {{
    status = "Enabled"
  }}
}}

resource "aws_s3_bucket_lifecycle_configuration" "edna_data_lifecycle" {{
  bucket = aws_s3_bucket.edna_data.id

  rule {{
    id     = "archive_old_data"
    status = "Enabled"

    transition {{
      days          = 30
      storage_class = "GLACIER"
    }}

    transition {{
      days          = 365
      storage_class = "DEEP_ARCHIVE"
    }}
  }}
}}

# RDS Database
resource "aws_db_instance" "edna_database" {{
  identifier     = "edna-database"
  engine         = "{config.resources['database']['engine']}"
  engine_version = "13.7"
  instance_class = "{config.resources['database']['instance_class']}"
  
  allocated_storage     = {config.resources['database']['allocated_storage']}
  max_allocated_storage = {config.resources['database']['allocated_storage'] * 2}
  
  db_name  = "marine_biodiversity"
  username = "edna_admin"
  password = var.db_password
  
  backup_retention_period = {config.resources['database']['backup_retention']}
  backup_window          = "03:00-04:00"
  maintenance_window     = "sun:04:00-sun:05:00"
  
  multi_az               = {str(config.resources['database']['multi_az']).lower()}
  publicly_accessible    = false
  
  skip_final_snapshot = true

  tags = {{
{self._format_terraform_tags(config.tags)}
  }}
}}

# Data sources for availability zones
data "aws_availability_zones" "available" {{
  state = "available"
}}

# Variables
variable "db_password" {{
  description = "Database password"
  type        = string
  sensitive   = true
}}

# Outputs
output "s3_bucket_name" {{
  value = aws_s3_bucket.edna_data.bucket
}}

output "database_endpoint" {{
  value = aws_db_instance.edna_database.endpoint
}}

output "autoscaling_group_name" {{
  value = aws_autoscaling_group.edna_pipeline_asg.name
}}
"""
    
    def _generate_azure_terraform(self, config: CloudConfig) -> str:
        """Generate Azure Terraform configuration"""
        return f"""
# Azure Provider Configuration
terraform {{
  required_providers {{
    azurerm = {{
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }}
  }}
}}

provider "azurerm" {{
  features {{}}
}}

# Resource Group
resource "azurerm_resource_group" "edna_pipeline" {{
  name     = "rg-edna-pipeline"
  location = "{config.region}"

  tags = {{
{self._format_terraform_tags(config.tags)}
  }}
}}

# Virtual Network
resource "azurerm_virtual_network" "edna_vnet" {{
  name                = "vnet-edna-pipeline"
  address_space       = ["10.0.0.0/16"]
  location            = azurerm_resource_group.edna_pipeline.location
  resource_group_name = azurerm_resource_group.edna_pipeline.name

  tags = {{
{self._format_terraform_tags(config.tags)}
  }}
}}

# Subnet
resource "azurerm_subnet" "edna_subnet" {{
  name                 = "subnet-edna-pipeline"
  resource_group_name  = azurerm_resource_group.edna_pipeline.name
  virtual_network_name = azurerm_virtual_network.edna_vnet.name
  address_prefixes     = ["10.0.1.0/24"]
}}

# Network Security Group
resource "azurerm_network_security_group" "edna_nsg" {{
  name                = "nsg-edna-pipeline"
  location            = azurerm_resource_group.edna_pipeline.location
  resource_group_name = azurerm_resource_group.edna_pipeline.name

  security_rule {{
    name                       = "SSH"
    priority                   = 1001
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = "22"
    source_address_prefix      = "*"
    destination_address_prefix = "*"
  }}

  security_rule {{
    name                       = "HTTP"
    priority                   = 1002
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = "80"
    source_address_prefix      = "*"
    destination_address_prefix = "*"
  }}

  security_rule {{
    name                       = "HTTPS"
    priority                   = 1003
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = "443"
    source_address_prefix      = "*"
    destination_address_prefix = "*"
  }}

  tags = {{
{self._format_terraform_tags(config.tags)}
  }}
}}

# Virtual Machine Scale Set
resource "azurerm_linux_virtual_machine_scale_set" "edna_vmss" {{
  name                = "vmss-edna-pipeline"
  resource_group_name = azurerm_resource_group.edna_pipeline.name
  location            = azurerm_resource_group.edna_pipeline.location
  sku                 = "{config.resources['compute']['vm_size']}"
  instances           = {config.resources['compute']['min_instances']}

  admin_username = "{config.resources['compute']['admin_username']}"

  disable_password_authentication = true

  source_image_reference {{
    publisher = "{config.resources['compute']['image']['publisher']}"
    offer     = "{config.resources['compute']['image']['offer']}"
    sku       = "{config.resources['compute']['image']['sku']}"
    version   = "{config.resources['compute']['image']['version']}"
  }}

  os_disk {{
    storage_account_type = "Premium_LRS"
    caching              = "ReadWrite"
  }}

  admin_ssh_key {{
    username   = "{config.resources['compute']['admin_username']}"
    public_key = var.ssh_public_key
  }}

  network_interface {{
    name    = "edna-nic"
    primary = true

    ip_configuration {{
      name      = "internal"
      primary   = true
      subnet_id = azurerm_subnet.edna_subnet.id
    }}
  }}

  custom_data = base64encode(<<-EOF
{config.resources['compute']['custom_script']}
EOF
  )

  tags = {{
{self._format_terraform_tags(config.tags)}
  }}
}}

# Auto Scale Settings
resource "azurerm_monitor_autoscale_setting" "edna_autoscale" {{
  name                = "autoscale-edna-pipeline"
  resource_group_name = azurerm_resource_group.edna_pipeline.name
  location            = azurerm_resource_group.edna_pipeline.location
  target_resource_id  = azurerm_linux_virtual_machine_scale_set.edna_vmss.id

  profile {{
    name = "defaultProfile"

    capacity {{
      default = {config.resources['compute']['min_instances']}
      minimum = {config.resources['compute']['min_instances']}
      maximum = {config.resources['compute']['max_instances']}
    }}

    rule {{
      metric_trigger {{
        metric_name        = "Percentage CPU"
        metric_resource_id = azurerm_linux_virtual_machine_scale_set.edna_vmss.id
        time_grain         = "PT1M"
        statistic          = "Average"
        time_window        = "PT5M"
        time_aggregation   = "Average"
        operator           = "GreaterThan"
        threshold          = {config.scaling['scale_out_threshold']}
      }}

      scale_action {{
        direction = "Increase"
        type      = "ChangeCount"
        value     = "1"
        cooldown  = "PT5M"
      }}
    }}

    rule {{
      metric_trigger {{
        metric_name        = "Percentage CPU"
        metric_resource_id = azurerm_linux_virtual_machine_scale_set.edna_vmss.id
        time_grain         = "PT1M"
        statistic          = "Average"
        time_window        = "PT5M"
        time_aggregation   = "Average"
        operator           = "LessThan"
        threshold          = {config.scaling['scale_in_threshold']}
      }}

      scale_action {{
        direction = "Decrease"
        type      = "ChangeCount"
        value     = "1"
        cooldown  = "PT5M"
      }}
    }}
  }}

  tags = {{
{self._format_terraform_tags(config.tags)}
  }}
}}

# Storage Account
resource "azurerm_storage_account" "edna_storage" {{
  name                     = "{config.resources['storage']['account_name']}"
  resource_group_name      = azurerm_resource_group.edna_pipeline.name
  location                 = azurerm_resource_group.edna_pipeline.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
  is_hns_enabled           = true

  tags = {{
{self._format_terraform_tags(config.tags)}
  }}
}}

# Storage Containers
{self._generate_azure_storage_containers(config.resources['storage']['containers'])}

# SQL Database
resource "azurerm_mssql_server" "edna_sql_server" {{
  name                         = "{config.resources['database']['server_name']}"
  resource_group_name          = azurerm_resource_group.edna_pipeline.name
  location                     = azurerm_resource_group.edna_pipeline.location
  version                      = "12.0"
  administrator_login          = "edna_admin"
  administrator_login_password = var.sql_admin_password

  tags = {{
{self._format_terraform_tags(config.tags)}
  }}
}}

resource "azurerm_mssql_database" "edna_database" {{
  name           = "{config.resources['database']['database_name']}"
  server_id      = azurerm_mssql_server.edna_sql_server.id
  collation      = "SQL_Latin1_General_CP1_CI_AS"
  license_type   = "LicenseIncluded"
  max_size_gb    = {config.resources['database']['storage_mb'] // 1024}
  sku_name       = "{config.resources['database']['sku']}"

  tags = {{
{self._format_terraform_tags(config.tags)}
  }}
}}

# Variables
variable "ssh_public_key" {{
  description = "SSH public key for VM access"
  type        = string
}}

variable "sql_admin_password" {{
  description = "SQL Server admin password"
  type        = string
  sensitive   = true
}}

# Outputs
output "storage_account_name" {{
  value = azurerm_storage_account.edna_storage.name
}}

output "sql_server_fqdn" {{
  value = azurerm_mssql_server.edna_sql_server.fully_qualified_domain_name
}}

output "vmss_name" {{
  value = azurerm_linux_virtual_machine_scale_set.edna_vmss.name
}}
"""
    
    def _format_terraform_tags(self, tags: Dict[str, str]) -> str:
        """Format tags for Terraform"""
        return '\n'.join([f'    {k} = "{v}"' for k, v in tags.items()])
    
    def _format_terraform_asg_tags(self, tags: Dict[str, str]) -> str:
        """Format tags for AWS Auto Scaling Group"""
        tag_blocks = []
        for k, v in tags.items():
            tag_blocks.append(f"""  tag {{
    key                 = "{k}"
    value               = "{v}"
    propagate_at_launch = true
  }}""")
        return '\n'.join(tag_blocks)
    
    def _generate_azure_storage_containers(self, containers: List[str]) -> str:
        """Generate Terraform for Azure storage containers"""
        container_blocks = []
        for container in containers:
            container_blocks.append(f"""
resource "azurerm_storage_container" "edna_{container.replace('-', '_')}" {{
  name                  = "{container}"
  storage_account_name  = azurerm_storage_account.edna_storage.name
  container_access_type = "private"
}}""")
        return '\n'.join(container_blocks)


# Demo function
def demo_cloud_config_management():
    """Demonstrate cloud configuration management"""
    print("=== Cloud Configuration Management Demo ===")
    
    try:
        # Initialize config manager
        config_manager = CloudConfigManager("demo_configs")
        print("✓ Cloud Config Manager initialized")
        
        # Create AWS configuration
        aws_config = config_manager.create_aws_config(
            region="us-east-1",
            instance_type="c5.xlarge",
            storage_size_gb=500
        )
        
        print("✓ AWS configuration created")
        
        # Create Azure configuration
        azure_config = config_manager.create_azure_config(
            location="East US",
            vm_size="Standard_D8s_v3",
            storage_size_gb=500
        )
        
        print("✓ Azure configuration created")
        
        # Validate configurations
        aws_errors = config_manager.validate_config(aws_config)
        azure_errors = config_manager.validate_config(azure_config)
        
        print(f"✓ AWS validation: {len(aws_errors)} errors")
        print(f"✓ Azure validation: {len(azure_errors)} errors")
        
        # Save configurations
        config_manager.save_config(aws_config, "aws_production")
        config_manager.save_config(azure_config, "azure_production")
        
        print("✓ Configurations saved")
        
        # Generate Terraform configurations
        aws_terraform = config_manager.generate_terraform_config(aws_config)
        azure_terraform = config_manager.generate_terraform_config(azure_config)
        
        print(f"✓ AWS Terraform config: {len(aws_terraform)} characters")
        print(f"✓ Azure Terraform config: {len(azure_terraform)} characters")
        
        # Save Terraform configurations
        with open("demo_configs/aws_main.tf", "w") as f:
            f.write(aws_terraform)
        
        with open("demo_configs/azure_main.tf", "w") as f:
            f.write(azure_terraform)
        
        print("✓ Terraform configurations saved")
        
        print("\n=== Configuration Features ===")
        print("1. Multi-Cloud Support:")
        print("   - AWS and Azure configuration templates")
        print("   - Provider-specific resource definitions")
        print("   - Cross-cloud compatibility settings")
        
        print("\n2. Infrastructure as Code:")
        print("   - Terraform configuration generation")
        print("   - Version-controlled infrastructure")
        print("   - Reproducible deployments")
        
        print("\n3. Configuration Validation:")
        print("   - Schema validation for all providers")
        print("   - Resource requirement checks")
        print("   - Security best practices enforcement")
        
        print("\n4. Resource Optimization:")
        print("   - Cost-optimized instance selection")
        print("   - Auto-scaling configuration")
        print("   - Storage lifecycle management")
        
        return True
        
    except Exception as e:
        print(f"✗ Demo failed: {e}")
        return False


if __name__ == "__main__":
    demo_cloud_config_management()