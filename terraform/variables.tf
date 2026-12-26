# --- Identity and naming ---------------------------------------------------------------------------

variable "name_prefix" {
  description = <<-EOT
    Prefix for every resource this module creates. It is the ONLY thing separating two instantiations
    in the same AWS account, which is not hypothetical: running a production deployment and a testbed
    side by side is the normal case. Change it and you get a completely independent deployment; reuse
    it and you collide.
  EOT
  type        = string
  default     = null

  validation {
    # S3 bucket names, IAM names and ECS names have overlapping-but-different rules; this is the
    # intersection, so a prefix that validates here is safe for all of them.
    condition     = var.name_prefix == null ? true : can(regex("^[a-z0-9][a-z0-9-]{1,26}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 3-28 chars, lowercase alphanumeric and hyphens, not starting or ending with a hyphen."
  }
}

variable "tags" {
  description = "Tags applied to every taggable resource, merged over the provider's default_tags."
  type        = map(string)
  default     = {}

  # COST ATTRIBUTION: pass a tag whose KEY is an ACTIVATED cost allocation tag in your payer account, or
  # this platform's spend cannot be isolated in Cost Explorer at all. A sensible-looking key that has not
  # been activated is invisible there - the tag exists on the resource and Cost Explorer cannot group by it.
  #
  #   aws ce get-tags --time-period Start=<date>,End=<date>   # tag keys you can actually group by
  #
  # Prefer `aws ce get-tags` over `aws ce list-cost-allocation-tags`: the latter needs the payer account
  # and returns AccessDenied from a linked account. Cost allocation tags are also NOT retroactive, so tag
  # before you want the data, and allow ~24h for values to appear.
  #
  # If you want Terraform to ACTIVATE a key rather than just apply it, `aws_ce_cost_allocation_tag` is the
  # resource - but it must run in the PAYER account, so it cannot live in this module.
  #
  # What this module cannot tag for you, and you should handle separately:
  #   * **An adopted S3 bucket (`create_bucket = false`) - permanently, not as an oversight.** Verified
  #     against the provider schema: of 1,700 AWS resource types there is no standalone S3 tagging
  #     resource, so tags can only be set on a bucket Terraform manages. Importing it would put the
  #     bucket holding every scan in scope for `tofu destroy`, which adoption exists to prevent. Tag it
  #     out of band - RUNBOOK.md has the command. A bucket this module CREATES is tagged normally.
  #   * An adopted Secrets Manager secret, UNLESS `tag_adopted_secret = true` - `aws_secretsmanager_tag`
  #     can tag a secret without owning it, so that path is available and opt-in.
  #   * EventBridge Scheduler schedules. They are only taggable via their schedule GROUP, and this module
  #     uses the shared `default` group. Scheduler cost here is negligible (a few dozen invocations a day
  #     against a 1M free tier), so this is noted rather than solved.
  #   * A task started by hand with `aws ecs run-task` - it needs an explicit
  #     `--propagate-tags TASK_DEFINITION`, or the task runs untagged and its Fargate cost is
  #     unattributable. Scheduled runs are fine: the schedule sets `propagate_tags = "TASK_DEFINITION"`.
}

# --- Grafana Cloud target --------------------------------------------------------------------------
#
# NO USABLE DEFAULTS on any of these, on purpose. A default would mean a `terraform apply` in the lab
# silently scanning one org and writing series into the wrong production stack. They default to null
# only so that manifest mode can supply them; the consumer_manifest validation makes each one required
# without a manifest, and refused alongside one, so a missing value is still a plan-time error.

variable "grafana_org_id" {
  description = "Grafana Cloud organisation id the collector scans (gcom `/orgs/<id>`)."
  type        = string
  default     = null
}

variable "write_stack_slug" {
  description = "Slug of the single stack the platform publishes to. Everything lands here, so this is also the series denominator."
  type        = string
  default     = null
}

variable "mimir_write_url" {
  description = "Base URL for Mimir remote_write, e.g. https://prometheus-prod-NN-<region>.grafana.net. No path suffix."
  type        = string
  default     = null

  validation {
    condition     = var.mimir_write_url == null ? true : startswith(var.mimir_write_url, "https://")
    error_message = "mimir_write_url must be https:// - the collector refuses a non-TLS endpoint by construction."
  }
}

variable "mimir_tenant" {
  description = "Mimir tenant id - the stack's hmInstancePromId. NOT the stack id; that fails as a 401 rather than a crash."
  type        = string
  default     = null
}

variable "loki_write_url" {
  description = "Base URL for the Loki push API, e.g. https://logs-prod-NNN.grafana.net. No path suffix."
  type        = string
  default     = null

  validation {
    condition     = var.loki_write_url == null ? true : can(regex("^https://[A-Za-z0-9.-]+/?$", var.loki_write_url))
    error_message = "loki_write_url must be an HTTPS origin with no path, query or fragment."
  }
}

variable "loki_tenant" {
  description = "Loki tenant id - the stack's hlInstanceId."
  type        = string
  default     = null
}

# --- Storage ---------------------------------------------------------------------------------------

variable "create_bucket" {
  description = <<-EOT
    Create the S3 bucket. Set false to adopt a bucket that already exists. By default adoption leaves
    lifecycle, public-access blocking, versioning, encryption and bucket policy outside this module;
    set `manage_adopted_bucket_config` to have the module manage them. Otherwise verify those
    separately, including targeted raw label-risk retention and a non-TLS deny before raw publication.
  EOT
  type        = bool
  default     = true
}

variable "manage_adopted_bucket_config" {
  description = <<-EOT
    With `create_bucket = false`, manage the adopted bucket's public-access block, versioning,
    encryption, lifecycle rules and TLS-deny bucket policy exactly as for a created bucket. The bucket
    itself is never managed, so destroy cannot reach its objects. Each of these resources REPLACES the
    bucket's existing configuration of that kind: merge any extra lifecycle rules or policy statements
    the owner needs into the module first. Turning this back off later destroys the managed resources,
    which suspends versioning and removes the lifecycle rules and policy; set the replacements first.
  EOT
  type        = bool
  default     = false
}

variable "bucket_policy_source_json" {
  description = "Optional JSON policy document whose statements are merged into the module-managed bucket policy, for an adopted bucket that needs extra statements kept. The module's DenyInsecureTransport statement always applies. Empty means the module statement alone."
  type        = string
  default     = ""

  validation {
    condition     = var.bucket_policy_source_json == "" || can(jsondecode(var.bucket_policy_source_json).Statement)
    error_message = "bucket_policy_source_json must be empty or a JSON policy document with a Statement."
  }
}

variable "bucket_name" {
  description = "Bucket name. Defaults to `<name_prefix>-data` when empty. Required to be set explicitly when create_bucket is false."
  type        = string
  default     = ""
}

variable "scan_retention_days" {
  description = "Positive whole days until current objects in scans/ and the reserved views/risk_label_hygiene.json prefix become eligible for lifecycle expiry since last publication. Other last-good views do not expire."
  type        = number
  default     = 90

  validation {
    condition     = var.scan_retention_days > 0 && floor(var.scan_retention_days) == var.scan_retention_days
    error_message = "scan_retention_days must be a positive whole number of days."
  }
}

variable "coverage_score_weights" {
  description = "Relative weights for the seven visible service observability-completeness components. Zero excludes a component from the score but not from the S3 evidence columns."
  type = object({
    metrics   = number
    logs      = number
    traces    = number
    profiles  = number
    dashboard = number
    alert     = number
    slo       = number
  })
  default = {
    metrics   = 1
    logs      = 1
    traces    = 1
    profiles  = 1
    dashboard = 1
    alert     = 1
    slo       = 1
  }

  validation {
    condition = (
      alltrue([for weight in values(var.coverage_score_weights) : weight >= 0]) &&
      sum(values(var.coverage_score_weights)) > 0
    )
    error_message = "coverage_score_weights must be non-negative and at least one weight must be above zero."
  }
}

variable "dashboard_detail_enabled" {
  description = "Fetch every dashboard JSON on the daily tier to enable literal service_name query-selector evidence. A failed detail census un-scores dashboard coverage for that stack."
  type        = bool
  default     = false
}

variable "expected_retention_policy" {
  description = "Optional per-stream Loki retention expectations. This is deployment policy, not discovered estate state. An empty list disables policy-gap reporting."
  type = list(object({
    selector       = string
    minimum_period = string
  }))
  default = []

  validation {
    condition = alltrue([
      for policy in var.expected_retention_policy :
      trimspace(policy.selector) != "" &&
      can(regex("^[0-9]+([.][0-9]+)?[dh]$", trimspace(policy.minimum_period)))
    ])
    error_message = "Each retention expectation needs a non-empty selector and a minimum_period in hours or days, such as 24h or 14d."
  }
}

variable "fleet_default_scrape_interval" {
  description = "The organisation's expected scrape cadence. Fleet Management pipelines scraping faster than this raise DPM and are reported as findings. Deployment policy, not discovered estate state."
  type        = string
  default     = "60s"

  validation {
    condition = (
      can(regex("^([0-9]+([.][0-9]+)?(ms|s|m|h))+$", var.fleet_default_scrape_interval)) &&
      !can(regex("^([0.]+(ms|s|m|h))+$", var.fleet_default_scrape_interval))
    )
    error_message = "fleet_default_scrape_interval must be a positive duration such as 60s, 1m or 1m30s."
  }
}

# --- Credentials -----------------------------------------------------------------------------------

variable "create_secret" {
  description = <<-EOT
    Create the Secrets Manager container for the collector's two Grafana Cloud tokens. The VALUES are
    never managed here - Terraform state is not a secret store, and a token in a plan output is a
    token in a CI log. Write them out of band:

      aws secretsmanager put-secret-value --secret-id <name> --secret-string file://<protected-token-json>

    The JSON uses reader_secret_key and writer_secret_key; include provisioner_secret_key when the
    provisioner is created. GCINSIGHT_ORG_ID is configured separately, not a token. Never put token
    values in shell history, Terraform variables or state. Live writes require separate approval.
  EOT
  type        = bool
  default     = true
}

variable "tag_adopted_secret" {
  description = <<-EOT
    Apply `tags` to the Secrets Manager secret when it is ADOPTED (`create_secret = false`), using
    `aws_secretsmanager_tag`. Off by default: this module does not write to resources it did not create
    unless asked. Turn it on when the secret's cost or ownership needs to be attributable in Cost Explorer.

    There is deliberately no S3 equivalent - the AWS provider has no standalone S3 bucket tagging
    resource, so an adopted bucket must be tagged out of band. See RUNBOOK.md.
  EOT
  type        = bool
  default     = false
}

variable "secret_name" {
  description = "Secrets Manager secret holding GCINSIGHT_READ_TOKEN and GCINSIGHT_WRITE_TOKEN as JSON keys. Defaults to `<name_prefix>/tokens`."
  type        = string
  default     = ""
}

variable "reader_secret_key" {
  description = "JSON key inside the secret holding the read (scanning) token."
  type        = string
  default     = "GCINSIGHT_READ_TOKEN"
}

variable "writer_secret_key" {
  description = "JSON key inside the secret holding the write (publishing) token."
  type        = string
  default     = "GCINSIGHT_WRITE_TOKEN"
}

# --- Container image -------------------------------------------------------------------------------

variable "create_ecr_repository" {
  description = "Create an ECR repository for the collector image. Set false when pushing to an existing registry."
  type        = bool
  default     = true
}

variable "image" {
  description = <<-EOT
    Full image reference the tasks run. Leave empty to use `<created ECR repo>:latest`.

    Pin a DIGEST rather than a tag for anything you care about reproducing: `:latest` means a task
    that fails today and succeeds tomorrow with no change in this configuration, which is the single
    most confusing failure mode a scheduled job has.
  EOT
  type        = string
  default     = ""
}

variable "task_architecture" {
  description = "Fargate CPU architecture, default ARM64. Must match the selected image; the collector is pure Python and the published image supports ARM64 and X86_64."
  type        = string
  default     = "ARM64"

  validation {
    condition     = contains(["ARM64", "X86_64"], var.task_architecture)
    error_message = "task_architecture must be ARM64 or X86_64, and must match how the image was built - a mismatch fails at runtime with `exec format error`, not at plan time."
  }
}

# --- Network ---------------------------------------------------------------------------------------

variable "subnet_ids" {
  description = <<-EOT
    Subnets the Fargate tasks run in. They need egress to grafana.com, the Grafana Cloud write
    endpoints, S3, Secrets Manager, ECR and CloudWatch Logs - so either a NAT path or the
    corresponding VPC endpoints. Public subnets additionally need assign_public_ip.
  EOT
  type        = list(string)

  validation {
    condition     = length(var.subnet_ids) > 0
    error_message = "at least one subnet is required."
  }
}

variable "security_group_ids" {
  description = "Security groups for the tasks. Leave empty to have the module create one with egress on 443 only."
  type        = list(string)
  default     = []
}

variable "assign_public_ip" {
  description = "Assign a public IP. Required when subnet_ids are public subnets with no NAT."
  type        = bool
  default     = false
}

# --- Schedule --------------------------------------------------------------------------------------

variable "schedules_enabled" {
  description = <<-EOT
    Master switch for all collector schedules and the provisioner schedule when created. When false
    the schedules do not fire; this does not authorize an apply or prevent manual task invocation.
    Individual tiers can also be disabled in var.tiers. Provisioner scheduling additionally requires
    provisioner_enabled; create_provisioner independently controls whether that task exists.
  EOT
  type        = bool
  default     = true
}

variable "schedule_timezone" {
  description = "EventBridge Scheduler timezone for all scan and provisioner cron expressions, default UTC. Deployment overrides must account for DST; T4 validates elapsed baseline intervals independently. See RUNBOOK.md's scheduled-jobs table."
  type        = string
  default     = "UTC"
}

variable "tiers" {
  description = <<-EOT
    The four scan tiers. Each becomes one task definition and one EventBridge schedule, retained even
    when disabled. Module defaults: T1 hourly at :05, T2 daily, T3 six-hourly, T4 daily, interpreted in
    schedule_timezone (default UTC). Deployment expressions may override these cadences; RUNBOOK.md
    holds the canonical operator timetable. schedule_expression is optional: a t1-t4 entry without one
    takes the same default from `local.default_tier_schedules`, and in manifest mode the aws.<tier>_schedule
    key supplies it, so a manifest-mode consumer passes sizing only.

    Separate task definitions rather than one shared definition with per-schedule overrides, because
    EventBridge Scheduler's ECS target has NO container_overrides field - the AWS `EcsParameters` type
    does not support it. That constraint turns out to be useful: each tier gets its own sizing, and T3
    genuinely needs more memory than T1.

    deadline_seconds is the collector's internal caller-wait/work-admission budget and must stay
    shorter than the interval. ECS has no max-runtime setting: this budget does not hard-terminate
    local computation or surviving HTTP reads. See docs/source-resource-fences.md.
  EOT
  type = map(object({
    schedule_expression = optional(string)
    cpu                 = optional(number, 512)
    memory              = optional(number, 1024)
    deadline_seconds    = optional(number)
    enabled             = optional(bool, true)
    description         = optional(string, "")
  }))

  default = {
    # Hourly. One gcom call plus carry-forward, so it is cheap; it exists to keep T3's series resolvable
    # between runs and the dead-man's switch fresh.
    t1 = {
      schedule_expression = "cron(5 * * * ? *)"
      cpu                 = 512
      memory              = 1024
      deadline_seconds    = 900
      description         = "Hourly inventory + carry-forward of slower-tier series"
    }
    # Daily. The heaviest user of gcom by far (~813 calls), which is why it is not hourly. Runs after the
    # 03:15 provisioner so a stack it mints a reader for that night is scanned the same day.
    t2 = {
      schedule_expression = "cron(30 3 * * ? *)"
      cpu                 = 1024
      memory              = 2048
      deadline_seconds    = 3600
      description         = "Daily per-stack identity, plugin and service-account detail"
    }
    # Every 6 hours. Data plane across every stack: cardinality and Adaptive recommendations.
    # These signals can move within a day, and metrics are billed on active series rather than reads.
    #
    # **`deadline_seconds` must stay strictly SHORTER than the interval**, or a slow run overlaps the next
    # and both write `latest.json`. 3600 keeps the lock TTL (deadline + 5 min) well inside one interval.
    t3 = {
      schedule_expression = "cron(40 2,8,14,20 * * ? *)"
      cpu                 = 1024
      memory              = 4096
      deadline_seconds    = 3600
      description         = "6-hourly data-plane sweep"
    }
    # Daily, well after the 02:40 T3. Reads prior scans from S3 and makes no API calls at all, so its only
    # cost is a short Fargate task. Publishes both a week-over-week and a day-over-day diff.
    t4 = {
      schedule_expression = "cron(0 9 * * ? *)"
      cpu                 = 512
      memory              = 1024
      deadline_seconds    = 900
      description         = "Daily estate diff - 7-day and 1-day windows"
    }
  }
}

variable "schedule_retry_attempts" {
  description = <<-EOT
    EventBridge Scheduler retries for a failed RunTask *invocation*. This retries starting the task,
    not a scan that ran and exited non-zero - a scan that fails on coverage must not be silently
    re-run, because the second attempt spends the same rate-limit budget against the same wall.
  EOT
  type        = number
  default     = 2
}

variable "failure_notification_topic_arn" {
  description = "Existing standard SNS topic ARN in the module's account and region for Scheduler delivery failures and non-zero ECS task stops. Null disables notifications. The caller owns the topic policy and subscriptions."
  type        = string
  default     = null

  validation {
    condition     = var.failure_notification_topic_arn == null || can(regex("^arn:aws[a-z-]*:sns:[a-z0-9-]+:[0-9]{12}:[A-Za-z0-9_-]{1,256}$", var.failure_notification_topic_arn))
    error_message = "failure_notification_topic_arn must be null or a standard SNS topic ARN."
  }
}

variable "log_retention_days" {
  description = "CloudWatch Logs retention for task output."
  type        = number
  default     = 30
}

# --- Optional CloudWatch Logs -> Grafana Cloud Firehose path --------------------------------------

variable "firehose_logs_enabled" {
  description = <<-EOT
    Create an AWS Data Firehose delivery stream for the ECS task log group, its failed-record S3
    backup, and the required IAM roles. Default off: this is an additional delivery path, not part of
    the collector's core contract. Enabling this does NOT connect the CloudWatch log group; use the
    separate firehose_log_subscription_enabled switch only after one manual delivery has succeeded.
  EOT
  type        = bool
  default     = false
}

variable "firehose_log_subscription_enabled" {
  description = <<-EOT
    Connect the ECS CloudWatch log group to the Firehose stream. Keep false for the first apply so the
    stream can be tested with `aws firehose put-record` before any live task logs are forwarded. This
    may be true only when firehose_logs_enabled is also true.
  EOT
  type        = bool
  default     = false
}

variable "firehose_access_key_secret_arn" {
  description = <<-EOT
    ARN of an ADOPTED, dedicated Secrets Manager secret whose SecretString is a JSON object with the
    Grafana Firehose access key in `api_key`. Firehose requires that field for HTTP destinations and
    cannot select the credential from the collector's differently shaped multi-key secret. The module
    never reads or creates this secret and the value never enters Terraform state. Required only when
    firehose_logs_enabled is true.
  EOT
  type        = string
  default     = ""
}

variable "firehose_access_key_secret_kms_key_arn" {
  description = <<-EOT
    Optional customer-managed KMS key ARN used by the adopted Firehose access-key secret. Leave blank
    when the secret uses the default AWS Secrets Manager key. When set, the Firehose delivery role is
    granted kms:Decrypt and kms:DescribeKey on this key alone.
  EOT
  type        = string
  default     = ""
}

variable "firehose_failed_record_retention_days" {
  description = "Retention for objects Firehose could not deliver to Grafana Cloud."
  type        = number
  default     = 7

  validation {
    condition     = var.firehose_failed_record_retention_days >= 1
    error_message = "firehose_failed_record_retention_days must be at least 1."
  }
}

# --- Grafana-side reader ---------------------------------------------------------------------------

variable "create_views_reader_user" {
  description = <<-EOT
    Create the IAM user the Grafana Infinity datasource authenticates as. It gets GetObject on
    `views/*` and nothing else - deliberately NOT `scans/*`, which holds raw per-user identity detail
    that no dashboard needs. Verify with `aws iam simulate-principal-policy`, not by reading the JSON.

    No access key is created: that would put a long-lived credential in Terraform state. Mint it out
    of band and store it alongside the tokens.
  EOT
  type        = bool
  default     = true
}

# --- Per-stack reader credentials (PLAN 17D) -------------------------------------------------------

variable "stack_token_prefix" {
  description = "SSM Parameter Store prefix holding one SecureString per stack with its read-only reader token and reconciliation IDs. Passed as GCINSIGHT_STACK_TOKEN_PREFIX to both scan and provisioner tasks; keep external provisioning and IAM paths aligned."
  type        = string
  default     = "/gcinsight/stack-token"

  validation {
    condition     = startswith(var.stack_token_prefix, "/") && !endswith(var.stack_token_prefix, "/")
    error_message = "stack_token_prefix must start with / and must not end with one: the slug is appended as `<prefix>/<slug>`."
  }
}

variable "metric_prefix" {
  description = "External Prometheus metric prefix. Core remains canonical gcinsight; consumers may preserve an established public namespace."
  type        = string
  default     = "gcinsight"

  validation {
    condition     = can(regex("^[a-z][a-z0-9_.-]*$", var.metric_prefix))
    error_message = "metric_prefix must be a Prometheus-safe lower-case identifier prefix."
  }
}

variable "loki_job" {
  description = "Bounded Loki stream job identity for this consumer."
  type        = string
  default     = "gcinsight"
}

variable "collector_user_agent" {
  description = "HTTP User-Agent used by the Mimir remote writer."
  type        = string
  default     = "gcinsight-collector/1 (+grafana-ps)"
}

variable "role_name" {
  description = "Stable custom-role name reconciled on every stack. Changing it creates a parallel identity."
  type        = string
  default     = "custom:gcinsight.reader"
}

variable "role_display" {
  description = "Stable display name of the per-stack custom reader role."
  type        = string
  default     = "Grafana Cloud Org Insights reader"
}

variable "role_group" {
  description = "Stable group label of the per-stack custom reader role."
  type        = string
  default     = "Grafana Cloud Org Insights"
}

variable "reader_service_account_name" {
  description = "Stable basic-role-None service-account name reconciled on every stack."
  type        = string
  default     = "gcinsight-data"
}

variable "admin_service_account_name" {
  description = "Stable transient Admin service-account name used only during reconciliation."
  type        = string
  default     = "gcinsight-insights-provisioner"
}

variable "token_name_prefix" {
  description = "Stable org-unique prefix for per-stack token names."
  type        = string
  default     = "gcinsight-data"
}

variable "scan_runtime_config_digest" {
  description = "SHA-256 of the canonical non-secret scan-task environment projection. Empty permits generic defaults."
  type        = string
  default     = ""
}

variable "provisioner_runtime_config_digest" {
  description = "SHA-256 of the canonical non-secret provisioner environment projection. Empty permits generic defaults."
  type        = string
  default     = ""
}

variable "require_explicit_consumer_config" {
  description = "Require complete runtime projection digests and refuse generic-default fallback."
  type        = bool
  default     = false
}

variable "create_provisioner" {
  description = "Create the provisioner IAM role, task definition and schedule. The provisioner holds the only credential in this project that can write to gcom (stack-service-accounts:write), so it is a separate role from the collector's and is opt-in."
  type        = bool
  default     = false
}

variable "provisioner_secret_key" {
  description = "JSON key inside the secret holding the provisioner token (access policy `gcinsight-provisioner`: stacks:read + stack-service-accounts:write, org realm). Deliberately a different key from the collector's, so the collector's task definition cannot pick it up by accident."
  type        = string
  default     = "GCINSIGHT_PROVISION_TOKEN"
}

variable "provisioner_schedule_expression" {
  description = "Per-stack reader reconciliation cron expression, module default daily in schedule_timezone (default UTC); deployments may override it. The task is opt-in through create_provisioner. Healthy steady state is reads and zero writes. Keep reconciliation clear of scans and before T2 credential loading; see RUNBOOK.md's scheduled-jobs table."
  type        = string
  default     = "cron(15 3 * * ? *)"
}

variable "provisioner_enabled" {
  description = "Enable the reconciliation schedule when create_provisioner and schedules_enabled are also true. Module default true does not create the opt-in task. Disable to pause reconciliation without destroying it; existing credentials keep working, while new stacks wait."
  type        = bool
  default     = true
}

variable "provision_opt_out" {
  description = "Stack slugs to leave alone - ones the org has asked not to be provisioned against. These render as `opted out` in the coverage view rather than as failures; without that the missing-credential alert fires forever on a stack somebody deliberately excluded. This is the ONE piece of state that is genuine policy rather than discoverable, which is why it is configuration at all."
  type        = list(string)
  default     = []
}

variable "provisioner_product_reads" {
  description = "Optional, default-off read-only product families for the per-stack reader. SLO, Synthetic Monitoring and configured IRM integration grants apply only to deployments that explicitly select them."
  type        = list(string)
  default     = []

  validation {
    condition = length(distinct(var.provisioner_product_reads)) == length(var.provisioner_product_reads) && alltrue([
      for family in var.provisioner_product_reads : contains(["slo", "synthetic-monitoring", "synthetic-monitoring-query", "irm-integrations", "irm-alert-groups", "faro-apps", "ml-jobs", "cloud-accounts", "pdc-networks", "reports", "playlists", "library-panels"], family)
    ]) && (!contains(var.provisioner_product_reads, "synthetic-monitoring-query") || contains(var.provisioner_product_reads, "synthetic-monitoring"))
    error_message = "provisioner_product_reads accepts unique slo, synthetic-monitoring, synthetic-monitoring-query, irm-integrations, irm-alert-groups, faro-apps, ml-jobs, cloud-accounts, pdc-networks, reports, playlists and library-panels tokens; synthetic-monitoring-query requires synthetic-monitoring."
  }
}

variable "provisioner_cpu" {
  description = "Fargate CPU units for the provisioner. It is I/O bound on a 6 req/s rate limit, so the smallest size is correct."
  type        = string
  default     = "256"
}

variable "provisioner_memory" {
  description = "Fargate memory (MiB) for the provisioner."
  type        = string
  default     = "512"
}

variable "outcome_observer_enabled" {
  type        = bool
  default     = false
  description = "Record minimized scan outcomes and create a separate bounded observer task. Requires module-managed bucket retention; no Grafana credentials are granted to the observer."
}

variable "container_insights_enabled" {
  description = "Enable billed ECS Container Insights metrics. Default off; an explicit true can preserve a temporary owner-approved capture window during an image upgrade."
  type        = bool
  default     = false
}
