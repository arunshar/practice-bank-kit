# a164: ML platform for training, online inference and batch inference

**Metadata:** kind: ml-system-design | topic: ML system design | roles: Software Engineer (full time) | level: L5 | round: onsite round 2, about 20 minutes of behavioral questions and then 30 minutes of design | reported month: Aug 2026 | mentions: 1

**Source:** a reported Amazon interview (Aug 2026). The trend guide lists the same topic once, with a sample report from Aug 2026 and the keywords training platform and inference serving.

**Context:** The loop had two rounds and was for a returning employee. The candidate called the design part the hardest and expected a rejection. The job description had not mentioned ML experience, and the candidate had none on the resume. A general software engineer can therefore get this question without warning.

## Problem

ML scientists at your company need one shared platform. They use it to train models and then put those models to work. Design that platform.

The candidate reported two prompts. The first asked for ML infrastructure on which scientists train and deploy models. The second asked for the design of online inference and batch inference. The detailed requirements below come from the fuller write-up that accompanied the report.

**Training:**

1. A scientist submits a job. The job names its code, its dependencies, the location of its data, the compute it needs and its hyperparameters.
2. The platform assigns CPU and GPU capacity to the job.
3. The platform retries failed work, answers status queries and keeps the training logs.

**Registry:**

4. A scientist can record a trained model and its metadata in a model registry.
5. A registered model can go to an online endpoint, or a batch job can use it.

**Online inference:**

6. The platform answers prediction requests with low latency and high availability.
7. It supports model versions, canary rollout, rollback, autoscaling and monitoring.

**Batch inference:**

8. The platform scores large offline datasets and writes the predictions to a target store.
9. It supports retries, idempotent output and progress tracking.

**What to present:** Trace the data flow and the control flow from training through registration and deployment to both kinds of inference. Then discuss these five areas:

- The main services and the storage behind them.
- The ways in which online and batch inference differ in structure, performance goals and resource use.
- Versions, rollout, rollback and observability.
- Isolation between tenants, authorization and cost control.
- Growth in traffic, in the number of models and in the number of training jobs.

## Examples

The source shows one sample registry record. It appears in the worked discussion, so the interviewer may not have shown it.

| Field | Value |
|---|---|
| model | fraud_detector |
| version | 42 |
| artifact_uri | s3://models/fraud_detector/42/model.bin |
| artifact_checksum | not shown |
| input_schema_version | 9 |
| training_dataset_version | 2025-02-10 |
| metrics | auc 0.94, precision 0.82 |
| state | approved |

## Constraints

- Training jobs and batch jobs run in the background and must survive faults.
- Online serving needs a stated latency target. The source offers p99 under 100 ms as an example, and it leaves out feature lookups that depend on the network where that is fair.
- A failed retry must not damage registry state or create duplicate batch output.
- Tenants need at least logical isolation. Sensitive workloads may need physical isolation.
- The design part lasts about 30 minutes.
- The source gives no numbers for traffic, model count, job volume or data size.

## Variants

The source shows no variants.

## Follow-ups

- **Reported follow-up:** How would you design online inference, and how would you design batch inference?
- **Other follow-ups:** The source lists none. The source's hints were not available. The answer file adds likely follow-ups and marks them as practice questions.

## Assumptions

1. **Users:** The platform serves 1,000 scientists in 100 internal teams. One team is one tenant.
2. **Training load:** Scientists submit 5,000 jobs per day. Of these, 4,000 use 1 GPU for 2 hours, 900 use 8 GPUs for 4 hours, and 100 use 64 GPUs for 8 hours.
3. **Models online:** 2,000 models have endpoints. The busiest 20 receive 80% of traffic, the next 180 receive 20%, and the other 1,800 receive almost none.
4. **Online traffic:** Traffic averages 20,000 requests per second and peaks at 50,000.
5. **Online target:** Server-side p99 is under 100 ms without the feature lookup. Availability is 99.95% per 30 days for critical endpoints.
6. **Model size:** A typical online model is 500 MB and runs on CPU. Large language models are a follow-up.
7. **Batch load:** A large batch job scores 1 billion records of 1 KB and must finish in 2 hours.
8. **Labels:** The running example is the fraud model in the sample record. Its true labels arrive weeks after the prediction.
9. **Approval:** A person or an automated policy must approve a version before production. Training success alone does not deploy a model.
10. **Batch guarantee:** A partition may be scored more than once, but its result is published once.
11. **Region:** The platform runs in one region across three availability zones. Multi-region is a follow-up.
12. **Trust:** All tenants are internal, but their training code is treated as untrusted.
13. **Build or buy:** The design uses managed storage, queues and container orchestration. It builds the job service, registry, deployment controller and batch planner.
