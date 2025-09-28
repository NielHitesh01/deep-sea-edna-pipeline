
# Azure Provider Configuration
terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }
  }
}

provider "azurerm" {
  features {}
}

# Resource Group
resource "azurerm_resource_group" "edna_pipeline" {
  name     = "rg-edna-pipeline"
  location = "East US"

  tags = {
    Project = "Deep-Sea-eDNA-Pipeline"
    Environment = "Production"
    Team = "Marine-Bioinformatics"
    CostCenter = "Research-CMLRE"
  }
}

# Virtual Network
resource "azurerm_virtual_network" "edna_vnet" {
  name                = "vnet-edna-pipeline"
  address_space       = ["10.0.0.0/16"]
  location            = azurerm_resource_group.edna_pipeline.location
  resource_group_name = azurerm_resource_group.edna_pipeline.name

  tags = {
    Project = "Deep-Sea-eDNA-Pipeline"
    Environment = "Production"
    Team = "Marine-Bioinformatics"
    CostCenter = "Research-CMLRE"
  }
}

# Subnet
resource "azurerm_subnet" "edna_subnet" {
  name                 = "subnet-edna-pipeline"
  resource_group_name  = azurerm_resource_group.edna_pipeline.name
  virtual_network_name = azurerm_virtual_network.edna_vnet.name
  address_prefixes     = ["10.0.1.0/24"]
}

# Network Security Group
resource "azurerm_network_security_group" "edna_nsg" {
  name                = "nsg-edna-pipeline"
  location            = azurerm_resource_group.edna_pipeline.location
  resource_group_name = azurerm_resource_group.edna_pipeline.name

  security_rule {
    name                       = "SSH"
    priority                   = 1001
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = "22"
    source_address_prefix      = "*"
    destination_address_prefix = "*"
  }

  security_rule {
    name                       = "HTTP"
    priority                   = 1002
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = "80"
    source_address_prefix      = "*"
    destination_address_prefix = "*"
  }

  security_rule {
    name                       = "HTTPS"
    priority                   = 1003
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = "443"
    source_address_prefix      = "*"
    destination_address_prefix = "*"
  }

  tags = {
    Project = "Deep-Sea-eDNA-Pipeline"
    Environment = "Production"
    Team = "Marine-Bioinformatics"
    CostCenter = "Research-CMLRE"
  }
}

# Virtual Machine Scale Set
resource "azurerm_linux_virtual_machine_scale_set" "edna_vmss" {
  name                = "vmss-edna-pipeline"
  resource_group_name = azurerm_resource_group.edna_pipeline.name
  location            = azurerm_resource_group.edna_pipeline.location
  sku                 = "Standard_D8s_v3"
  instances           = 1

  admin_username = "ednauser"

  disable_password_authentication = true

  source_image_reference {
    publisher = "Canonical"
    offer     = "0001-com-ubuntu-server-focal"
    sku       = "20_04-lts-gen2"
    version   = "latest"
  }

  os_disk {
    storage_account_type = "Premium_LRS"
    caching              = "ReadWrite"
  }

  admin_ssh_key {
    username   = "ednauser"
    public_key = var.ssh_public_key
  }

  network_interface {
    name    = "edna-nic"
    primary = true

    ip_configuration {
      name      = "internal"
      primary   = true
      subnet_id = azurerm_subnet.edna_subnet.id
    }
  }

  custom_data = base64encode(<<-EOF
#!/bin/bash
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

EOF
  )

  tags = {
    Project = "Deep-Sea-eDNA-Pipeline"
    Environment = "Production"
    Team = "Marine-Bioinformatics"
    CostCenter = "Research-CMLRE"
  }
}

# Auto Scale Settings
resource "azurerm_monitor_autoscale_setting" "edna_autoscale" {
  name                = "autoscale-edna-pipeline"
  resource_group_name = azurerm_resource_group.edna_pipeline.name
  location            = azurerm_resource_group.edna_pipeline.location
  target_resource_id  = azurerm_linux_virtual_machine_scale_set.edna_vmss.id

  profile {
    name = "defaultProfile"

    capacity {
      default = 1
      minimum = 1
      maximum = 20
    }

    rule {
      metric_trigger {
        metric_name        = "Percentage CPU"
        metric_resource_id = azurerm_linux_virtual_machine_scale_set.edna_vmss.id
        time_grain         = "PT1M"
        statistic          = "Average"
        time_window        = "PT5M"
        time_aggregation   = "Average"
        operator           = "GreaterThan"
        threshold          = 80.0
      }

      scale_action {
        direction = "Increase"
        type      = "ChangeCount"
        value     = "1"
        cooldown  = "PT5M"
      }
    }

    rule {
      metric_trigger {
        metric_name        = "Percentage CPU"
        metric_resource_id = azurerm_linux_virtual_machine_scale_set.edna_vmss.id
        time_grain         = "PT1M"
        statistic          = "Average"
        time_window        = "PT5M"
        time_aggregation   = "Average"
        operator           = "LessThan"
        threshold          = 30.0
      }

      scale_action {
        direction = "Decrease"
        type      = "ChangeCount"
        value     = "1"
        cooldown  = "PT5M"
      }
    }
  }

  tags = {
    Project = "Deep-Sea-eDNA-Pipeline"
    Environment = "Production"
    Team = "Marine-Bioinformatics"
    CostCenter = "Research-CMLRE"
  }
}

# Storage Account
resource "azurerm_storage_account" "edna_storage" {
  name                     = "deepseaednadata"
  resource_group_name      = azurerm_resource_group.edna_pipeline.name
  location                 = azurerm_resource_group.edna_pipeline.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
  is_hns_enabled           = true

  tags = {
    Project = "Deep-Sea-eDNA-Pipeline"
    Environment = "Production"
    Team = "Marine-Bioinformatics"
    CostCenter = "Research-CMLRE"
  }
}

# Storage Containers

resource "azurerm_storage_container" "edna_raw_sequences" {
  name                  = "raw-sequences"
  storage_account_name  = azurerm_storage_account.edna_storage.name
  container_access_type = "private"
}

resource "azurerm_storage_container" "edna_processed_results" {
  name                  = "processed-results"
  storage_account_name  = azurerm_storage_account.edna_storage.name
  container_access_type = "private"
}

resource "azurerm_storage_container" "edna_analysis_reports" {
  name                  = "analysis-reports"
  storage_account_name  = azurerm_storage_account.edna_storage.name
  container_access_type = "private"
}

resource "azurerm_storage_container" "edna_temp_storage" {
  name                  = "temp-storage"
  storage_account_name  = azurerm_storage_account.edna_storage.name
  container_access_type = "private"
}

# SQL Database
resource "azurerm_mssql_server" "edna_sql_server" {
  name                         = "edna-sql-server"
  resource_group_name          = azurerm_resource_group.edna_pipeline.name
  location                     = azurerm_resource_group.edna_pipeline.location
  version                      = "12.0"
  administrator_login          = "edna_admin"
  administrator_login_password = var.sql_admin_password

  tags = {
    Project = "Deep-Sea-eDNA-Pipeline"
    Environment = "Production"
    Team = "Marine-Bioinformatics"
    CostCenter = "Research-CMLRE"
  }
}

resource "azurerm_mssql_database" "edna_database" {
  name           = "marine_biodiversity"
  server_id      = azurerm_mssql_server.edna_sql_server.id
  collation      = "SQL_Latin1_General_CP1_CI_AS"
  license_type   = "LicenseIncluded"
  max_size_gb    = 500
  sku_name       = "GP_Gen5_2"

  tags = {
    Project = "Deep-Sea-eDNA-Pipeline"
    Environment = "Production"
    Team = "Marine-Bioinformatics"
    CostCenter = "Research-CMLRE"
  }
}

# Variables
variable "ssh_public_key" {
  description = "SSH public key for VM access"
  type        = string
}

variable "sql_admin_password" {
  description = "SQL Server admin password"
  type        = string
  sensitive   = true
}

# Outputs
output "storage_account_name" {
  value = azurerm_storage_account.edna_storage.name
}

output "sql_server_fqdn" {
  value = azurerm_mssql_server.edna_sql_server.fully_qualified_domain_name
}

output "vmss_name" {
  value = azurerm_linux_virtual_machine_scale_set.edna_vmss.name
}
