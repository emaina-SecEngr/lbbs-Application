# ============================================================
# LBBS Terraform — WAF (Web Application Firewall)
# ============================================================
# Protects the application from common web attacks.
# Sits in front of the ALB and blocks malicious requests.
# ============================================================

resource "aws_wafv2_web_acl" "lbbs" {
  name        = "${var.project_name}-waf"
  description = "WAF rules for LBBS application"
  scope       = "REGIONAL"

  default_action { allow {} }

  # ── Rule 1: Block SQL Injection ──
  rule {
    name     = "block-sql-injection"
    priority = 1
    override_action { none {} }

    statement {
      managed_rule_group_statement {
        name        = "AWSManagedRulesSQLiRuleSet"
        vendor_name = "AWS"
      }
    }

    visibility_config {
      sampled_requests_enabled   = true
      cloudwatch_metrics_enabled = true
      metric_name                = "${var.project_name}-sqli"
    }
  }

  # ── Rule 2: Block Common Exploits ──
  rule {
    name     = "block-common-exploits"
    priority = 2
    override_action { none {} }

    statement {
      managed_rule_group_statement {
        name        = "AWSManagedRulesCommonRuleSet"
        vendor_name = "AWS"
      }
    }

    visibility_config {
      sampled_requests_enabled   = true
      cloudwatch_metrics_enabled = true
      metric_name                = "${var.project_name}-common"
    }
  }

  # ── Rule 3: Rate Limiting (prevent DDoS) ──
  rule {
    name     = "rate-limit"
    priority = 3

    action { block {} }

    statement {
      rate_based_statement {
        limit              = 2000  # Max 2000 requests per 5 minutes per IP
        aggregate_key_type = "IP"
      }
    }

    visibility_config {
      sampled_requests_enabled   = true
      cloudwatch_metrics_enabled = true
      metric_name                = "${var.project_name}-rate-limit"
    }
  }

  visibility_config {
    cloudwatch_metrics_enabled = true
    metric_name                = "${var.project_name}-waf"
    sampled_requests_enabled   = true
  }

  tags = { Name = "${var.project_name}-waf" }
}

# Attach WAF to the Load Balancer
resource "aws_wafv2_web_acl_association" "lbbs" {
  resource_arn = aws_lb.lbbs.arn
  web_acl_arn  = aws_wafv2_web_acl.lbbs.arn
}