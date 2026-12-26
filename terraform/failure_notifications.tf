locals {
  task_failure_families = merge(
    length(local.tiers) == 0 ? {} : {
      scan = tolist([for task in aws_ecs_task_definition.scan : task.arn_without_revision])
    },
    local.inputs.create_provisioner ? {
      provisioner = tolist(aws_ecs_task_definition.provisioner[*].arn_without_revision)
    } : {},
  )
}

resource "aws_sqs_queue" "scheduler_dlq" {
  count = var.failure_notification_topic_arn == null ? 0 : 1

  name                    = "${local.inputs.name_prefix}-scheduler-dlq"
  sqs_managed_sse_enabled = true
  tags                    = local.tags

  lifecycle {
    precondition {
      condition = startswith(var.failure_notification_topic_arn, join(":", [
        "arn", data.aws_partition.current.partition, "sns", data.aws_region.current.region,
        data.aws_caller_identity.current.account_id, "",
      ]))
      error_message = "The failure notification topic must be in the module's AWS account and region."
    }
  }
}

resource "aws_cloudwatch_metric_alarm" "scheduler_dlq" {
  count = length(aws_sqs_queue.scheduler_dlq)

  alarm_name          = aws_sqs_queue.scheduler_dlq[0].name
  alarm_description   = "A scan or provisioner invocation failed EventBridge Scheduler delivery. Inspect the scheduler dead-letter queue before retrying."
  namespace           = "AWS/SQS"
  metric_name         = "ApproximateNumberOfMessagesVisible"
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  dimensions          = { QueueName = aws_sqs_queue.scheduler_dlq[0].name }
  alarm_actions       = [var.failure_notification_topic_arn]
  tags                = local.tags
}

resource "aws_cloudwatch_event_rule" "task_failure" {
  for_each = var.failure_notification_topic_arn == null ? {} : local.task_failure_families

  name        = "${local.inputs.name_prefix}-ecs-${each.key}-failed"
  description = "A ${each.key} task in this collector cluster stopped with a failing exit code."
  event_pattern = jsonencode({
    source        = ["aws.ecs"]
    "detail-type" = ["ECS Task State Change"]
    detail = {
      clusterArn        = [aws_ecs_cluster.this.arn]
      lastStatus        = ["STOPPED"]
      taskDefinitionArn = [for arn in each.value : { prefix = "${arn}:" }]
      # Exit 4 means the collector intentionally yielded to another run holding the scan lock.
      containers = { exitCode = [{ "anything-but" = each.key == "scan" ? [0, 4] : [0] }] }
    }
  })
  tags = local.tags
}

resource "aws_cloudwatch_event_target" "task_failure" {
  for_each = { for job, rule in aws_cloudwatch_event_rule.task_failure : job => rule.name }

  rule      = each.value
  target_id = "failure-notifications"
  arn       = var.failure_notification_topic_arn

  # Report enough to find the failed task, without forwarding raw ECS overrides or stop details.
  input_transformer {
    input_paths = {
      task           = "$.detail.taskArn"
      taskDefinition = "$.detail.taskDefinitionArn"
    }
    input_template = <<-EOT
      {"message":"Collector ECS task failed","taskArn":<task>,"taskDefinitionArn":<taskDefinition>}
    EOT
  }
}
