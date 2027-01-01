# p082 answer bank: Kubernetes operations

The report records only the topics and one rapid question. Everything here beyond that is this bank's own preparation. The kubectl and AWS material was written from general knowledge and was not run on a cluster. Results marked "checked" were run locally with Terraform 1.15.6 and its built-in `terraform_data` resource.

## 1. First steps for a broken pod

**One breath:** I first ask what changed and how many pods are affected. Then I read the pod's status, its events and its previous logs, in that order. The status tells me which stage failed: scheduling, image pull, startup, running or traffic. I restore service first if users are hurt, then I prove the root cause.

**Commands in order:**

```bash
kubectl get pod POD -n NS -o wide          # phase, ready count, restarts, node
kubectl describe pod POD -n NS             # events, last state, exit code, probes
kubectl logs POD -n NS -c CONTAINER --previous   # output of the crashed container
kubectl get events -n NS --sort-by=.lastTimestamp
kubectl rollout history deployment/NAME -n NS    # did a release cause it?
kubectl debug -it POD -n NS --image=busybox --target=CONTAINER
```

**Scope first:** One bad pod suggests a node or a data problem. All pods of one deployment suggest a bad release, config or dependency. Many workloads on one node suggest the node. Many workloads everywhere suggest DNS, the network, admission or the control plane.

| Symptom | Stage | Likely causes | Next check |
|---|---|---|---|
| Pending | Scheduling | Requests too large, taints, affinity, unbound volume | Scheduler message in events |
| ContainerCreating | Node setup | Missing Secret or ConfigMap, volume mount, network plugin | Events, node agent logs |
| ImagePullBackOff | Image pull | Wrong tag, missing registry credential, no route to registry | Exact pull error in events |
| CrashLoopBackOff | Startup | App error, bad config, liveness probe, OOM | Exit code, previous logs |
| Running but 0/1 ready | Readiness | Failing readiness probe, slow start, dependency down | Probe message in events |
| Ready but no traffic | Service | Selector mismatch, wrong target port, network policy | EndpointSlices |
| Evicted | Node pressure | Disk or memory pressure on the node | Node conditions |

**Math:** Think of the pod as a chain of stages that must all succeed.

$$
P(\text{serving}) = \prod_{i=1}^{5} P(\text{stage } i \text{ succeeds} \mid \text{earlier stages succeeded})
$$

A status that shows stage $k$ rules out failures in the stages before it, so you only search stage $k$ onward.

**Intuition:** The status column is a pointer to the failed stage. Reading application logs for a Pending pod wastes time because no container has run.

**Next follow-up:** Users are affected right now. What do you do before you find the root cause?

**Answer:** I save the evidence, which means the describe output, previous logs and events. Then I roll back if the failure lines up with a release, using `kubectl rollout undo`. If one node is bad, I cordon it and let the controller replace the pod elsewhere. Deleting the pod first would erase its logs and hide the cause.

## 2. CrashLoopBackOff and exit codes

**One breath:** CrashLoopBackOff is a waiting state. The container keeps exiting, and the kubelet waits longer before each restart. The cause is in the last exit code and the previous logs.

**Math:** The kubelet usually makes the first restart at once. With the usual defaults, the backoff wait number $n$ after that (counting from 0) is

$$
w_n = \min(10 \cdot 2^n,\ 300) \text{ seconds}
$$

The first five waits are 10, 20, 40, 80 and 160 seconds, which sum to 310 seconds. Later waits stay at 300 seconds. The timer resets after the container runs for 10 minutes without a problem. A process killed by signal $s$ exits with code $128 + s$, so SIGKILL gives $128 + 9 = 137$ and SIGTERM gives $128 + 15 = 143$.

**Intuition:** The backoff protects the node and its dependencies from a fast restart loop. It also means that a fixed dependency can take up to five minutes to show as fixed.

**Next follow-up:** The exit code is 0, but the pod still loops. Why?

**Answer:** The main process finished and the restart policy is Always. This happens when a one-time job runs in a Deployment, or when the start command puts the server in the background. I would use a Job or keep the server in the foreground.

## 3. Constructed input A: OOMKilled

**One breath:** The kernel killed the container because its memory use reached the 256Mi limit. I check whether use grows steadily, which suggests a leak, or jumps at startup, which suggests a limit that is too small.

**Math:** The container is killed when its working memory cannot be reclaimed below the limit.

$$
M_{\text{heap}} + M_{\text{native}} + M_{\text{stacks}} + M_{\text{unreclaimable cache}} > M_{\text{limit}}
$$

If memory grows at rate $r$ from base $M_0$, the time to failure is $t = (M_{\text{limit}} - M_0)/r$. A base of 156Mi and growth of 10Mi per minute reach 256Mi in 10 minutes. Doubling the limit to 512Mi only moves the failure to 35.6 minutes.

**Intuition:** A higher limit fixes a sizing error. It only delays a leak.

**Next follow-up:** Why does CPU over the limit not kill the pod?

**Answer:** CPU can be given out in time slices, so the kernel slows the container down. Memory already in use cannot be taken back that way. With a 100 ms period, a limit of 0.5 CPU allows 50 ms of CPU time per period. Four busy threads spend that in 12.5 ms and then wait 87.5 ms, which shows up as high tail latency.

## 4. Pending pods, requests and quality of service

**One breath:** The scheduler places pods by requests, not by actual use. A pod stays Pending when no node passes every filter, and the event message counts the nodes that failed each filter.

**Math:** Pod $p$ fits node $n$ only if, for each resource $r$,

$$
\text{req}_{p,r} + \sum_{q \in n} \text{req}_{q,r} \le \text{allocatable}_{n,r}
$$

**Intuition:** A node can sit at 20% real CPU use and still be full, because its requests are all promised.

**Quality of service:** A pod is Guaranteed when every container has CPU and memory limits equal to its requests. It is BestEffort when nothing is set. Every other case is Burstable. When a node runs out of memory, the kernel tends to kill BestEffort containers first and Guaranteed ones last.

**Next follow-up:** The cluster has free capacity in total, but the pod is still Pending. Why?

**Answer:** The free space can be split across nodes, so no single node fits the pod. Other causes are an untolerated taint, a strict affinity or spread rule, or a volume that exists only in another zone.

## 5. Probes

**One breath:** A readiness probe controls whether the pod gets traffic. A liveness probe restarts a stuck container. A startup probe holds off the other two until a slow app has started.

**Math:** With period $T$ and failure threshold $F$, detection takes about $F \cdot T$ seconds plus the timeout. The defaults $T = 10$ and $F = 3$ give about 30 seconds. A startup probe with $F = 30$ and $T = 10$ allows up to 300 seconds to start.

**Intuition:** Readiness asks "can you serve now?" and liveness asks "would a restart help?"

**Next follow-up:** Should the liveness probe check the database?

**Answer:** No. A database outage would then restart every pod, and the restarts would add load during the outage. Liveness should test only the process itself. Readiness can include a dependency with care, because a shared dependency can mark all replicas unready at once.

## 6. Running pod, but no traffic

**One breath:** I walk the path from the caller to the process: DNS name, Service, EndpointSlice, target port, network policy and listening address. An empty EndpointSlice means that the selector does not match or that no pod is ready.

**Math:** The selector must be a subset of the pod labels.

$$
\text{endpoints}(S) = \{p : \text{selector}(S) \subseteq \text{labels}(p)\}, \qquad \text{traffic goes only to those that are ready}
$$

**Intuition:** A Service is a stable name for a label query. One typo in a label makes the query return nothing, and no error appears.

**Next follow-up:** The endpoints look right, but connections are refused. What is next?

**Answer:** I check that the target port matches the port the process listens on. Then I check that it listens on 0.0.0.0 and not only on 127.0.0.1. A refused connection usually points to the port or address. A timeout usually points to a network policy, security group or route.

## 7. A pod needs a token for an external service

**One breath:** I first ask whether the service accepts federated identity. If it does, I store no secret. The pod gets a short-lived service account token for that audience and exchanges it for access. If the service only takes a static token, I keep it in a secrets manager, sync or mount it as a file, limit who can read it, and plan rotation.

| Method | Strength | Weakness | Use it when |
|---|---|---|---|
| Workload identity with a projected service account token | No stored secret, short life, one identity per workload | The service must trust the cluster's OIDC issuer | The service or cloud supports federation |
| Secrets manager with a CSI driver or agent | Central audit and rotation, and the value can stay out of etcd | More parts, and startup depends on the manager | Static secrets with strict rules |
| External secrets operator that writes a Kubernetes Secret | Simple for apps, one source of truth | The value also sits in etcd | Many teams need one common pattern |
| Kubernetes Secret as a volume | Built in, file updates without a restart | Base64 is not encryption, and access rules must be tight | A small setup with encryption at rest |
| Kubernetes Secret as an environment variable | Easiest for the app | No update until restart, and it can leak in dumps and child processes | An app that reads only variables |
| Egress proxy that adds the token | The app never sees the token | The proxy is a shared risk and must be highly available | Many pods call the same service |
| Token baked in the image or in Git | None | It leaks to everyone who can pull or clone | Never |

**Projected token example:**

```yaml
spec:
  serviceAccountName: report-sender
  containers:
    - name: app
      image: registry.example/app:1.4.2
      volumeMounts:
        - name: partner-token
          mountPath: /var/run/partner
          readOnly: true
  volumes:
    - name: partner-token
      projected:
        sources:
          - serviceAccountToken:
              path: token
              audience: partner.example
              expirationSeconds: 3600
```

**Math:** The kubelet starts to refresh a projected token at about 80% of its life. A token with $L = 3600$ seconds is refreshed after about $0.8L = 2880$ seconds, which leaves about 720 seconds of margin. If a token leaks at a uniformly random time in its life, its expected remaining life is $L/2$, so a one-hour token is exposed for about 30 minutes on average. For a static token rotated every 90 days, the same average is 45 days.

For rotation without downtime, the old and new tokens must overlap for at least

$$
T_{\text{overlap}} \ge T_{\text{sync}} + T_{\text{propagate}} + T_{\text{reload}} + T_{\text{longest request}}
$$

**Intuition:** The best secret is one that you never store. If you must store one, make it narrow, short-lived and easy to replace.

**Why "mount it as a volume" is only half an answer:** It says how the last step works. It leaves out where the value comes from, who can read it, how it rotates and what happens after a leak.

**Next follow-up:** The Secret was rotated, but the app still sends the old token. Why?

**Answer:** There are four usual causes. An environment variable is fixed when the container starts. A `subPath` mount does not receive updates. A normal volume updates only after the kubelet sync delay. The app may also have read the file once and cached it. I fix it by re-reading the file on a timer or after a 401 response, or by triggering a rolling restart.

**Second follow-up:** Who can read a Kubernetes Secret?

**Answer:** Anyone with get, list or watch on Secrets in that namespace can read it. So can anyone who can create a pod there, because that pod can mount it. Anyone with access to etcd or its backups can read it unless encryption at rest is on.

## 8. Reading a Terraform file for bugs

**One breath:** I read in a fixed order: references, counts and keys, networking, identity, secrets, then state and lifecycle. I say what each defect does, because some fail at validate, some fail at apply, and the worst ones apply cleanly.

| When it shows | Typical defect |
|---|---|
| `terraform validate` | Missing index on a counted resource, undeclared reference, wrong type, dependency cycle |
| `terraform plan` | Unknown `for_each` keys, an unexpected replace or destroy |
| `terraform apply` | Overlapping address ranges, missing permission, quota, name conflict |
| Never fails | Open ingress, secret in state, wildcard permission, no state lock |

**Checked locally:** A counted resource used without an index fails validate with "Missing resource instance key". Two resources that refer to each other fail validate with a "Cycle" error. A `for_each` built from an ID that is not known yet passes validate and then fails plan.

**Answer to constructed input B:**

1. **Missing splat:** `[aws_subnet.node.id]` ignores the `count` on the subnet. Use `aws_subnet.node[*].id`. Validate should catch this one, as it did in the local check above.
2. **Same address range twice:** Both subnets use `10.0.1.0/24`, so the second one conflicts at apply. Use `cidrsubnet(aws_vpc.main.cidr_block, 8, count.index)` or an equivalent map.
3. **Same zone twice:** `var.azs[0]` puts both subnets in one zone. Use `var.azs[count.index]`. EKS needs subnets in at least two zones, so the cluster would also fail.
4. **Open ingress:** Every TCP port accepts traffic from the whole internet. Limit it to the needed ports and source groups. This one applies cleanly.
5. **No egress rule:** The AWS provider removes the default allow-all egress rule from a security group it creates. Any node that relies on this group alone could not pull images or reach the control plane. Add the egress rules you need.
6. **Token in code:** The default value sits in Git, and a value that reaches a resource also lands in state. Remove the default, keep the token in a secrets manager and rotate it, because Git history keeps the old value.

**A further point to mention:** The cluster role has a trust policy but no permissions policy attached. The excerpt also shows no remote backend and no provider version pin. Ask whether they live in another file before you call them bugs.

**Math:** `cidrsubnet("10.0.0.0/16", 8, i)` returns a /24 because $16 + 8 = 24$. The /16 holds $2^{8} = 256$ such blocks, and each block has $2^{32-24} = 256$ addresses. Two blocks of the same size overlap only when they are the same block, so distinct $i$ values are safe.

**Intuition:** Terraform compares three things: the code, the state and the real infrastructure. Most bugs are a wrong link inside the code, or a disagreement between two of the three.

**Next follow-up:** Why prefer `for_each` over `count` for a list of names?

**Answer:** `count` ties each resource to its position. Removing the first item shifts every later item. A local check for this bank used a list of three names (maps, photos and music) and removed the first one. The `count` version planned two replacements and one destroy. The `for_each` version planned one destroy. For $n$ distinct items, removing item $k$ (counting from 0) touches $n - k$ resources under `count` and 1 under `for_each`. That check used an argument that forces replacement. An argument that can change in place would give updates and one destroy.

## 9. Terraform state, locking and drift

**One breath:** State maps each resource in code to a real object. I keep it in a remote backend with encryption, versioning, tight access and a lock, so that two applies cannot run together.

**Math:** Without a lock, two applies read version $v$ and each writes its own $v + 1$. The last write wins, so the first writer's changes are lost from state while the real objects remain.

**Intuition:** State is the only record that Terraform owns an object. A lost entry makes Terraform try to create the object again.

**Next follow-up:** Does `sensitive = true` keep a secret out of state?

**Answer:** No. It only hides the value in the command output, and state still holds it. Newer versions add ephemeral values (from 1.10) and write-only arguments (from 1.11) that are not saved in state, when the provider supports them. The cleaner option is to let the pod fetch the secret, so Terraform manages only the access rule.

**Second follow-up:** Someone changed a resource by hand. What do you do?

**Answer:** I run a plan to see the drift and find out why the change was made. If it was a needed fix, I put it in code until the plan is empty. If it was a mistake, I apply to restore the declared version. For an object made outside Terraform, I use an `import` block. For a rename, I use a `moved` block so that nothing is destroyed.

## 10. Rollouts, autoscaling and disruption

**One breath:** A Deployment replaces pods in steps bounded by surge and unavailable limits. The horizontal autoscaler changes the replica count from a metric. A disruption budget limits planned evictions, such as a node drain.

**Math:**

$$
\text{desired} = \left\lceil \text{current} \cdot \frac{\text{metric now}}{\text{metric target}} \right\rceil
$$

With 4 pods at 90% CPU and a 60% target, the result is $\lceil 4 \cdot 90/60 \rceil = 6$. CPU use here is a share of the request, so a missing CPU request breaks the calculation. For 10 replicas and the default 25% limits, surge rounds up to 3 and unavailable rounds down to 2. The rollout therefore keeps at least 8 pods available and at most 13 in total.

**Intuition:** Readiness is the brake for a rollout. Without a real readiness probe, a broken release can replace every healthy pod.

**Next follow-up:** Does a disruption budget protect against a node crash?

**Answer:** No. It limits voluntary evictions only. For crashes I spread replicas across nodes and zones and keep spare capacity. A budget that allows zero disruptions also blocks node drains, which stalls upgrades.

## Rapid-fire section

1. **What is the difference between a pod and a container?** A pod is the smallest unit that Kubernetes schedules. Its containers share a network address and can share volumes.
2. **What does the control plane contain?** It has the API server, etcd, the scheduler and the controller manager. Cloud clusters often add a cloud controller manager.
3. **What does the kubelet do?** It runs on each node, starts the containers of assigned pods, runs probes and reports status.
4. **How many etcd members can fail?** A cluster of $n$ needs $\lfloor n/2 \rfloor + 1$ members for a quorum. Three members survive one failure, and five survive two.
5. **When do you use a StatefulSet?** Use it when each replica needs a stable name, its own volume and ordered rollout. Databases are the common case.
6. **When do you use a DaemonSet?** Use it for one pod on each matching node, such as a log collector.
7. **How do Service types differ?** ClusterIP is internal. NodePort opens a port on every node. LoadBalancer asks the cloud for an external address.
8. **What is a headless Service?** It has no virtual address, and DNS returns the pod addresses directly.
9. **How do taints and affinity differ?** A taint keeps pods away unless they tolerate it. Affinity draws pods toward chosen nodes. A toleration alone does not attract a pod.
10. **What happens when a pod is deleted?** It is marked as terminating and is removed from endpoints while the stop hook and SIGTERM run. SIGKILL follows after the grace period, which is 30 seconds by default.
11. **Why do requests fail during a rollout?** Endpoint removal and SIGTERM happen in parallel, so traffic can reach a closing pod. A short stop hook and connection draining fix this.
12. **What does an init container do?** It must finish before the app containers start. Use it for setup such as waiting for a schema.
13. **Is a Kubernetes Secret encrypted?** It is base64 encoded, which is not encryption. Turn on encryption at rest and restrict access.
14. **How do Role and ClusterRole differ?** A Role grants access inside one namespace. A ClusterRole can cover the whole cluster or cluster-level objects.
15. **What does a network policy do by default?** With no policy, all pod traffic is allowed. Once a policy selects a pod for a direction, only listed traffic passes. The network plugin must support policies.
16. **A node goes NotReady. What happens to its pods?** The control plane notices after roughly 40 to 50 seconds, depending on the version. Pods are then evicted after a default toleration of 300 seconds.
17. **How do you debug an image with no shell?** Attach an ephemeral container with `kubectl debug` and target the app container.
18. **What is the difference between apply and create?** `create` fails if the object exists. `apply` merges your declared fields into the live object.
19. **A namespace is stuck in Terminating. Why?** Some object still has a finalizer, and its controller is not clearing it. Find that object before you remove a finalizer by hand.
20. **How do you give a pod cloud access without a key?** Bind its service account to a cloud role through workload identity. Limit the trust rule to that exact namespace and service account.
21. **Why avoid the `latest` image tag?** Two nodes can run different code under the same tag, and a rollback has no fixed target. Pin a version or a digest.
22. **What does `terraform plan -out` give you?** It saves the plan, so apply runs exactly what was reviewed.

## Delivery plan

- **Pod question:** Name the scope check, the three commands and the five stages in the first 30 seconds. Then ask which symptom the interviewer wants to follow.
- **Token question:** Give the federated answer first, then the static-token fallback, then rotation. This covers more than one method before the interviewer moves on.
- **Terraform question:** Say the reading order out loud. After the first bug, keep looking and separate errors that fail from errors that apply cleanly.
- **Neutral reactions:** The report describes little feedback. Finish the answer in two or three sentences, name one trade-off and stop.
