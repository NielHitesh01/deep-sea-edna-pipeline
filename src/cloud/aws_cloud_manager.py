"""
AWS Cloud Integration for Deep-Sea eDNA Pipeline
Provides comprehensive AWS services integration including:
- S3 storage for sequence data and results
- EC2 auto-scaling for compute resources
- Lambda functions for serverless processing
- SQS/SNS for message queuing and notifications
- RDS for managed database services
- Batch for large-scale parallel processing
"""

import boto3
import json
import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from concurrent.futures import ThreadPoolExecutor
import logging
import os
import gzip
import pickle
from botocore.exceptions import ClientError, NoCredentialsError

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class CloudProcessingJob:
    """Configuration for cloud processing job"""
    job_id: str
    job_name: str
    input_data_path: str
    output_data_path: str
    processing_type: str  # 'sequence_analysis', 'quality_control', 'biodiversity', 'taxonomic'
    compute_requirements: Dict[str, Any]
    priority: int = 1
    max_retries: int = 3
    timeout_minutes: int = 60
    created_at: datetime = None
    status: str = 'pending'  # pending, running, completed, failed
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()

@dataclass
class AutoScalingConfig:
    """Auto-scaling configuration for compute resources"""
    min_instances: int = 1
    max_instances: int = 10
    target_cpu_utilization: float = 70.0
    scale_up_threshold: float = 80.0
    scale_down_threshold: float = 30.0
    cooldown_period_minutes: int = 5

@dataclass
class AWSResourceConfig:
    """AWS resource configuration"""
    region: str = 'us-east-1'
    instance_type: str = 't3.large'
    key_name: Optional[str] = None
    security_groups: List[str] = None
    subnet_id: Optional[str] = None
    iam_role: Optional[str] = None
    
    def __post_init__(self):
        if self.security_groups is None:
            self.security_groups = []

class AWSCloudManager:
    """
    Comprehensive AWS cloud integration manager for marine eDNA processing
    """
    
    def __init__(
        self,
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None,
        region: str = 'us-east-1',
        resource_config: Optional[AWSResourceConfig] = None,
        auto_scaling_config: Optional[AutoScalingConfig] = None
    ):
        """
        Initialize AWS cloud manager
        
        Args:
            aws_access_key_id: AWS access key (if None, uses environment/IAM role)
            aws_secret_access_key: AWS secret key (if None, uses environment/IAM role)
            region: AWS region for resources
            resource_config: AWS resource configuration
            auto_scaling_config: Auto-scaling configuration
        """
        self.region = region
        self.resource_config = resource_config or AWSResourceConfig(region=region)
        self.auto_scaling_config = auto_scaling_config or AutoScalingConfig()
        
        # Initialize AWS clients
        session_kwargs = {'region_name': region}
        if aws_access_key_id and aws_secret_access_key:
            session_kwargs.update({
                'aws_access_key_id': aws_access_key_id,
                'aws_secret_access_key': aws_secret_access_key
            })
        
        try:
            self.session = boto3.Session(**session_kwargs)
            self.s3_client = self.session.client('s3')
            self.ec2_client = self.session.client('ec2')
            self.batch_client = self.session.client('batch')
            self.lambda_client = self.session.client('lambda')
            self.sqs_client = self.session.client('sqs')
            self.sns_client = self.session.client('sns')
            self.rds_client = self.session.client('rds')
            self.autoscaling_client = self.session.client('autoscaling')
            self.cloudwatch_client = self.session.client('cloudwatch')
            
            logger.info(f"AWS Cloud Manager initialized for region: {region}")
            
        except NoCredentialsError:
            logger.error("AWS credentials not found. Please configure credentials.")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize AWS clients: {e}")
            raise
    
    # S3 Storage Management
    async def create_storage_bucket(
        self,
        bucket_name: str,
        versioning_enabled: bool = True,
        lifecycle_rules: Optional[List[Dict]] = None
    ) -> bool:
        """
        Create S3 bucket for eDNA data storage with optimized configuration
        
        Args:
            bucket_name: Name of the S3 bucket
            versioning_enabled: Enable versioning for data integrity
            lifecycle_rules: Custom lifecycle rules for cost optimization
            
        Returns:
            bool: Success status
        """
        try:
            # Create bucket
            if self.region == 'us-east-1':
                self.s3_client.create_bucket(Bucket=bucket_name)
            else:
                self.s3_client.create_bucket(
                    Bucket=bucket_name,
                    CreateBucketConfiguration={'LocationConstraint': self.region}
                )
            
            # Enable versioning
            if versioning_enabled:
                self.s3_client.put_bucket_versioning(
                    Bucket=bucket_name,
                    VersioningConfiguration={'Status': 'Enabled'}
                )
            
            # Set default lifecycle rules if none provided
            if lifecycle_rules is None:
                lifecycle_rules = [
                    {
                        'ID': 'eDNA-lifecycle-rule',
                        'Status': 'Enabled',
                        'Filter': {'Prefix': 'sequences/'},
                        'Transitions': [
                            {
                                'Days': 30,
                                'StorageClass': 'STANDARD_IA'
                            },
                            {
                                'Days': 90,
                                'StorageClass': 'GLACIER'
                            },
                            {
                                'Days': 365,
                                'StorageClass': 'DEEP_ARCHIVE'
                            }
                        ]
                    }
                ]
            
            # Apply lifecycle configuration
            self.s3_client.put_bucket_lifecycle_configuration(
                Bucket=bucket_name,
                LifecycleConfiguration={'Rules': lifecycle_rules}
            )
            
            # Enable server-side encryption
            self.s3_client.put_bucket_encryption(
                Bucket=bucket_name,
                ServerSideEncryptionConfiguration={
                    'Rules': [{
                        'ApplyServerSideEncryptionByDefault': {
                            'SSEAlgorithm': 'AES256'
                        }
                    }]
                }
            )
            
            logger.info(f"Successfully created S3 bucket: {bucket_name}")
            return True
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'BucketAlreadyExists':
                logger.warning(f"Bucket {bucket_name} already exists")
                return True
            else:
                logger.error(f"Failed to create bucket {bucket_name}: {e}")
                return False
    
    async def upload_sequence_data(
        self,
        local_file_path: str,
        bucket_name: str,
        s3_key: str,
        compress: bool = True,
        metadata: Optional[Dict[str, str]] = None
    ) -> bool:
        """
        Upload sequence data to S3 with compression and metadata
        
        Args:
            local_file_path: Path to local file
            bucket_name: S3 bucket name
            s3_key: S3 object key
            compress: Whether to compress data before upload
            metadata: Additional metadata to store with object
            
        Returns:
            bool: Success status
        """
        try:
            extra_args = {}
            
            # Add metadata
            if metadata:
                extra_args['Metadata'] = metadata
            
            # Compress if requested
            if compress and not s3_key.endswith('.gz'):
                # Compress file in memory
                with open(local_file_path, 'rb') as f_in:
                    with gzip.open(f'/tmp/{os.path.basename(s3_key)}.gz', 'wb') as f_out:
                        f_out.write(f_in.read())
                
                upload_file = f'/tmp/{os.path.basename(s3_key)}.gz'
                s3_key = f"{s3_key}.gz"
                extra_args['ContentEncoding'] = 'gzip'
            else:
                upload_file = local_file_path
            
            # Upload file
            self.s3_client.upload_file(
                upload_file, bucket_name, s3_key,
                ExtraArgs=extra_args
            )
            
            # Clean up temporary compressed file
            if compress and os.path.exists(f'/tmp/{os.path.basename(s3_key)}'):
                os.remove(f'/tmp/{os.path.basename(s3_key)}')
            
            logger.info(f"Successfully uploaded {local_file_path} to s3://{bucket_name}/{s3_key}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to upload {local_file_path}: {e}")
            return False
    
    async def download_results(
        self,
        bucket_name: str,
        s3_key: str,
        local_file_path: str,
        decompress: bool = True
    ) -> bool:
        """
        Download processing results from S3
        
        Args:
            bucket_name: S3 bucket name
            s3_key: S3 object key
            local_file_path: Local destination path
            decompress: Whether to decompress downloaded file
            
        Returns:
            bool: Success status
        """
        try:
            # Download file
            if decompress and s3_key.endswith('.gz'):
                temp_file = f"{local_file_path}.gz"
                self.s3_client.download_file(bucket_name, s3_key, temp_file)
                
                # Decompress
                with gzip.open(temp_file, 'rb') as f_in:
                    with open(local_file_path, 'wb') as f_out:
                        f_out.write(f_in.read())
                
                # Clean up compressed file
                os.remove(temp_file)
            else:
                self.s3_client.download_file(bucket_name, s3_key, local_file_path)
            
            logger.info(f"Successfully downloaded s3://{bucket_name}/{s3_key} to {local_file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to download s3://{bucket_name}/{s3_key}: {e}")
            return False
    
    # EC2 Auto-Scaling Management
    async def create_launch_template(
        self,
        template_name: str,
        user_data_script: str,
        security_group_ids: List[str]
    ) -> Optional[str]:
        """
        Create EC2 launch template for auto-scaling group
        
        Args:
            template_name: Name for the launch template
            user_data_script: Initialization script for instances
            security_group_ids: Security group IDs for instances
            
        Returns:
            Optional[str]: Launch template ID if successful
        """
        try:
            response = self.ec2_client.create_launch_template(
                LaunchTemplateName=template_name,
                LaunchTemplateData={
                    'ImageId': self._get_latest_amazon_linux_ami(),
                    'InstanceType': self.resource_config.instance_type,
                    'KeyName': self.resource_config.key_name,
                    'SecurityGroupIds': security_group_ids,
                    'UserData': user_data_script,
                    'IamInstanceProfile': {
                        'Name': self.resource_config.iam_role
                    } if self.resource_config.iam_role else {},
                    'TagSpecifications': [{
                        'ResourceType': 'instance',
                        'Tags': [
                            {'Key': 'Name', 'Value': f'eDNA-Pipeline-{template_name}'},
                            {'Key': 'Project', 'Value': 'Deep-Sea-eDNA-Analysis'},
                            {'Key': 'Environment', 'Value': 'production'}
                        ]
                    }]
                }
            )
            
            template_id = response['LaunchTemplate']['LaunchTemplateId']
            logger.info(f"Created launch template: {template_id}")
            return template_id
            
        except Exception as e:
            logger.error(f"Failed to create launch template: {e}")
            return None
    
    async def create_auto_scaling_group(
        self,
        asg_name: str,
        launch_template_id: str,
        subnet_ids: List[str],
        target_group_arns: Optional[List[str]] = None
    ) -> bool:
        """
        Create auto-scaling group for dynamic compute scaling
        
        Args:
            asg_name: Auto-scaling group name
            launch_template_id: Launch template ID
            subnet_ids: Subnet IDs for instances
            target_group_arns: Load balancer target group ARNs
            
        Returns:
            bool: Success status
        """
        try:
            asg_config = {
                'AutoScalingGroupName': asg_name,
                'LaunchTemplate': {
                    'LaunchTemplateId': launch_template_id,
                    'Version': '$Latest'
                },
                'MinSize': self.auto_scaling_config.min_instances,
                'MaxSize': self.auto_scaling_config.max_instances,
                'DesiredCapacity': self.auto_scaling_config.min_instances,
                'VPCZoneIdentifier': ','.join(subnet_ids),
                'HealthCheckType': 'EC2',
                'HealthCheckGracePeriod': 300,
                'DefaultCooldown': self.auto_scaling_config.cooldown_period_minutes * 60,
                'Tags': [
                    {
                        'Key': 'Name',
                        'Value': f'eDNA-ASG-{asg_name}',
                        'PropagateAtLaunch': True,
                        'ResourceId': asg_name,
                        'ResourceType': 'auto-scaling-group'
                    }
                ]
            }
            
            if target_group_arns:
                asg_config['TargetGroupARNs'] = target_group_arns
            
            self.autoscaling_client.create_auto_scaling_group(**asg_config)
            
            # Create scaling policies
            await self._create_scaling_policies(asg_name)
            
            logger.info(f"Created auto-scaling group: {asg_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create auto-scaling group: {e}")
            return False
    
    async def _create_scaling_policies(self, asg_name: str):
        """Create scale-up and scale-down policies"""
        try:
            # Scale-up policy
            scale_up_response = self.autoscaling_client.put_scaling_policy(
                AutoScalingGroupName=asg_name,
                PolicyName=f'{asg_name}-scale-up',
                PolicyType='TargetTrackingScaling',
                TargetTrackingConfiguration={
                    'TargetValue': self.auto_scaling_config.target_cpu_utilization,
                    'PredefinedMetricSpecification': {
                        'PredefinedMetricType': 'ASGAverageCPUUtilization'
                    },
                    'ScaleOutCooldown': self.auto_scaling_config.cooldown_period_minutes * 60,
                    'ScaleInCooldown': self.auto_scaling_config.cooldown_period_minutes * 60
                }
            )
            
            logger.info(f"Created scaling policies for ASG: {asg_name}")
            
        except Exception as e:
            logger.error(f"Failed to create scaling policies: {e}")
    
    def _get_latest_amazon_linux_ami(self) -> str:
        """Get the latest Amazon Linux 2 AMI ID"""
        try:
            response = self.ec2_client.describe_images(
                Owners=['amazon'],
                Filters=[
                    {'Name': 'name', 'Values': ['amzn2-ami-hvm-*-x86_64-gp2']},
                    {'Name': 'state', 'Values': ['available']}
                ]
            )
            
            # Sort by creation date and get the latest
            images = sorted(response['Images'], key=lambda x: x['CreationDate'], reverse=True)
            return images[0]['ImageId']
            
        except Exception as e:
            logger.error(f"Failed to get latest AMI: {e}")
            return 'ami-0abcdef1234567890'  # Fallback AMI ID
    
    # AWS Batch for Large-Scale Processing
    async def create_batch_compute_environment(
        self,
        compute_env_name: str,
        service_role_arn: str,
        instance_role_arn: str,
        security_group_ids: List[str],
        subnet_ids: List[str]
    ) -> bool:
        """
        Create AWS Batch compute environment for large-scale processing
        
        Args:
            compute_env_name: Compute environment name
            service_role_arn: AWS Batch service role ARN
            instance_role_arn: EC2 instance role ARN
            security_group_ids: Security group IDs
            subnet_ids: Subnet IDs
            
        Returns:
            bool: Success status
        """
        try:
            response = self.batch_client.create_compute_environment(
                computeEnvironmentName=compute_env_name,
                type='MANAGED',
                state='ENABLED',
                computeResources={
                    'type': 'EC2',
                    'minvCpus': 0,
                    'maxvCpus': 1000,
                    'desiredvCpus': 0,
                    'instanceTypes': ['optimal'],
                    'subnets': subnet_ids,
                    'securityGroupIds': security_group_ids,
                    'instanceRole': instance_role_arn,
                    'tags': {
                        'Project': 'Deep-Sea-eDNA-Pipeline',
                        'Environment': 'Production'
                    }
                },
                serviceRole=service_role_arn
            )
            
            logger.info(f"Created Batch compute environment: {compute_env_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create Batch compute environment: {e}")
            return False
    
    async def create_batch_job_queue(
        self,
        queue_name: str,
        compute_env_name: str,
        priority: int = 1
    ) -> bool:
        """
        Create AWS Batch job queue
        
        Args:
            queue_name: Job queue name
            compute_env_name: Compute environment name
            priority: Queue priority
            
        Returns:
            bool: Success status
        """
        try:
            self.batch_client.create_job_queue(
                jobQueueName=queue_name,
                state='ENABLED',
                priority=priority,
                computeEnvironmentOrder=[{
                    'order': 1,
                    'computeEnvironment': compute_env_name
                }]
            )
            
            logger.info(f"Created Batch job queue: {queue_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create Batch job queue: {e}")
            return False
    
    async def submit_batch_job(
        self,
        job: CloudProcessingJob,
        job_queue: str,
        job_definition: str,
        parameters: Optional[Dict[str, str]] = None
    ) -> Optional[str]:
        """
        Submit job to AWS Batch for processing
        
        Args:
            job: Cloud processing job configuration
            job_queue: Batch job queue name
            job_definition: Job definition name
            parameters: Job parameters
            
        Returns:
            Optional[str]: Job ID if successful
        """
        try:
            job_config = {
                'jobName': job.job_name,
                'jobQueue': job_queue,
                'jobDefinition': job_definition,
                'parameters': parameters or {},
                'timeout': {
                    'attemptDurationSeconds': job.timeout_minutes * 60
                },
                'retryStrategy': {
                    'attempts': job.max_retries
                },
                'tags': {
                    'JobType': job.processing_type,
                    'Priority': str(job.priority),
                    'Project': 'Deep-Sea-eDNA-Pipeline'
                }
            }
            
            response = self.batch_client.submit_job(**job_config)
            job_id = response['jobId']
            
            logger.info(f"Submitted Batch job: {job_id}")
            return job_id
            
        except Exception as e:
            logger.error(f"Failed to submit Batch job: {e}")
            return None
    
    async def monitor_batch_job(self, job_id: str) -> Dict[str, Any]:
        """
        Monitor AWS Batch job status
        
        Args:
            job_id: Batch job ID
            
        Returns:
            Dict[str, Any]: Job status information
        """
        try:
            response = self.batch_client.describe_jobs(jobs=[job_id])
            
            if response['jobs']:
                job_info = response['jobs'][0]
                return {
                    'job_id': job_id,
                    'status': job_info['jobStatus'],
                    'created_at': job_info['createdAt'],
                    'started_at': job_info.get('startedAt'),
                    'stopped_at': job_info.get('stoppedAt'),
                    'exit_code': job_info.get('attempts', [{}])[-1].get('exitCode'),
                    'log_stream': job_info.get('attempts', [{}])[-1].get('logStreamName')
                }
            else:
                return {'job_id': job_id, 'status': 'NOT_FOUND'}
                
        except Exception as e:
            logger.error(f"Failed to monitor Batch job {job_id}: {e}")
            return {'job_id': job_id, 'status': 'ERROR', 'error': str(e)}
    
    # Lambda Functions for Serverless Processing
    async def create_lambda_function(
        self,
        function_name: str,
        code_zip_path: str,
        handler: str,
        runtime: str = 'python3.9',
        timeout: int = 300,
        memory_size: int = 512,
        environment_vars: Optional[Dict[str, str]] = None
    ) -> bool:
        """
        Create Lambda function for serverless processing
        
        Args:
            function_name: Lambda function name
            code_zip_path: Path to deployment package
            handler: Function handler
            runtime: Runtime environment
            timeout: Function timeout in seconds
            memory_size: Memory allocation in MB
            environment_vars: Environment variables
            
        Returns:
            bool: Success status
        """
        try:
            with open(code_zip_path, 'rb') as zip_file:
                zip_content = zip_file.read()
            
            function_config = {
                'FunctionName': function_name,
                'Runtime': runtime,
                'Role': self.resource_config.iam_role,
                'Handler': handler,
                'Code': {'ZipFile': zip_content},
                'Timeout': timeout,
                'MemorySize': memory_size,
                'Publish': True,
                'Tags': {
                    'Project': 'Deep-Sea-eDNA-Pipeline',
                    'Environment': 'Production'
                }
            }
            
            if environment_vars:
                function_config['Environment'] = {'Variables': environment_vars}
            
            response = self.lambda_client.create_function(**function_config)
            
            logger.info(f"Created Lambda function: {function_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create Lambda function: {e}")
            return False
    
    async def invoke_lambda_function(
        self,
        function_name: str,
        payload: Dict[str, Any],
        invocation_type: str = 'RequestResponse'
    ) -> Optional[Dict[str, Any]]:
        """
        Invoke Lambda function
        
        Args:
            function_name: Lambda function name
            payload: Function payload
            invocation_type: 'RequestResponse' or 'Event'
            
        Returns:
            Optional[Dict[str, Any]]: Function response
        """
        try:
            response = self.lambda_client.invoke(
                FunctionName=function_name,
                InvocationType=invocation_type,
                Payload=json.dumps(payload)
            )
            
            if invocation_type == 'RequestResponse':
                result = json.loads(response['Payload'].read())
                return result
            else:
                return {'status': 'invoked_async'}
                
        except Exception as e:
            logger.error(f"Failed to invoke Lambda function {function_name}: {e}")
            return None
    
    # Message Queuing and Notifications
    async def create_processing_queue(
        self,
        queue_name: str,
        dead_letter_queue: bool = True,
        max_receive_count: int = 3
    ) -> Optional[str]:
        """
        Create SQS queue for job processing
        
        Args:
            queue_name: Queue name
            dead_letter_queue: Create dead letter queue
            max_receive_count: Max receives before dead letter
            
        Returns:
            Optional[str]: Queue URL if successful
        """
        try:
            # Create main queue
            response = self.sqs_client.create_queue(
                QueueName=queue_name,
                Attributes={
                    'MessageRetentionPeriod': '1209600',  # 14 days
                    'VisibilityTimeoutSeconds': '300',    # 5 minutes
                    'ReceiveMessageWaitTimeSeconds': '20' # Long polling
                }
            )
            queue_url = response['QueueUrl']
            
            # Create dead letter queue if requested
            if dead_letter_queue:
                dlq_response = self.sqs_client.create_queue(
                    QueueName=f"{queue_name}-dlq"
                )
                dlq_url = dlq_response['QueueUrl']
                
                # Get DLQ ARN
                dlq_attributes = self.sqs_client.get_queue_attributes(
                    QueueUrl=dlq_url,
                    AttributeNames=['QueueArn']
                )
                dlq_arn = dlq_attributes['Attributes']['QueueArn']
                
                # Configure redrive policy
                redrive_policy = {
                    'deadLetterTargetArn': dlq_arn,
                    'maxReceiveCount': max_receive_count
                }
                
                self.sqs_client.set_queue_attributes(
                    QueueUrl=queue_url,
                    Attributes={
                        'RedrivePolicy': json.dumps(redrive_policy)
                    }
                )
            
            logger.info(f"Created SQS queue: {queue_name}")
            return queue_url
            
        except Exception as e:
            logger.error(f"Failed to create SQS queue: {e}")
            return None
    
    async def send_processing_message(
        self,
        queue_url: str,
        job: CloudProcessingJob,
        delay_seconds: int = 0
    ) -> bool:
        """
        Send processing job to SQS queue
        
        Args:
            queue_url: SQS queue URL
            job: Processing job
            delay_seconds: Message delay
            
        Returns:
            bool: Success status
        """
        try:
            message_body = json.dumps(asdict(job), default=str)
            
            self.sqs_client.send_message(
                QueueUrl=queue_url,
                MessageBody=message_body,
                DelaySeconds=delay_seconds,
                MessageAttributes={
                    'JobType': {
                        'StringValue': job.processing_type,
                        'DataType': 'String'
                    },
                    'Priority': {
                        'StringValue': str(job.priority),
                        'DataType': 'Number'
                    }
                }
            )
            
            logger.info(f"Sent processing message for job: {job.job_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send processing message: {e}")
            return False
    
    # Resource Monitoring and Management
    async def get_resource_utilization(self) -> Dict[str, Any]:
        """
        Get current resource utilization metrics
        
        Returns:
            Dict[str, Any]: Resource utilization data
        """
        try:
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=1)
            
            # Get EC2 metrics
            ec2_metrics = self.cloudwatch_client.get_metric_statistics(
                Namespace='AWS/EC2',
                MetricName='CPUUtilization',
                Dimensions=[],
                StartTime=start_time,
                EndTime=end_time,
                Period=300,
                Statistics=['Average', 'Maximum']
            )
            
            # Get S3 metrics
            s3_metrics = self.cloudwatch_client.get_metric_statistics(
                Namespace='AWS/S3',
                MetricName='NumberOfObjects',
                Dimensions=[],
                StartTime=start_time,
                EndTime=end_time,
                Period=3600,
                Statistics=['Average']
            )
            
            # Get Batch metrics
            batch_metrics = self.cloudwatch_client.get_metric_statistics(
                Namespace='AWS/Batch',
                MetricName='RunnableJobs',
                Dimensions=[],
                StartTime=start_time,
                EndTime=end_time,
                Period=300,
                Statistics=['Average', 'Maximum']
            )
            
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'ec2_cpu_utilization': ec2_metrics.get('Datapoints', []),
                's3_object_count': s3_metrics.get('Datapoints', []),
                'batch_runnable_jobs': batch_metrics.get('Datapoints', [])
            }
            
        except Exception as e:
            logger.error(f"Failed to get resource utilization: {e}")
            return {}
    
    async def optimize_costs(self) -> Dict[str, Any]:
        """
        Analyze and suggest cost optimizations
        
        Returns:
            Dict[str, Any]: Cost optimization recommendations
        """
        try:
            recommendations = []
            
            # Check for underutilized instances
            response = self.ec2_client.describe_instances(
                Filters=[
                    {'Name': 'instance-state-name', 'Values': ['running']},
                    {'Name': 'tag:Project', 'Values': ['Deep-Sea-eDNA-Pipeline']}
                ]
            )
            
            running_instances = []
            for reservation in response['Reservations']:
                running_instances.extend(reservation['Instances'])
            
            if len(running_instances) > 5:
                recommendations.append({
                    'type': 'scale_down',
                    'description': f'Consider reducing instance count: {len(running_instances)} running',
                    'potential_savings': len(running_instances) * 0.1 * 24  # Estimated daily savings
                })
            
            # Check S3 storage classes
            # This would require more detailed S3 analysis
            recommendations.append({
                'type': 'storage_optimization',
                'description': 'Review S3 storage classes for archive data',
                'potential_savings': 'Up to 70% for infrequently accessed data'
            })
            
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'recommendations': recommendations,
                'total_estimated_monthly_savings': sum(
                    r.get('potential_savings', 0) * 30 
                    for r in recommendations 
                    if isinstance(r.get('potential_savings'), (int, float))
                )
            }
            
        except Exception as e:
            logger.error(f"Failed to analyze cost optimization: {e}")
            return {}

    async def cleanup_resources(self, max_age_hours: int = 24) -> Dict[str, int]:
        """
        Clean up old/unused resources
        
        Args:
            max_age_hours: Maximum age for resources before cleanup
            
        Returns:
            Dict[str, int]: Cleanup statistics
        """
        cleanup_stats = {
            'instances_terminated': 0,
            'volumes_deleted': 0,
            'snapshots_deleted': 0
        }
        
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)
            
            # Find old instances
            response = self.ec2_client.describe_instances(
                Filters=[
                    {'Name': 'instance-state-name', 'Values': ['running', 'stopped']},
                    {'Name': 'tag:Project', 'Values': ['Deep-Sea-eDNA-Pipeline']},
                    {'Name': 'tag:Temporary', 'Values': ['true']}
                ]
            )
            
            for reservation in response['Reservations']:
                for instance in reservation['Instances']:
                    launch_time = instance['LaunchTime'].replace(tzinfo=None)
                    if launch_time < cutoff_time:
                        # Terminate old temporary instances
                        self.ec2_client.terminate_instances(
                            InstanceIds=[instance['InstanceId']]
                        )
                        cleanup_stats['instances_terminated'] += 1
                        logger.info(f"Terminated old instance: {instance['InstanceId']}")
            
            logger.info(f"Cleanup completed: {cleanup_stats}")
            return cleanup_stats
            
        except Exception as e:
            logger.error(f"Failed to cleanup resources: {e}")
            return cleanup_stats


# Demo function
async def demo_aws_cloud_integration():
    """Demonstrate AWS cloud integration capabilities"""
    print("=== AWS Cloud Integration Demo ===")
    
    try:
        # Initialize AWS manager (will use default credentials)
        cloud_manager = AWSCloudManager(
            region='us-east-1',
            resource_config=AWSResourceConfig(
                instance_type='t3.medium',
                region='us-east-1'
            ),
            auto_scaling_config=AutoScalingConfig(
                min_instances=1,
                max_instances=5,
                target_cpu_utilization=75.0
            )
        )
        
        print("✓ AWS Cloud Manager initialized")
        
        # Create a test processing job
        test_job = CloudProcessingJob(
            job_id='test-job-001',
            job_name='eDNA-sequence-analysis',
            input_data_path='s3://edna-data/sequences/sample-001.fastq',
            output_data_path='s3://edna-results/analysis/sample-001/',
            processing_type='sequence_analysis',
            compute_requirements={
                'cpu_cores': 4,
                'memory_gb': 8,
                'storage_gb': 50
            },
            priority=1,
            timeout_minutes=120
        )
        
        print(f"✓ Created test job: {test_job.job_id}")
        
        # Get resource utilization
        utilization = await cloud_manager.get_resource_utilization()
        print(f"✓ Retrieved resource utilization data")
        
        # Get cost optimization recommendations
        cost_analysis = await cloud_manager.optimize_costs()
        print(f"✓ Generated cost optimization recommendations")
        print(f"  Recommendations: {len(cost_analysis.get('recommendations', []))}")
        
        # Simulate storage bucket creation (commented out to avoid actual AWS calls)
        # bucket_created = await cloud_manager.create_storage_bucket(
        #     bucket_name='edna-pipeline-demo-bucket',
        #     versioning_enabled=True
        # )
        # print(f"✓ Storage bucket creation: {'Success' if bucket_created else 'Failed'}")
        
        print("\n=== Demo Features ===")
        print("1. S3 Storage Management:")
        print("   - Bucket creation with versioning and lifecycle rules")
        print("   - Compressed data upload/download")
        print("   - Automated archiving to Glacier/Deep Archive")
        
        print("\n2. EC2 Auto-Scaling:")
        print("   - Dynamic instance scaling based on CPU utilization")
        print("   - Launch templates with custom AMIs")
        print("   - Automatic cost optimization")
        
        print("\n3. AWS Batch Processing:")
        print("   - Large-scale parallel sequence analysis")
        print("   - Job queues with priority handling")
        print("   - Automatic retry and error handling")
        
        print("\n4. Lambda Functions:")
        print("   - Serverless data preprocessing")
        print("   - Event-driven analysis triggers")
        print("   - Cost-effective short-duration tasks")
        
        print("\n5. Monitoring & Cost Optimization:")
        print("   - Real-time resource utilization tracking")
        print("   - Automated cost optimization recommendations")
        print("   - Resource cleanup and lifecycle management")
        
        return True
        
    except Exception as e:
        print(f"✗ Demo failed: {e}")
        return False


if __name__ == "__main__":
    asyncio.run(demo_aws_cloud_integration())