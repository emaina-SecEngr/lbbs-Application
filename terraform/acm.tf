# ============================================================
# LBBS Terraform — ACM (SSL Certificate)
# ============================================================
# COMMENTED OUT — Enable when real domain is configured.
# Requires domain ownership verification via DNS.
# ============================================================

# resource "aws_acm_certificate" "lbbs" {
#   domain_name       = var.domain_name
#   validation_method = "DNS"
#
#   subject_alternative_names = [
#     "*.${var.domain_name}",
#   ]
#
#   lifecycle {
#     create_before_destroy = true
#   }
#
#   tags = { Name = "${var.project_name}-ssl-cert" }
# }
