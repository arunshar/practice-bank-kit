# p082: Kubernetes operations: pods, tokens and Terraform

**Metadata:** kind ml-fundamentals | topic ML system design | roles Infra Eng (fully remote, Kubernetes) | level untagged | round tech screen and phone screen | difficulty medium | reported month Oct 2026 | mentions 1 (single report)

**Source:** a reported Apple interview (Oct 2026)

## Problem

You are interviewing for a remote infrastructure role that centers on Kubernetes. This entry covers the spoken operations questions from two screens.

1. **Pod troubleshooting (tech screen):** The interviewer says only that a pod has a problem. Say where you start and how you work toward the root cause.
2. **Terraform bug hunt (tech screen):** You are given a Terraform configuration that contains an error. Find it, explain what it would do, and fix it.
3. **Rapid Kubernetes questions (phone screen):** About ten short questions cover a wide range of Kubernetes topics. The one reported example asks how you would supply a token to a pod that must call an external service.

The same tech screen also asks for a hand-written consistent hash ring, which is p016. The phone screen opens with an unfinished union-find class that you complete and use to count islands. That task is a variant of p003.

## Examples

**Reported example:** A pod needs a token for an external service. How do you supply it?

The report does not show the pod symptom or the Terraform file. The two inputs below were made up for this bank so that you can practice.

**Constructed input A, a failing pod:** Say what happened, what you would check next, and what you would change.

```text
NAME                   READY   STATUS             RESTARTS      AGE
api-6d9f7c5b8d-x2k4q   0/1     CrashLoopBackOff   6 (70s ago)   14m

State:        Waiting
  Reason:     CrashLoopBackOff
Last State:   Terminated
  Reason:     OOMKilled
  Exit Code:  137
Limits:       memory 256Mi
Requests:     memory 256Mi
```

**Constructed input B, a Terraform file:** Find every defect. There are six.

```hcl
variable "azs" {
  type    = list(string)
  default = ["us-west-2a", "us-west-2b"]
}

variable "partner_token" {
  type    = string
  default = "example-not-a-real-token"
}

resource "aws_vpc" "main" {
  cidr_block = "10.0.0.0/16"
}

resource "aws_subnet" "node" {
  count             = length(var.azs)
  vpc_id            = aws_vpc.main.id
  cidr_block        = "10.0.1.0/24"
  availability_zone = var.azs[0]
}

resource "aws_security_group" "node" {
  name   = "node"
  vpc_id = aws_vpc.main.id

  ingress {
    from_port   = 0
    to_port     = 65535
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_eks_cluster" "main" {
  name     = "main"
  role_arn = aws_iam_role.cluster.arn

  vpc_config {
    subnet_ids         = [aws_subnet.node.id]
    security_group_ids = [aws_security_group.node.id]
  }
}

resource "aws_iam_role" "cluster" {
  name = "main-cluster"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "eks.amazonaws.com" }
    }]
  })
}
```

## Constraints

- The answers are spoken. The report mentions no live cluster.
- The rapid questions move fast and the interviewer gives little feedback.
- The tech screen result is decided on the spot.
- The bank's practice target is 60 to 90 seconds for the pod walk-through and 20 to 30 seconds for each rapid question. The report gives no time limits.

## Variants

- **Tech screen:** It has three parts: the hash ring (p016), the open pod question and the Terraform error.
- **Phone screen:** It has a union-find skeleton used to count islands, with depth-first and breadth-first search banned (p003). About ten rapid Kubernetes questions follow.

## Follow-ups

- The report shows one of the roughly ten rapid questions, which is the token question.
- In the report, the answer "mount the token as a volume" drew a neutral reaction and the interviewer moved on. Be ready to compare several delivery methods and their trade-offs.
- No other follow-up is recorded. The follow-ups in answer.md are this bank's own predictions.
- **Process note:** Passing the phone screen did not guarantee an onsite. In one case the role went on hold a week later for an internal transfer candidate.

## Assumptions

- **Pod symptom:** The report gives none. The answer starts from a general triage order and then covers each common pod state.
- **Terraform file:** The report does not show it. Constructed input B stands in for it and uses AWS, which is this bank's choice. The report names no cloud.
- **Missing rapid questions:** Only one is known. The rapid-fire section in answer.md covers likely topics and does not claim to list the real ones.
- **External service:** The token question does not say whether the service supports identity federation. The answer covers both cases.
- **Cluster access:** The answer assumes read access with kubectl plus logs and metrics.
- **Versions:** The answer assumes a recent Kubernetes release and Terraform 1.11 or later. It says so where a default depends on the version.
