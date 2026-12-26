mock_provider "aws" {
  mock_resource "aws_s3_bucket" {
    defaults = { arn = "arn:aws:s3:::synthetic-insights-data" }
  }
  mock_resource "aws_iam_role" {
    defaults = { arn = "arn:aws:iam::123456789012:role/synthetic-task-role" }
  }
  mock_resource "aws_ecs_cluster" {
    defaults = { arn = "arn:aws:ecs:us-east-1:123456789012:cluster/synthetic-insights" }
  }
  mock_resource "aws_ecs_task_definition" {
    defaults = {
      arn                  = "arn:aws:ecs:us-east-1:123456789012:task-definition/synthetic-scan:1"
      arn_without_revision = "arn:aws:ecs:us-east-1:123456789012:task-definition/synthetic-scan"
    }
  }
  mock_resource "aws_sqs_queue" {
    defaults = { arn = "arn:aws:sqs:us-east-1:123456789012:synthetic-insights-scheduler-dlq" }
  }
  mock_data "aws_secretsmanager_secret" {
    defaults = { arn = "arn:aws:secretsmanager:us-east-1:123456789012:secret:synthetic-abcdef" }
  }
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
  mock_data "aws_partition" {
    defaults = { partition = "aws" }
  }
  mock_data "aws_region" {
    defaults = { region = "us-east-1" }
  }
  mock_data "aws_caller_identity" {
    defaults = { account_id = "123456789012" }
  }
}

variables {
  create_secret    = false
  secret_name      = "synthetic/secret"
  image            = "example.invalid/synthetic@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  name_prefix      = "synthetic-insights"
  grafana_org_id   = "123456"
  write_stack_slug = "synthetic"
  mimir_write_url  = "https://metrics.example.invalid"
  mimir_tenant     = "123456"
  loki_write_url   = "https://logs.example.invalid"
  loki_tenant      = "123456"
  subnet_ids       = ["subnet-synthetic"]
}

run "default_off_with_provisioner" {
  command = plan
  variables { create_provisioner = true }

  assert {
    condition = (
      length(aws_sqs_queue.scheduler_dlq) == 0 && length(aws_cloudwatch_metric_alarm.scheduler_dlq) == 0 &&
      length(aws_cloudwatch_event_rule.task_failure) == 0 && length(aws_cloudwatch_event_target.task_failure) == 0
    )
    error_message = "An omitted SNS topic must not create failure notification resources."
  }
  assert {
    condition = alltrue(concat(
      [for schedule in aws_scheduler_schedule.scan : length(one(schedule.target).dead_letter_config) == 0],
      [length(one(aws_scheduler_schedule.provisioner[0].target).dead_letter_config) == 0],
    ))
    error_message = "An omitted topic must not attach a DLQ to any schedule."
  }
}

run "topic_with_scans_only" {
  command = plan
  variables { failure_notification_topic_arn = "arn:aws:sns:us-east-1:123456789012:synthetic-failures" }

  assert {
    condition = (
      length(aws_sqs_queue.scheduler_dlq) == 1 && length(aws_cloudwatch_metric_alarm.scheduler_dlq) == 1 &&
      toset(keys(aws_cloudwatch_event_rule.task_failure)) == toset(["scan"]) &&
      toset(keys(aws_cloudwatch_event_target.task_failure)) == toset(["scan"])
    )
    error_message = "With a topic and no provisioner, only the scan failure rule and shared DLQ path should exist."
  }
}

run "topic_with_provisioner" {
  command = apply
  variables {
    create_provisioner             = true
    failure_notification_topic_arn = "arn:aws:sns:us-east-1:123456789012:synthetic-failures"
  }
  override_resource {
    target = aws_ecs_task_definition.provisioner[0]
    values = {
      arn                  = "arn:aws:ecs:us-east-1:123456789012:task-definition/synthetic-provisioner:1"
      arn_without_revision = "arn:aws:ecs:us-east-1:123456789012:task-definition/synthetic-provisioner"
    }
  }

  assert {
    condition = alltrue(concat(
      [for schedule in aws_scheduler_schedule.scan : one(one(schedule.target).dead_letter_config).arn == aws_sqs_queue.scheduler_dlq[0].arn],
      [one(one(aws_scheduler_schedule.provisioner[0].target).dead_letter_config).arn == aws_sqs_queue.scheduler_dlq[0].arn],
      )) && length([
      for statement in data.aws_iam_policy_document.scheduler.statement : statement
      if statement.actions == toset(["sqs:SendMessage"]) && statement.resources == toset([aws_sqs_queue.scheduler_dlq[0].arn])
    ]) == 1
    error_message = "All scan and provisioner schedules must reach the shared DLQ via a queue-scoped send grant."
  }
  assert {
    condition = (
      aws_sqs_queue.scheduler_dlq[0].sqs_managed_sse_enabled &&
      aws_cloudwatch_metric_alarm.scheduler_dlq[0].dimensions["QueueName"] == aws_sqs_queue.scheduler_dlq[0].name &&
      aws_cloudwatch_metric_alarm.scheduler_dlq[0].alarm_actions == toset([var.failure_notification_topic_arn]) &&
      toset(keys(aws_cloudwatch_event_target.task_failure)) == toset(["scan", "provisioner"]) &&
      alltrue([
        for job, target in aws_cloudwatch_event_target.task_failure :
        target.arn == var.failure_notification_topic_arn && target.rule == aws_cloudwatch_event_rule.task_failure[job].name
      ])
    )
    error_message = "The encrypted queue alarm and both ECS rules must target the supplied topic."
  }
  assert {
    condition = (
      alltrue([
        for rule in aws_cloudwatch_event_rule.task_failure :
        one(jsondecode(rule.event_pattern).detail.clusterArn) == aws_ecs_cluster.this.arn &&
        one(jsondecode(rule.event_pattern).detail.lastStatus) == "STOPPED"
      ]) &&
      tolist(jsondecode(aws_cloudwatch_event_rule.task_failure["scan"].event_pattern).detail.taskDefinitionArn[*].prefix) == tolist([for task in aws_ecs_task_definition.scan : "${task.arn_without_revision}:"]) &&
      one(jsondecode(aws_cloudwatch_event_rule.task_failure["provisioner"].event_pattern).detail.taskDefinitionArn).prefix == "${aws_ecs_task_definition.provisioner[0].arn_without_revision}:" &&
      toset(one(jsondecode(aws_cloudwatch_event_rule.task_failure["scan"].event_pattern).detail.containers.exitCode)["anything-but"]) == toset([0, 4]) &&
      toset(one(jsondecode(aws_cloudwatch_event_rule.task_failure["provisioner"].event_pattern).detail.containers.exitCode)["anything-but"]) == toset([0])
    )
    error_message = "Only stopped tasks in the managed cluster and families should match; clean exits and the expected scan lock exit must be excluded."
  }
}
