
# AWS Provider Configuration
terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "us-east-1"
}

# Data sources
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd/ubuntu-focal-20.04-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

# Security Group
resource "aws_security_group" "edna_pipeline_sg" {
  name_prefix = "edna-pipeline-"
  description = "Security group for eDNA pipeline"

  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Project = "Deep-Sea-eDNA-Pipeline"
    Environment = "Production"
    Team = "Marine-Bioinformatics"
    CostCenter = "Research-CMLRE"
  }
}

# Launch Template
resource "aws_launch_template" "edna_pipeline_lt" {
  name_prefix   = "edna-pipeline-"
  image_id      = data.aws_ami.ubuntu.id
  instance_type = "c5.xlarge"
  key_name      = "edna-pipeline-key"

  vpc_security_group_ids = [aws_security_group.edna_pipeline_sg.id]

  user_data = base64encode(<<-EOF
#!/bin/bash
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

EOF
  )

  tag_specifications {
    resource_type = "instance"
    tags = {
    Project = "Deep-Sea-eDNA-Pipeline"
    Environment = "Production"
    Team = "Marine-Bioinformatics"
    CostCenter = "Research-CMLRE"
    }
  }
}

# Auto Scaling Group
resource "aws_autoscaling_group" "edna_pipeline_asg" {
  name                = "edna-pipeline-asg"
  min_size            = 1
  max_size            = 20
  desired_capacity    = 1
  target_group_arns   = []
  health_check_type   = "EC2"
  
  launch_template {
    id      = aws_launch_template.edna_pipeline_lt.id
    version = "$Latest"
  }

  availability_zones = data.aws_availability_zones.available.names

  tag {
    key                 = "Name"
    value               = "eDNA-Pipeline-ASG"
    propagate_at_launch = true
  }

  tag {
    key                 = "Project"
    value               = "Deep-Sea-eDNA-Pipeline"
    propagate_at_launch = true
  }
  tag {
    key                 = "Environment"
    value               = "Production"
    propagate_at_launch = true
  }
  tag {
    key                 = "Team"
    value               = "Marine-Bioinformatics"
    propagate_at_launch = true
  }
  tag {
    key                 = "CostCenter"
    value               = "Research-CMLRE"
    propagate_at_launch = true
  }
}

# S3 Bucket
resource "aws_s3_bucket" "edna_data" {
  bucket = "deep-sea-edna-data"

  tags = {
    Project = "Deep-Sea-eDNA-Pipeline"
    Environment = "Production"
    Team = "Marine-Bioinformatics"
    CostCenter = "Research-CMLRE"
  }
}

resource "aws_s3_bucket_versioning" "edna_data_versioning" {
  bucket = aws_s3_bucket.edna_data.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "edna_data_lifecycle" {
  bucket = aws_s3_bucket.edna_data.id

  rule {
    id     = "archive_old_data"
    status = "Enabled"

    transition {
      days          = 30
      storage_class = "GLACIER"
    }

    transition {
      days          = 365
      storage_class = "DEEP_ARCHIVE"
    }
  }
}

# RDS Database
resource "aws_db_instance" "edna_database" {
  identifier     = "edna-database"
  engine         = "postgres"
  engine_version = "13.7"
  instance_class = "db.t3.medium"
  
  allocated_storage     = 500
  max_allocated_storage = 1000
  
  db_name  = "marine_biodiversity"
  username = "edna_admin"
  password = var.db_password
  
  backup_retention_period = 7
  backup_window          = "03:00-04:00"
  maintenance_window     = "sun:04:00-sun:05:00"
  
  multi_az               = true
  publicly_accessible    = false
  
  skip_final_snapshot = true

  tags = {
    Project = "Deep-Sea-eDNA-Pipeline"
    Environment = "Production"
    Team = "Marine-Bioinformatics"
    CostCenter = "Research-CMLRE"
  }
}

# Data sources for availability zones
data "aws_availability_zones" "available" {
  state = "available"
}

# Variables
variable "db_password" {
  description = "Database password"
  type        = string
  sensitive   = true
}

# Outputs
output "s3_bucket_name" {
  value = aws_s3_bucket.edna_data.bucket
}

output "database_endpoint" {
  value = aws_db_instance.edna_database.endpoint
}

output "autoscaling_group_name" {
  value = aws_autoscaling_group.edna_pipeline_asg.name
}
