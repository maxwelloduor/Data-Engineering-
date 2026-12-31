variable "project" {
  description = "Existing GCP project used by the Zoomcamp environment"
  default     = "ny-taxi-456709"
}

variable "terraform_service_account" {
  description = "Existing service account impersonated by Terraform through ADC"
  default     = "zoomcamp@ny-taxi-456709.iam.gserviceaccount.com"
}

variable "region" {
  description = "Region"
  default     = "us-central1"
}

variable "gcs_location" {
  description = "Location of the existing GCS data lake bucket"
  default     = "US-WEST1"
}

variable "bq_location" {
  description = "Location of the existing BigQuery dataset"
  default     = "us-west1"
}

variable "bq_dataset_name" {
  description = "Existing BigQuery dataset"
  default     = "gcp_dataset"
}

variable "gcs_bucket_name" {
  description = "Existing GCS data lake bucket"
  default     = "ny-taxi-456709-storage-bucket"
}

variable "gcs_storage_class" {
  description = "Storage class of the existing GCS bucket"
  default     = "REGIONAL"
}