# Cloud Platform Integration

This module provides comprehensive cloud platform integration for the Deep-Sea eDNA Pipeline, supporting both AWS and Azure cloud providers with advanced features including auto-scaling, distributed processing, cost optimization, and unified orchestration.

## Features

### Core Cloud Components

1. **AWS Cloud Manager** - Complete AWS services integration
2. **Azure Cloud Manager** - Complete Azure services integration  
3. **Cloud Orchestrator** - Unified multi-cloud management
4. **Cloud Config Manager** - Infrastructure as code management

### Supported Services

#### AWS Services
- **EC2**: Auto-scaling compute instances with custom AMIs
- **S3**: Object storage with lifecycle management and compression
- **RDS**: Managed PostgreSQL databases with multi-AZ deployment
- **Batch**: Large-scale parallel processing with job queues
- **Lambda**: Serverless functions for event-driven processing
- **SQS/SNS**: Message queuing and notifications
- **CloudWatch**: Monitoring, logging, and cost optimization

#### Azure Services
- **Virtual Machine Scale Sets**: Auto-scaling compute with custom images
- **Blob Storage**: Data Lake Gen2 with hierarchical namespace
- **SQL Database**: Managed databases with geo-redundancy
- **Azure Batch**: Parallel processing with low-priority nodes
- **Azure Functions**: Serverless computing platform
- **Service Bus**: Enterprise messaging with dead letter queues
- **Azure Monitor**: Comprehensive monitoring and analytics

## Quick Start

### Basic Multi-Cloud Setup

```python
from cloud.cloud_orchestrator import CloudOrchestrator, CloudProvider
from cloud.cloud_config_manager import CloudConfigManager

# Initialize configuration manager
config_manager = CloudConfigManager()

# Create AWS configuration
aws_config = config_manager.create_aws_config(
    region="us-east-1",
    instance_type="c5.xlarge",
    storage_size_gb=500
)

# Create Azure configuration
azure_config = config_manager.create_azure_config(
    location="East US",
    vm_size="Standard_D8s_v3",
    storage_size_gb=500
)

# Initialize cloud orchestrator
orchestrator = CloudOrchestrator(
    aws_config=aws_config,
    azure_config=azure_config,
    default_provider=CloudProvider.AWS,
    enable_multi_cloud=True
)
```

### Distributed Job Submission

```python
from cloud.cloud_orchestrator import DistributedJob, ProcessingPriority
from datetime import datetime, timedelta

# Create distributed processing job
job = DistributedJob(
    job_id="marine-analysis-001",
    job_name="deep-sea-biodiversity-analysis",
    processing_type="sequence_analysis",
    input_data={
        "s3_path": "s3://edna-data/sequences/sample-001.fastq",
        "blob_path": "sequences/sample-001.fastq"
    },
    output_requirements={
        "s3_path": "s3://edna-results/analysis/sample-001/",
        "blob_path": "results/analysis/sample-001/"
    },
    resource_requirements={
        "resource_type": "compute",
        "instance_count": 4,
        "cpu_cores": 16,
        "memory_gb": 32,
        "timeout_minutes": 240,
        "max_cost_per_hour": 2.0
    },
    priority=ProcessingPriority.HIGH,
    deadline=datetime.utcnow() + timedelta(hours=12)
)

# Submit job with automatic optimization
job_id = await orchestrator.submit_distributed_job(job, auto_optimize=True)
print(f"Submitted job: {job_id}")
```

## AWS Cloud Integration

### S3 Storage Management

```python
from cloud.aws_cloud_manager import AWSCloudManager

# Initialize AWS manager
aws_manager = AWSCloudManager(
    region="us-east-1",
    resource_config=AWSResourceConfig(instance_type="c5.large")
)

# Create optimized storage bucket
await aws_manager.create_storage_bucket(
    bucket_name="deep-sea-edna-data",
    versioning_enabled=True,
    lifecycle_rules=[
        {
            "ID": "marine-data-lifecycle",
            "Status": "Enabled",
            "Filter": {"Prefix": "sequences/"},
            "Transitions": [
                {"Days": 30, "StorageClass": "STANDARD_IA"},
                {"Days": 90, "StorageClass": "GLACIER"},
                {"Days": 365, "StorageClass": "DEEP_ARCHIVE"}
            ]
        }
    ]
)

# Upload sequence data with compression
await aws_manager.upload_sequence_data(
    local_file_path="/data/sample-001.fastq",
    bucket_name="deep-sea-edna-data",
    s3_key="sequences/sample-001.fastq",
    compress=True,
    metadata={
        "expedition": "CMLRE_2025_001",
        "sample_type": "water",
        "depth_m": "4500"
    }
)
```

### Auto-Scaling Configuration

```python
# Create launch template
template_id = await aws_manager.create_launch_template(
    template_name="edna-processing-template",
    user_data_script="""#!/bin/bash
# Install eDNA pipeline dependencies
yum update -y
amazon-linux-extras install docker -y
systemctl start docker
pip3 install biopython pandas numpy scipy
# Download and setup pipeline
git clone https://github.com/cmlre/deep-sea-edna-pipeline.git
cd deep-sea-edna-pipeline
pip3 install -r requirements.txt
""",
    security_group_ids=["sg-edna-pipeline"]
)

# Create auto-scaling group
await aws_manager.create_auto_scaling_group(
    asg_name="edna-pipeline-asg",
    launch_template_id=template_id,
    subnet_ids=["subnet-12345", "subnet-67890"]
)
```

### AWS Batch Processing

```python
# Submit large-scale batch job
batch_job = CloudProcessingJob(
    job_id="batch-marine-analysis",
    job_name="large-scale-biodiversity-analysis",
    input_data_path="s3://edna-data/sequences/",
    output_data_path="s3://edna-results/batch-analysis/",
    processing_type="sequence_analysis",
    compute_requirements={
        "cpu_cores": 32,
        "memory_gb": 64,
        "instance_count": 10
    },
    timeout_minutes=360
)

job_id = await aws_manager.submit_batch_job(
    batch_job,
    job_queue="edna-processing-queue",
    job_definition="edna-analysis-job"
)

# Monitor job progress
status = await aws_manager.monitor_batch_job(job_id)
print(f"Job status: {status['status']}")
```

## Azure Cloud Integration

### Blob Storage with Data Lake Gen2

```python
from cloud.azure_cloud_manager import AzureCloudManager

# Initialize Azure manager
azure_manager = AzureCloudManager(
    subscription_id="your-subscription-id",
    resource_group="edna-pipeline-rg",
    resource_config=AzureResourceConfig(
        location="East US",
        vm_size="Standard_D8s_v3"
    )
)

# Create storage account with Data Lake Gen2
await azure_manager.create_storage_account(
    storage_account_name="deepseaednadata",
    sku_name="Standard_GRS",
    enable_hierarchical_namespace=True
)

# Create containers for different data types
containers = [
    "raw-sequences",
    "processed-results", 
    "analysis-reports",
    "temp-storage"
]

await azure_manager.create_blob_containers(
    storage_account_name="deepseaednadata",
    containers=containers
)
```

### VM Scale Sets with Auto-Scaling

```python
# Create VM Scale Set
await azure_manager.create_vm_scale_set(
    scale_set_name="edna-pipeline-vmss",
    vm_sku="Standard_D8s_v3",
    instance_count=2,
    admin_username="ednauser",
    ssh_public_key="ssh-rsa AAAAB3NzaC1yc2E...",
    custom_script="""#!/bin/bash
# Setup eDNA pipeline on Ubuntu
apt-get update -y
apt-get install -y docker.io python3-pip git
pip3 install biopython pandas numpy scipy
git clone https://github.com/cmlre/deep-sea-edna-pipeline.git
cd deep-sea-edna-pipeline
pip3 install -r requirements.txt
"""
)

# Configure auto-scaling rules
await azure_manager.configure_auto_scaling(
    scale_set_name="edna-pipeline-vmss",
    metric_name="Percentage CPU",
    scale_out_threshold=80.0,
    scale_in_threshold=30.0
)
```

### Azure Batch Processing

```python
# Create Batch pool
await azure_manager.create_batch_pool(
    batch_account_name="edna-batch-account",
    pool_id="edna-processing-pool",
    vm_size="Standard_D4s_v3",
    max_tasks_per_node=4,
    target_low_priority_nodes=10
)

# Submit batch job with multiple tasks
tasks = [
    {
        "command": "python analyze_sequence.py --input sample-001.fastq --output results/",
        "resource_files": [],
        "output_files": []
    },
    {
        "command": "python analyze_sequence.py --input sample-002.fastq --output results/",
        "resource_files": [],
        "output_files": []
    }
]

await azure_manager.submit_batch_job(
    batch_account_name="edna-batch-account",
    job_id="marine-batch-analysis",
    pool_id="edna-processing-pool",
    tasks=tasks
)
```

## Multi-Cloud Orchestration

### Intelligent Resource Discovery

```python
# Discover resources across all providers
available_resources = await orchestrator.discover_available_resources()

print("Available Resources:")
for provider, resources in available_resources.items():
    print(f"{provider.value}: {len(resources)} resources")
    for resource in resources:
        print(f"  - {resource.resource_id}: {resource.status} (${resource.cost_per_hour:.3f}/hr)")
```

### Optimized Job Placement

```python
# The orchestrator automatically selects the best provider based on:
# - Cost efficiency (30% weight)
# - Resource availability (25% weight) 
# - Provider preference (20% weight)
# - Historical performance (15% weight)
# - Deadline urgency (10% weight)

selected_provider, selected_resources = await orchestrator.optimize_job_placement(
    job, available_resources
)

print(f"Optimal placement: {selected_provider.value}")
print(f"Selected resources: {len(selected_resources)}")
```

### Real-Time Job Monitoring

```python
# Monitor all active jobs
job_statuses = await orchestrator.monitor_active_jobs()

for job_id, status_info in job_statuses.items():
    job_info = status_info['job_info']
    provider_status = status_info['provider_status']
    
    print(f"Job {job_id}:")
    print(f"  Status: {provider_status['status']}")
    print(f"  Provider: {status_info['provider']}")
    print(f"  Resources: {len(job_info['assigned_resources'])}")
```

## Cost Management and Optimization

### Comprehensive Cost Analysis

```python
# Analyze costs across all providers
cost_analysis = await orchestrator.analyze_costs(time_period_days=30)

print(f"Total Cost: ${cost_analysis.total_cost:.2f}")
print("Cost by Provider:")
for provider, cost in cost_analysis.cost_by_provider.items():
    print(f"  {provider.value}: ${cost:.2f}")

print("Cost by Service:")
for service, cost in cost_analysis.cost_by_service.items():
    print(f"  {service}: ${cost:.2f}")

print(f"Optimization Potential: ${cost_analysis.optimization_potential:.2f}")
```

### Automated Cost Optimization

```python
# Implement cost optimization recommendations
implementation_results = await orchestrator.implement_cost_optimizations(
    cost_analysis, 
    auto_approve=True  # Automatically approve low-risk optimizations
)

print("Optimization Results:")
print(f"  Implemented: {len(implementation_results['implemented'])}")
print(f"  Skipped: {len(implementation_results['skipped'])}")
print(f"  Failed: {len(implementation_results['failed'])}")
print(f"  Total Savings: ${implementation_results['total_savings']:.2f}")
```

## Infrastructure as Code

### Configuration Management

```python
from cloud.cloud_config_manager import CloudConfigManager

# Initialize configuration manager
config_manager = CloudConfigManager("configs/production")

# Create and save configurations
aws_config = config_manager.create_aws_config(
    region="us-east-1",
    instance_type="c5.2xlarge",
    storage_size_gb=1000
)

config_manager.save_config(aws_config, "aws_production")

# Load existing configuration
loaded_config = config_manager.load_config("aws_production")

# Validate configuration
errors = config_manager.validate_config(loaded_config)
if errors:
    print("Configuration errors:", errors)
else:
    print("Configuration is valid")
```

### Terraform Generation

```python
# Generate Terraform configuration
terraform_config = config_manager.generate_terraform_config(aws_config)

# Save Terraform files
with open("infrastructure/aws_main.tf", "w") as f:
    f.write(terraform_config)

print("Terraform configuration generated")
```

### Deployment with Terraform

```bash
# Initialize Terraform
cd infrastructure/
terraform init

# Plan deployment
terraform plan -var="db_password=secure_password_here"

# Apply infrastructure
terraform apply -var="db_password=secure_password_here"

# Destroy when needed
terraform destroy -var="db_password=secure_password_here"
```

## Performance Monitoring

### Resource Utilization Tracking

```python
# Get real-time resource utilization
utilization = await aws_manager.get_resource_utilization()

print("Resource Utilization:")
print(f"  EC2 CPU: {utilization.get('ec2_cpu_utilization', [])}")
print(f"  S3 Objects: {utilization.get('s3_object_count', [])}")
print(f"  Batch Jobs: {utilization.get('batch_runnable_jobs', [])}")
```

### Performance Analytics

```python
# Generate comprehensive performance report
performance_report = await orchestrator.generate_performance_report()

print("Performance Report:")
print(f"  Total Jobs: {performance_report['job_statistics']['total_jobs']}")
print(f"  Resource Utilization: {performance_report['resource_utilization']}")
print(f"  Cost Analysis: ${performance_report['cost_analysis']['total_cost']:.2f}")
print(f"  Recommendations: {len(performance_report['recommendations'])}")
```

## Security and Best Practices

### Credential Management

```python
# Use environment variables for credentials
import os

aws_config = {
    "aws_access_key_id": os.getenv("AWS_ACCESS_KEY_ID"),
    "aws_secret_access_key": os.getenv("AWS_SECRET_ACCESS_KEY"),
    "region": "us-east-1"
}

azure_config = {
    "subscription_id": os.getenv("AZURE_SUBSCRIPTION_ID"),
    "tenant_id": os.getenv("AZURE_TENANT_ID"),
    "client_id": os.getenv("AZURE_CLIENT_ID"),
    "client_secret": os.getenv("AZURE_CLIENT_SECRET")
}
```

### Network Security

**AWS Security Groups:**
```python
security_group_rules = [
    {"port": 22, "protocol": "tcp", "cidr": "10.0.0.0/8"},  # SSH from private networks only
    {"port": 443, "protocol": "tcp", "cidr": "0.0.0.0/0"}, # HTTPS
    {"port": 80, "protocol": "tcp", "cidr": "0.0.0.0/0"}   # HTTP
]
```

**Azure Network Security Groups:**
```python
nsg_rules = [
    {"name": "SSH", "priority": 1001, "port": 22, "source": "VirtualNetwork"},
    {"name": "HTTPS", "priority": 1002, "port": 443, "source": "Internet"},
    {"name": "HTTP", "priority": 1003, "port": 80, "source": "Internet"}
]
```

### Data Encryption

**AWS S3 Encryption:**
```python
# Server-side encryption enabled by default
encryption_config = {
    "Rules": [{
        "ApplyServerSideEncryptionByDefault": {
            "SSEAlgorithm": "AES256"
        }
    }]
}
```

**Azure Storage Encryption:**
```python
# Encryption at rest enabled by default
# Additional customer-managed keys can be configured
```

## Troubleshooting

### Common Issues

1. **Credential Errors**
   ```python
   # Verify credentials
   try:
       aws_manager = AWSCloudManager()
   except NoCredentialsError:
       print("AWS credentials not configured")
       print("Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY environment variables")
   ```

2. **Resource Limits**
   ```python
   # Check service limits before scaling
   if desired_instances > service_limits['max_instances']:
       print(f"Cannot scale to {desired_instances} instances")
       print(f"Service limit: {service_limits['max_instances']}")
   ```

3. **Network Connectivity**
   ```python
   # Test connectivity to cloud services
   import requests
   
   try:
       response = requests.get("https://aws.amazon.com", timeout=10)
       print("AWS connectivity: OK")
   except requests.exceptions.RequestException:
       print("AWS connectivity: Failed")
   ```

### Performance Optimization

1. **Batch Size Tuning**
   ```python
   # Optimize batch sizes based on data size
   if file_size_mb < 100:
       batch_size = 50
   elif file_size_mb < 1000:
       batch_size = 20
   else:
       batch_size = 10
   ```

2. **Resource Right-Sizing**
   ```python
   # Monitor CPU/memory usage and adjust instance types
   if avg_cpu_utilization < 30:
       recommended_instance = "t3.medium"  # Downsize
   elif avg_cpu_utilization > 80:
       recommended_instance = "c5.xlarge"  # Upsize
   ```

3. **Cost Optimization**
   ```python
   # Use spot instances for non-critical workloads
   spot_config = {
       "spot_price": "0.05",  # Maximum price per hour
       "instance_interruption_behavior": "terminate"
   }
   ```

## Integration with eDNA Pipeline

### Pipeline Integration Points

1. **Quality Control Integration**
   ```python
   # Process quality control results in the cloud
   qc_job = DistributedJob(
       job_name="quality-control-batch",
       processing_type="quality_control",
       resource_requirements={"cpu_cores": 8, "memory_gb": 16}
   )
   ```

2. **Database Integration**
   ```python
   # Store results in cloud databases
   cloud_db_config = {
       "aws_rds": {
           "engine": "postgres",
           "instance_class": "db.r5.large"
       },
       "azure_sql": {
           "sku": "GP_Gen5_4",
           "storage_gb": 500
       }
   }
   ```

3. **Real-time Processing**
   ```python
   # Stream processing in the cloud
   streaming_config = {
       "aws_kinesis": {"shard_count": 4},
       "azure_event_hubs": {"partition_count": 8}
   }
   ```

## Future Enhancements

### Planned Features

1. **Multi-Region Deployment**
   - Cross-region replication
   - Disaster recovery automation
   - Global load balancing

2. **AI/ML Integration**
   - AWS SageMaker integration
   - Azure Machine Learning
   - AutoML for species classification

3. **Serverless Computing**
   - AWS Lambda functions
   - Azure Functions
   - Event-driven processing

4. **Advanced Monitoring**
   - Custom dashboards
   - Predictive scaling
   - Anomaly detection

### Contributing

To contribute to the cloud integration module:

1. Fork the repository
2. Create a feature branch
3. Implement cloud provider extensions
4. Add comprehensive tests
5. Update documentation
6. Submit a pull request

### License

Part of the CMLRE Deep-Sea eDNA Pipeline
Marine Biodiversity Cloud Computing System