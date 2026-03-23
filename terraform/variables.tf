# ============================================================
# LBBS Terraform — Variables
# ============================================================

variable "aws_region" {
  description = "AWS region to deploy to"
  type        = string
  default     = "us-west-2"
}

variable "environment" {
  description = "Environment name (dev, staging, production)"
  type        = string
  default     = "production"
}

variable "project_name" {
  description = "Project name used for naming all resources"
  type        = string
  default     = "lbbs"
}

variable "admin_users" {
  description = "List of LBB admin users to create in IAM"
  type = list(object({
    username = string
    email    = string
    role     = string
  }))
  default = [
    {
      username = "eliud.maina"
      email    = "emaina@arizona.edu"
      role     = "admin"
    },
  ]


variable "school_districts" {
  description = "List of school districts for IAM group creation"
  type        = list(string)
  default = [
    "Tucson-USD",
    "Sunnyside-USD",
    "Amphitheater-USD",
    "Marana-USD",
    "Catalina-Foothills-USD",
    "Flowing-Wells-USD",
    "Tanque-Verde-USD",
    "Vail-USD",
  ]
}

variable "okta_domain" {
  description = "Okta domain (e.g., dev-123456.okta.com)"
  type        = string
  default     = ""
}

variable "okta_client_id" {
  description = "Okta OIDC client ID for AWS federation"
  type        = string
  default     = ""
}

variable "okta_saml_metadata_url" {
  description = "Okta SAML metadata URL for SSO federation"
  type        = string
  default     = ""
}
# ── Database ──
variable "db_password" {
  description = "PostgreSQL database password"
  type        = string
  sensitive   = true  # Never shown in logs
  default     = ""
}

# ── Secrets ──
variable "jwt_secret_key" {
  description = "JWT signing key"
  type        = string
  sensitive   = true
  default     = ""
}

# ── Domain ──
variable "domain_name" {
  description = "Domain name for the application"
  type        = string
  default     = "lbbs.lifebeyondthebooksaz.org"
}

# ── Alerts ──
variable "alert_email" {
  description = "Email for CloudWatch alerts"
  type        = string
  default     = "emaina@arizona.edu"
}

