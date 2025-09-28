"""
Cloud Platform Integration Module for Deep-Sea eDNA Pipeline

This module provides comprehensive cloud platform integration supporting:
- AWS and Azure cloud providers
- Multi-cloud orchestration and resource management
- Auto-scaling and cost optimization
- Infrastructure as code with Terraform generation
- Distributed processing and job management

Main Components:
- AWSCloudManager: AWS services integration
- AzureCloudManager: Azure services integration  
- CloudOrchestrator: Multi-cloud orchestration
- CloudConfigManager: Configuration and IaC management
"""

from .aws_cloud_manager import AWSCloudManager, CloudProcessingJob, AutoScalingConfig
from .azure_cloud_manager import AzureCloudManager, AzureResourceConfig, AzureScalingConfig
from .cloud_orchestrator import (
    CloudOrchestrator, CloudProvider, ProcessingPriority,
    DistributedJob, CloudResource, CloudCostAnalysis
)
from .cloud_config_manager import CloudConfigManager, CloudConfig

__version__ = "1.0.0"
__author__ = "CMLRE Marine Bioinformatics Team"

__all__ = [
    # AWS Components
    "AWSCloudManager",
    "CloudProcessingJob", 
    "AutoScalingConfig",
    
    # Azure Components
    "AzureCloudManager",
    "AzureResourceConfig",
    "AzureScalingConfig",
    
    # Orchestration Components
    "CloudOrchestrator",
    "CloudProvider",
    "ProcessingPriority",
    "DistributedJob", 
    "CloudResource",
    "CloudCostAnalysis",
    
    # Configuration Components
    "CloudConfigManager",
    "CloudConfig"
]