# m112: answer bank for Linux incident troubleshooting

All terminal output and all numbers below are invented for practice. Replace names such as `HOST`, `SVC`, `PID` and `PORT` with real values.

## How to use this file

Part A is the plan you speak. Part B plays out the five reported scenarios. Part C covers each concept with a short answer, the math, an intuition and the next follow-up. Part D is the rapid-fire drill, and Part E prepares your stories.

---

## Part A: the plan you say aloud

### The first 60 seconds

> "I will first confirm the symptom and its scope. If one host is bad and its peers have room, I will drain it and keep it alive for evidence. Then I will work from the outside in: reachability, host resources, kernel log, service, dependencies, recent changes. I will tell you when I move from diagnosis to mitigation, and then to the durable fix."

Ask at most three questions before the first command. What exactly fails? When did it start? Is it one host or all of them?

The fact "no recent code or traffic change" is a clue. It points to things that build up or expire without a deploy. Examples are a filling disk, a slow leak, a certificate date, a dying drive and a scheduled job.

### The sentence pattern for every step

> "I think **X**. If so, **command** will show **Y**. If it does not, I will check **Z**."

### The ten-command triage

| Order | Command | Question it answers | Bad sign |
|---|---|---|---|
| 1 | `uptime` | Did it reboot, and is it loaded? | Short uptime, or load far above the CPU count |
| 2 | `dmesg -T \| tail -50` | Did the kernel complain? | OOM kill, I/O error, link down |
| 3 | `df -h` and `df -i` | Is a filesystem full? | 100% of blocks or inodes |
| 4 | `top -b -n 1 \| head -20` | Which process uses CPU or memory? | One runaway process, high `wa` or `st` |
| 5 | `vmstat 1 5` | Is the limit CPU, memory or I/O? | High `r`, high `b`, nonzero `si` and `so` |
| 6 | `iostat -xz 1 3` | Is a disk slow? | High `await` with a long queue |
| 7 | `ss -s` | How many sockets exist? | Very many in one state |
| 8 | `ss -tan state established \| wc -l` | How many live connections exist? | Far more than on a peer (the count includes one header line) |
| 9 | `journalctl -u SVC -n 100 --no-pager` | What did the service say? | A repeated error or exit |
| 10 | `tail -F /var/log/SVC/error.log` | Is it failing right now? | The same error for each request |

`netstat -tan | grep ESTAB | wc -l` is the older form of step 8. `ss` reads socket data through netlink and is faster on busy hosts.

The first sample of `vmstat` and `iostat` is an average since boot. Read the later samples.

### Where is the fault?

| Observation | Likely location | Next probe |
|---|---|---|
| All ports fail from several sources | Network path or dead host | Console, `traceroute`, switch and provider events |
| SSH works, the service port refuses | Process or port binding | `systemctl status SVC`, `ss -ltnp` |
| SSH works, the service port times out | Firewall, or a full accept queue | `nft list ruleset`, `ss -ltn`, `tcpdump` |
| The port opens, the health check fails | Application or dependency | Service log, `curl` on localhost |
| Localhost works, outside fails | Proxy, firewall, bind address or load balancer | `ss -ltnp`, `curl` from a peer |
| Only this host has another version or config | Recent change | `sha256sum` against a peer |

---

## Part B: the five reported scenarios, played out

### Scenario 1: orders fail with HTTP 500 at 2 AM

1. **Confirm the symptom:** I read the web tier's error log.

   ```text
   $ tail -F /var/log/web/error.log
   02:03:11 POST /orders 500 db error: could not extend file "base/16401/24690": No space left on device
   ```

   The web process is alive. The database host is out of space, so I move to that host.

2. **Confirm the resource:** I check blocks and inodes together.

   ```text
   db1$ df -h /var/lib/postgresql /var/log ; df -i /var/lib/postgresql
   Filesystem  Size  Used Avail Use% Mounted on
   /dev/sdb1   500G  475G     0 100% /var/lib/postgresql
   /dev/sda2    50G   12G   36G  25% /var/log
   Filesystem    Inodes  IUsed    IFree IUse% Mounted on
   /dev/sdb1   32768000  41200 32726800    1% /var/lib/postgresql
   ```

   Blocks ran out. Inodes are fine. The missing 25G is probably the ext4 root reserve, which is 5% by default.

3. **Find the consumer:** I look for the largest directory on this filesystem only.

   ```text
   db1$ du -xh --max-depth=2 /var/lib/postgresql | sort -h | tail -4
   95G   /var/lib/postgresql/data/base
   376G  /var/lib/postgresql/data/log
   475G  /var/lib/postgresql/data
   475G  /var/lib/postgresql
   ```

   A debug-level server log sits on the data volume. The runaway log is the root cause, and the full disk is how it hurt customers.

4. **Mitigate:** "I am moving to mitigation." I free space in the server log directory only. I compress or move closed log files to another volume first, and I truncate the active one if I must. If I cannot free space safely, I grow the volume. If it sits on LVM, the command is `lvextend -r -L +50G /dev/VG/LV`. I never delete files in `pg_wal`, because the database needs them for crash recovery. As soon as there is room, I lower the log level and reload the database configuration, so that the log does not fill the disk again.
5. **Verify:** I check `df -h`, place a test order, and watch the 500 rate fall to zero.
6. **Check the data:** Some orders failed halfway. I ask the owners to compare payments with stored orders, because a customer may have been charged for an order that was not saved.
7. **Durable fix:** I keep the log level at normal through configuration management, and I put logs on their own volume. I add a size cap to rotation, and I alert on the predicted time until the disk is full.

### Scenario 2: a crash loop after log rotation

1. **Look at the lifecycle:** I check the state, the exit code and the restart count.

   ```text
   $ systemctl show SVC -p ActiveState -p SubState -p NRestarts -p ExecMainStatus
   ActiveState=activating
   SubState=auto-restart
   NRestarts=212
   ExecMainStatus=1
   ```

   Exit status 1 is a normal program error. The kernel did not kill the process.

2. **Read the first failure:** The first one matters more than the latest one.

   ```text
   $ journalctl -u SVC --since '3 hours ago' --no-pager | head
   00:00:02 received SIGHUP, reloading
   00:00:02 fatal: /etc/SVC/SVC.conf: unexpected end of file
   ```

3. **Ask what ran at midnight:** The time suggests a scheduled job.

   ```text
   $ systemctl list-timers --all | grep logrotate
   $ ls -la --time-style=full-iso /etc/SVC/
   -rw-r--r-- root     0 2026-09-14 00:00:02 SVC.conf
   -rw-r--r-- root  1840 2026-06-02 10:41:17 SVC.conf.1
   $ grep -rn SVC /etc/logrotate.conf /etc/logrotate.d/
   /etc/logrotate.d/SVC:1:/etc/SVC/* /var/log/SVC/*.log {
   ```

   The pattern covers the configuration directory, so rotation replaced the configuration with an empty file.

4. **Mitigate:** I stop the loop with `systemctl stop SVC`, and I save the log. I restore the file from configuration management or from the `.1` copy, and I run the daemon's own config check. Then I run `systemctl reset-failed SVC` and start it.
5. **Contain the spread:** Other hosts rotate on the same schedule. I check their configuration and correct the pattern before the next run.
6. **Durable fix:** I narrow the pattern to the log directory and test it with `logrotate -d`. The daemon should validate a new configuration and keep the old one if the check fails. Configuration writers should write a temporary file and then rename it, because a rename inside one filesystem is atomic.

### Scenario 3: high p99 on one host

1. **Compare with a peer:** I run the same local request on both hosts, which removes the network and the load balancer. I pick a request that reads from disk, because a health check may not.

   ```text
   $ for i in $(seq 200); do curl -s -o /dev/null -w '%{time_total}\n' http://127.0.0.1:PORT/READ_PATH; done | sort -n | tail -3
   ```

2. **Classify the wait:** `vmstat 1 5` shows low `us`, high `wa` and several processes in `b`. The processes are waiting for I/O.
3. **Find the device:**

   ```text
   $ iostat -xz 1 3
   Device  r/s  w/s  r_await w_await aqu-sz %util
   sda     120   80    45.0    45.0    9.0  99.0
   ```

   A healthy peer serves the same 200 requests per second at about 1 ms. The load is equal, so the device is slow.

4. **Ask the kernel and the drive:**

   ```text
   $ dmesg -T | grep -iE 'i/o error|medium error|reset'
   blk_update_request: critical medium error, dev sda, sector 193847
   $ sudo smartctl -a /dev/sda | grep -iE 'Reallocated|Pending|Uncorrect'
   Reallocated_Sector_Ct  1288
   Current_Pending_Sector   64
   ```

5. **Mitigate:** I drain the host after I check that its peers have room. I do not run a heavy disk test on a drive that holds the only copy of data.
6. **Durable fix:** I replace the drive or the host and rebuild it from replicas. I add SMART counters and per-host latency outliers to monitoring, and I drain such hosts automatically with a limit on how many can leave at once.

### Scenario 4: a deployment version mismatch

1. **Prove the mismatch:** I ask every host what it is running.

   ```text
   $ for h in web1 web2 web3; do printf '%s ' $h; curl -s http://$h:PORT/version; echo; done
   web1 2.4.1
   web2 2.4.1
   web3 2.3.9
   ```

2. **Separate disk from memory:** The files on disk and the running process can differ.

   ```text
   web3$ readlink -f /srv/SVC/current
   /srv/SVC/releases/2.4.1
   web3$ P=$(systemctl show -p MainPID --value SVC); sudo ls -l /proc/$P/exe; ps -o lstart= -p $P
   /proc/8123/exe -> /srv/SVC/releases/2.3.9/bin/SVC
   Mon Aug 10 09:12:44 2026
   ```

   The link points to the new release. The process started before the deploy and was never restarted.

3. **Ask why the restart did not happen:** I read `journalctl -u SVC` around the deploy time and the deploy tool's log for this host. I also check `systemctl cat SVC` for a hard-coded path, and `ss -ltnp` for an old process that still holds the port.
4. **Mitigate:** I drain web3, restart it and verify `/version`. If the new version itself is bad, I stop the rollout and roll the other hosts back.
5. **Durable fix:** The deploy tool must check the running version after the restart and fail the step if it is wrong. A regular job should compare the wanted and the running version. Releases should be immutable and named by a digest.

### Scenario 5: one dead server in a healthy fleet

1. **Scope and protect:** I confirm that peers are healthy, check their spare capacity, and drain the host. I write down the alert time and the last change time.
2. **Reach it from a jump host:**

   ```text
   $ getent hosts HOST
   $ ping -c 3 HOST
   $ traceroute HOST
   $ nc -vz -w 3 HOST 22
   $ nc -vz -w 3 HOST 443
   $ curl -vk --connect-timeout 5 https://HOST/health
   ```

3. **If nothing answers:** I use the out-of-band console and `ipmitool sel list`, or the provider's status and serial console. I also check recent firewall and security-group changes. I capture the screen before any power cycle.
4. **When I am on the host:** I check for a reboot and for the reason.

   ```text
   $ who -b ; last -x | head ; journalctl --list-boots
   $ journalctl -k -b -1 --no-pager | tail -50
   $ journalctl -p warning --since '2 hours ago' --no-pager | tail -50
   ```

5. **If the host did not reboot:** I run the ten-command triage. Then I inspect the service with `systemctl status SVC`, `journalctl -u SVC`, `ss -ltnp` and `lsof -p PID`.
6. **If the service looks healthy:** I test each dependency from this host, and then I diff this host against a peer.
7. **Recover and verify:** I fix or replace the host. I check it locally, then from outside, and then with a small share of traffic.

---

## Part C: the concept bank

### C1. Choosing the next probe

**One breath:** I run the probe that is cheap, safe and most likely to split the remaining causes. I state what I expect before I see the output, so that every answer removes something.

**Math:** A yes or no probe that splits $n$ equally likely causes in half needs about

$$
\lceil \log_2 n \rceil
$$

steps, so eight causes take three good probes. When each probe can only confirm one cause, order them by the ratio $p_i / c_i$, where $p_i$ is the chance of that cause and $c_i$ is the time to check it. This order gives the lowest expected search time when exactly one cause is true.

**Intuition:** `df -h` takes one second and explains many incidents. A packet capture takes minutes and explains fewer, so it comes later.

**Next follow-up:** *Two probes disagree. What do you do?* I check their scope and time window first. `df` and `du` can disagree and both be correct, because a deleted open file is counted by only one of them.

### C2. Diagnose, mitigate, then fix

**One breath:** Mitigation stops the harm with a small change that I can undo. The durable fix removes the cause or the condition that let it hurt users. I announce each change of phase.

**Math:** With availability target $A$ over a window $W$, the error budget is $(1-A)W$. A 99.9% target over 30 days gives

$$
0.001 \times 30 \times 24 \times 60 = 43.2 \text{ minutes.}
$$

The burn rate is $b = e/(1-A)$, where $e$ is the current error rate. An error rate of 2% burns at $0.02/0.001 = 20$ times the allowed speed. The whole budget is then gone in $30/20 = 1.5$ days.

**Intuition:** Freeing disk space is like bailing out a boat. The log that fills the disk is the hole.

**Next follow-up:** *When would you mitigate before you know the cause?* I do so whenever customers are being hurt and a reversible action is available. Draining, rolling back and failing over all work without a root cause.

### C3. No metrics, or impact is ongoing

**One breath:** Without metrics, I build them from logs, `/proc` and repeated `curl` calls. With ongoing impact, I move mitigation to the front and limit evidence capture to about one minute.

**Commands without metrics:**

```text
$ tail -n 100000 access.log | awk '{c[$9]++} END {for (s in c) print s, c[s]}'   # status counts, common log format
$ curl -s -o /dev/null -w 'dns %{time_namelookup} tcp %{time_connect} tls %{time_appconnect} first %{time_starttransfer} total %{time_total}\n' https://HOST/
$ sar -q ; sar -d ; sar -r        # history, if sysstat was already collecting
```

**One-minute evidence capture:**

```text
$ mkdir -p /var/tmp/inc && cd /var/tmp/inc     # use another volume if this one is full
$ date > t; ps auxww > ps; ss -tanp > ss; df -h > df; free -m > mem; dmesg -T > dmesg
$ journalctl -u SVC --since '1 hour ago' > svc.log
```

**Math:** From $n$ log lines with $k$ errors, the error rate is $\hat p = k/n$ with standard error

$$
\sqrt{\hat p(1-\hat p)/n}.
$$

For $k=20$ and $n=1000$, this is $2\% \pm 0.44\%$. A short sample is enough to confirm a real problem.

**Intuition:** A dashboard is only a picture of numbers that the host already has.

**Next follow-up:** *What evidence is lost on a restart?* The process memory, open file list, socket states, thread stacks and `/proc/PID` are lost. Logs on disk survive. The journal survives a reboot only if it uses persistent storage.

### C4. Scope, drain and spare capacity

**One breath:** I compare the bad host with its peers. One bad host suggests a local cause, and a drain is the best mitigation. I check first that the peers can carry the load.

**Math:** If $N$ equal hosts run at utilization $U$ and I remove $k$, the rest run at

$$
U' = U\,\frac{N}{N-k}.
$$

Ten hosts at 70% go to 77.8% after one drain, which is fine. Four hosts at 80% go to 106.7%, so the drain would cause a wider outage. In a simple M/M/1 queue, response time grows as $1/(1-U)$, so the last few percent are costly.

If one of $N$ hosts fails every request under even balancing, the fleet error rate is $1/N$. With 50 hosts, that is 2%.

**Intuition:** A broken checkout lane should close, unless every other lane is already full.

**Next follow-up:** *Can the broken host receive more than its share of traffic?* Yes. A host that fails quickly has few open requests, so a least-connections balancer prefers it. The error rate can then be far above $1/N$, so health checks must test real work.

### C5. Reachability and the port matrix

**One breath:** I test name, route, port and then health endpoint, from the outside in. A failed ping alone proves little, because ICMP is often blocked.

| Result of `nc -vz -w 3 HOST PORT` | Meaning |
|---|---|
| Succeeds | The kernel completed the TCP handshake. The application may still be stuck. |
| Connection refused | The host, or a firewall that rejects, sent a reset. Usually nothing listens on the port. |
| Times out | Packets are dropped, the host is down, or the accept queue is full. |
| No route to host | Routing failed, ARP got no answer, or a firewall sent an ICMP reject. |

**Math:** With the classic Linux defaults, a client sends the first SYN and up to 6 retries. The waits double from 1 second, so a blocked connection can hang for

$$
1+2+4+8+16+32+64 = 127 \text{ seconds.}
$$

Newer kernels (6.5 and later) send the first few retries at a steady one-second pace, so their total differs. Short client timeouts matter in both cases.

**Intuition:** A refusal is a person who says no. A timeout is an empty house, or a letter that never arrived.

**Next follow-up:** *How do you prove a silent drop?* I run `tcpdump -ni any host CLIENT and port PORT` on the server. If the SYN never arrives, the drop is on the path. If the SYN arrives without a reply, I check the local firewall and the accept queue.

### C6. Load average, CPU and `vmstat`

**One breath:** Linux load counts tasks that are running, waiting for a CPU, or in uninterruptible sleep. A high load with an idle CPU therefore points to storage or a hung network filesystem.

**Math:** The load averages are exponentially damped. For a constant task count $n$ after an idle period, the one-minute average after $t$ seconds is

$$
L(t) = n\,(1 - e^{-t/60}),
$$

so it reaches only 63% of $n$ after one minute. I compare load with the CPU count from `nproc`. A load of 16 on 32 CPUs is light.

| `vmstat` column | Meaning |
|---|---|
| `r` | Tasks that are running or waiting for a CPU |
| `b` | Tasks in uninterruptible sleep |
| `si`, `so` | Memory swapped in and out |
| `us`, `sy` | User and kernel CPU time |
| `wa` | Idle time while I/O was pending |
| `st` | Time the hypervisor gave to other guests |

**Intuition:** Load is the length of the line. It does not say which counter the people are waiting for.

**Next follow-up:** *A process ignores `kill -9`. Why?* It is probably in state `D` and waits inside the kernel. I look at `ps -eo pid,stat,wchan:32,cmd | awk '$2 ~ /D/'` and `sudo cat /proc/PID/stack`. The signal takes effect only after the wait ends.

### C7. Disk full: blocks, inodes and hidden usage

**One breath:** I run `df -h` for blocks and `df -i` for inodes, and then `du -x` for the owner. If `du` finds much less than `df`, I look for deleted files that a process still holds open.

| Symptom | Cause | Command |
|---|---|---|
| `df -h` is at 100% | Large files | `du -xh --max-depth=1 / \| sort -h` |
| New files fail while `df -h` shows space | No inodes, or a quota | `df -i`, `quota` |
| `df` is far above `du` | Deleted open files | `sudo lsof +L1` |
| `df` is above `du` and no such files exist | Files hidden under a mount point | Bind-mount the parent and run `du` there |
| Root can write but the service cannot | ext4 reserved blocks | `tune2fs -l DEV \| grep -i reserved` |

**Math:** With free space $F$ and growth rate $g$, the time left is $t = F/g$. For 40 GiB free and 500 MiB per minute,

$$
t = \frac{40 \times 1024}{500} \approx 82 \text{ minutes.}
$$

An alert on $t$ is better than an alert on 90% used. Ten percent of a large disk can be a week or an hour.

The ext4 default is one inode per 16 KiB. A filesystem of many 1 KiB files, which use a 4 KiB block each, therefore runs out of inodes at about 25% of its blocks.

**Intuition:** Blocks are shelf space, and inodes are catalog cards. A library with no cards cannot take a new book, even with empty shelves.

**Next follow-up:** *You deleted a 200 GB log and `df` did not change. Why?* The writer still holds the file open, so the kernel keeps its blocks. I restart or signal the writer. If I cannot, I truncate through `/proc/PID/fd/N` with `sudo truncate -s 0 /proc/PID/fd/N`.

### C8. A runaway log

**One breath:** A log grows without a limit because of a debug level, an error loop or a broken rotation. I stop the source, free the space, and then add size caps and rate limits.

**Math:** The growth rate is lines per second times bytes per line. At 2,000 lines of 500 bytes,

$$
2000 \times 500 = 1 \text{ MB/s} = 86.4 \text{ GB per day.}
$$

If rotation runs each time a log reaches size $S$ and keeps $k$ old files, the use is at most about $(k+1)S$. The limit is only as good as the schedule, because `logrotate` checks sizes only when it runs.

**Intuition:** Rotation by date limits the age of a log. Rotation by size limits the damage.

**Next follow-up:** *Why use `truncate -s 0` instead of `rm`?* Truncation frees the blocks while the writer keeps the same file. If the writer did not open the file in append mode, it continues at its old offset. The file then looks large again but is sparse. For the system journal, I use `journalctl --vacuum-size=1G`.

### C9. Log rotation and crash loops

**One breath:** Rotation usually renames the log and signals the daemon to open a new one. It fails when the signal is missing, when the pattern matches the wrong file, or when the daemon reloads a half-written configuration.

**Math:** One restart cycle lasts $T = t_{run} + t_{wait}$. By default, systemd waits 100 ms and allows 5 starts in 10 seconds. If the service fails after 0.5 seconds, $T = 0.6$ seconds. The five starts are used by 2.4 seconds, and the sixth, due at 3.0 seconds, is refused. The unit then ends with the result `start-limit-hit`.

If the wait is 5 seconds, then $T = 5.5$ seconds. At most two starts fall in each window, so the loop never stops by itself.

**Intuition:** A crash loop is a service that fails at the same line each time. The first failure tells you more than the two hundredth.

**Exit codes:** A shell or container reports $128 + \text{signal}$ for a killed process.

| Code | Signal | Usual meaning |
|---|---|---|
| 1 | none | The program reported an error |
| 134 | 6, SIGABRT | A failed assertion or an abort |
| 137 | 9, SIGKILL | An OOM kill or a forced stop |
| 139 | 11, SIGSEGV | An invalid memory access |
| 143 | 15, SIGTERM | A normal stop request |

**Next follow-up:** *What is the difference between `tail -f` and `tail -F`?* `tail -f` follows the open file, so it stays on the old log after a rename. `tail -F` follows the name and reopens the new file.

### C10. Out-of-memory kills

**One breath:** The kernel kills a process when it cannot reclaim enough memory. A host OOM means the whole machine ran out. A cgroup OOM means one service or container reached its own limit while the host may have plenty.

**Commands:**

```text
$ dmesg -T | grep -iE 'out of memory|oom-kill|killed process'
$ free -h                                   # read "available", not "free"
$ systemctl show SVC -p Result -p MemoryCurrent -p MemoryMax
$ cat /sys/fs/cgroup/PATH/memory.events     # the oom_kill counter, cgroup v2
$ ps aux --sort=-%mem | head
```

A log line that starts with "Memory cgroup out of memory" names a cgroup limit. A line that starts with "Out of memory" names the host.

**Math:** The kernel scores each process by its share of the allowed memory, plus an adjustment:

$$
\text{score} \approx 1000 \cdot \frac{\text{RSS} + \text{swap} + \text{page tables}}{\text{total allowed}} + \text{oom\_score\_adj}.
$$

The highest score is killed first. A leak of rate $g$ reaches limit $M$ from usage $m$ after $(M-m)/g$. From 5 GiB to an 8 GiB limit at 50 MiB per minute, that takes $3072/50 \approx 61$ minutes.

**Intuition:** The killed process is the largest one, and it may not be the one that leaks.

**Next follow-up:** *Is it right to raise the limit?* It is a fair mitigation if the host has room and the need is real. For a leak, it only delays the next kill. I capture a heap profile, compare the memory curve with a peer, and then fix the leak.

### C11. A slow or failing disk on one host

**One breath:** I compare `iostat -x` with a peer. If the request rate is the same but `await` is much higher, the device is slow. I confirm this with kernel I/O errors and SMART counters.

**Math:** Little's law links the queue length $L$, the arrival rate $\lambda$ and the time in system $W$:

$$
L = \lambda W.
$$

At 200 requests per second and 45 ms, $L = 200 \times 0.045 = 9$. A healthy device at 1 ms gives $L = 0.2$.

One slow host can control the fleet's p99. If it serves a share $s$ of the requests and $s$ is above 1%, and nearly all of them are slow, then its slow requests fill the slowest 1%. Fan-out makes this worse. If each of $k$ backends is slow with probability $q$, the request is slow with probability

$$
1-(1-q)^k.
$$

For $q=0.01$ and $k=100$, that is 63%.

**Intuition:** A weak drive retries a bad sector many times before it gives up. The average still looks fine, and the tail suffers.

**Next follow-up:** *SMART says "PASSED". Is the disk healthy?* Not necessarily. The overall result is a coarse threshold test. Growing counts of pending, reallocated or uncorrectable sectors are a better warning, and kernel medium errors are direct evidence. Also, `%util` near 100% does not prove saturation on an SSD, which serves many requests in parallel.

### C12. A stuck connection pool

**One breath:** Requests wait for a free connection while the CPU is idle. The cause is a slow dependency, a leak of connections, or a long transaction that holds a lock.

**Commands:**

```text
$ ss -tanp state established dst DB_IP | wc -l
$ ss -tan state close-wait | wc -l
$ sudo gdb -p PID -batch -ex 'thread apply all bt'    # pauses the process, so drain it first
db=> select state, wait_event_type, count(*) from pg_stat_activity group by 1, 2;
```

**Math:** Little's law gives the connections in use as $\lambda S$, where $S$ is the hold time. At 200 queries per second and 20 ms, only 4 are busy. If the database slows to 500 ms, the need is 100. A pool of 50 can then serve only

$$
\frac{50}{0.5} = 100 \text{ queries per second,}
$$

so half of the load waits and the queue grows.

**Intuition:** The pool is a small car park. If each car stays 25 times longer, the street outside fills up.

**Next follow-up:** *Should you make the pool larger?* Usually not first. A larger pool sends more work to a database that is already slow. I fix the slow query or the lock, set a limit on the wait for a connection, and shed load. Many sockets in `CLOSE_WAIT` mean that the application never closed them, so the bug is in our code.

### C13. An expired certificate

**One breath:** All new TLS connections fail at one exact moment with no deploy. I read the dates from the live endpoint, because the file on disk can be newer than the one that the process loaded.

**Commands:**

```text
$ openssl s_client -connect HOST:443 -servername HOST </dev/null 2>/dev/null | openssl x509 -noout -dates -subject -ext subjectAltName
$ openssl x509 -checkend 1209600 -noout -in CERT.pem     # nonzero exit if it expires within 14 days
$ timedatectl                                            # a wrong clock looks the same
```

**Math:** A certificate is valid when $t_{notBefore} \le t_{now} \le t_{notAfter}$. The value of $t_{now}$ comes from the client's clock, so one host with a bad clock can fail alone. The 14-day check above is $14 \times 86400 = 1{,}209{,}600$ seconds.

**Intuition:** It is a passport date. Nothing changed today except the date.

**Next follow-up:** *The certificate was renewed, but clients still fail. Why?* The process may still hold the old one in memory and need a reload. The server may also omit the intermediate certificate, or the name may not match. `curl -k` hides all three problems, so I use it only to separate TLS faults from application faults.

### C14. Broken DNS

**One breath:** I resolve the name the way the application does, with `getent hosts NAME`. Then I query the server directly with `dig`. A difference between them points to the local configuration.

**Commands:**

```text
$ getent hosts NAME          # uses nsswitch.conf, /etc/hosts and then DNS
$ dig +short NAME            # asks the DNS server only
$ dig @SERVER_IP NAME        # tests one server
$ cat /etc/resolv.conf ; resolvectl status
```

**Math:** The default resolver timeout is 5 seconds. If the first listed server is dead, each uncached lookup waits 5 seconds and then tries the next one. With the `rotate` option and one dead server out of three, about a third of the lookups are slow. The mean added delay is

$$
\tfrac{1}{3} \times 5 \approx 1.7 \text{ seconds.}
$$

After a record changes, caches that follow the TTL can serve the old value for up to one TTL.

**Intuition:** Latency that jumps by almost exactly 5 seconds is a strong sign of DNS.

**Next follow-up:** *DNS is fixed, but one service still uses the old address. Why?* The process may cache the address itself or keep old connections open. `ss -tnp` shows the address in use. A restart clears it, and a limit on connection lifetime prevents it.

### C15. File descriptor exhaustion

**One breath:** The log says "Too many open files". I compare the open count of the process with its own limit, and then I see what kind of descriptor is growing.

**Commands:**

```text
$ sudo ls /proc/PID/fd | wc -l
$ grep 'open files' /proc/PID/limits
$ sudo lsof -nP -p PID | awk '{print $5}' | sort | uniq -c | sort -n
$ cat /proc/sys/fs/file-nr        # allocated, unused, system maximum
```

**Math:** With limit $M$, current count $m$ and leak rate $r$, the time left is $(M-m)/r$. For 65,536, 41,536 and 20 per minute, that is $24000/20 = 1200$ minutes, or 20 hours.

**Intuition:** Each open file or socket takes a numbered coat hook. Lost coats never free their hooks.

**Next follow-up:** *`ulimit -n` shows a large value, so why does the service fail?* That command shows the limit of my shell. A service gets its limit from `LimitNOFILE` in its unit file. `EMFILE` means that the process limit was reached, and `ENFILE` means that the system limit was reached.

### C16. Sockets, queues and packet capture

**One breath:** `ss -s` gives the totals, `ss -ltn` shows listeners and their queues, and `ss -ti` shows retransmits. I use `tcpdump` when I need proof of what crossed the wire.

**Math:** The side that closes first keeps the socket in `TIME_WAIT` for 60 seconds. The default client port range is 32768 to 60999, which is 28,232 ports. Without port reuse, one client address can open to one server address and port only about

$$
\frac{28232}{60} \approx 470 \text{ connections per second.}
$$

| State | Meaning when there are very many |
|---|---|
| `SYN-SENT` | We call out and get no answer |
| `SYN-RECV` | Handshakes do not finish |
| `CLOSE-WAIT` | Our application does not close its sockets |
| `TIME-WAIT` | We open and close connections too often |

For a listening socket in `ss -ltn`, `Recv-Q` is the current accept queue and `Send-Q` is its maximum. A full queue means that the application accepts too slowly. `nstat -az TcpExtListenOverflows` counts the overflows.

**Intuition:** The accept queue is the waiting room. The kernel lets people in, and the application must call them.

**Next follow-up:** *How do you capture packets safely in production?* I filter by host and port, and I limit the count and length, as in `tcpdump -ni any -s 96 -c 1000 -w /var/tmp/x.pcap host X and port 5432`. A capture can hold customer data, so I keep it short and restrict access.

### C17. Kernel logs, reboots and hardware

**One breath:** I ask first whether the host rebooted. If it did, I read the end of the previous boot's kernel log. A log that stops suddenly suggests a panic, a power loss or a hard reset.

**Commands:**

```text
$ who -b ; last -x | head -20 ; journalctl --list-boots
$ journalctl -k -b -1 --no-pager | tail -50
$ ls /var/crash /sys/fs/pstore
$ sudo ipmitool sel list | tail
$ sudo ethtool eth0 ; ip -s link show eth0
```

**Math:** With a yearly failure rate $a$ per host, a fleet of $N$ hosts expects $Na/365$ failures per day. At 5% per year and 10,000 hosts, that is $10000 \times 0.05/365 \approx 1.4$ per day. At this scale, automatic replacement is a normal need.

**Intuition:** `dmesg` starts empty after each boot. The story of the crash is in the previous boot.

**Next follow-up:** *There is no previous boot in the journal. What now?* The journal may be stored in memory only. I check `/var/log/kern.log` or `/var/log/messages`, remote logs, the hardware event log and the provider's events. The durable fix is persistent journals, remote logging and `kdump`.

### C18. Deployment version mismatch

**One breath:** I compare three versions: the wanted one, the one on disk and the one in memory. The place where they first differ shows which part of the rollout failed.

| Layer | Command |
|---|---|
| Wanted | Deploy manifest or release record |
| On disk | `readlink -f /srv/SVC/current`, `rpm -q PKG`, `rpm -V PKG`, `dpkg -l PKG` |
| In memory | `curl -s localhost:PORT/version`, `sudo sha256sum /proc/PID/exe`, `ps -o lstart= -p PID` |
| Libraries | `sudo grep '\.so' /proc/PID/maps`, where `(deleted)` marks a replaced file |
| Configuration | `systemctl cat SVC`, `sha256sum /etc/SVC/*`, `sudo tr '\0' '\n' < /proc/PID/environ` |
| Container | `docker inspect -f '{{.Image}}' C`, `kubectl get pod P -o jsonpath='{.status.containerStatuses[*].imageID}'` |

The environment of a process can hold secrets, so I do not paste it into a chat or a ticket.

**Math:** During a rolling deploy with a new-version share $f$, two independent calls reach different versions with probability

$$
2f(1-f),
$$

which peaks at 50% when $f = 0.5$. Neighboring versions must therefore work together, in both directions.

**Intuition:** Replacing a file does not change a running program. The process keeps the old file until it restarts.

**Next follow-up:** *All hosts show the same tag, but one acts differently. Why?* A tag can move, so two hosts may have pulled different images under one name. I compare digests. If they match, I compare configuration, environment, feature flags and kernel version.

### C19. Service and container state

**One breath:** I ask whether the process is absent, restarting, stuck or healthy but unreachable. `systemctl`, `journalctl`, `ss -ltnp` and a local `curl` answer this in under a minute.

| Finding | Meaning |
|---|---|
| Unit failed, exit status 1 | Read the log for a configuration, secret or port error |
| `status=203/EXEC` | systemd could not run the binary. The path, permission or format is wrong |
| Killed with signal 9 | Check for an OOM kill |
| Running, port absent | It is still starting, or it bound another port |
| Listening on `127.0.0.1` only | The bind address is wrong for outside traffic |
| Local `curl` hangs | The process is stuck. Take thread stacks |

For containers, I use `docker ps -a`, `docker logs --since 2h C`, `kubectl describe pod P` and `kubectl logs P --previous`. The last one shows the container that died.

**Math:** Kubernetes delays restarts by 10 seconds and doubles the delay up to 300 seconds. The delays are $10, 20, 40, 80, 160, 300$ seconds, so five waits already take 310 seconds. A fixed pod can look broken for up to 5 minutes, unless I delete it to force a new start.

**Intuition:** "Running" means that a process exists. It does not mean that the process works.

**Next follow-up:** *How do liveness and readiness checks differ?* A failed readiness check removes the instance from traffic. A failed liveness check restarts it. A liveness check that calls a shared database can restart the whole fleet when that database slows down.

### C20. Dependencies and peer comparison

**One breath:** I run the same dependency tests from the bad host and from a good one. A failure on both points to the dependency. A failure on one points to that host's path, credentials, certificate or configuration.

**Commands:**

```text
$ getent hosts DEP ; nc -vz -w 3 DEP PORT ; curl -v --max-time 5 https://DEP/health
$ diff <(ssh good 'rpm -qa | sort') <(ssh bad 'rpm -qa | sort')
$ diff <(ssh good 'sudo sysctl -a 2>/dev/null | sort') <(ssh bad 'sudo sysctl -a 2>/dev/null | sort')
```

**Math:** With $r$ retries and an independent failure chance $e$, the final failure chance is $e^{r+1}$. For $e = 2\%$ and one retry, it falls to $0.04\%$. In a full outage, the same policy multiplies the load by $r+1$. Three layers with 2 retries each can send $3^3 = 27$ calls for one request.

**Intuition:** A healthy peer is a control group. Most of the search is a careful list of differences.

**Next follow-up:** *Everything matches, but the host still fails. What is left?* Traffic and hardware are left. The host may get a hot shard, one heavy customer or bad cached data. It may also sit on a bad switch port, so I check `ip -s link` for errors and drops.

### C21. Rollback, escalation, recovery and prevention

**One breath:** I roll back when the start time matches a change and the rollback is safe. I escalate when impact grows, when the owner is another team, or when I have a time box with no progress. I return a host to traffic only after local and outside checks pass.

**Roll back when:** The errors began just after the change, the affected hosts are those that received it, and the old version can read the current data. A schema migration can make a rollback unsafe, and then I use a feature flag or a forward fix.

**Escalate when:** There is a risk of data loss, a security sign, impact on many hosts, or a needed action outside my access. I also escalate after about 15 minutes without a new finding. This number is my own default, and the team's policy wins.

**Checks before the host returns:**

```text
$ systemctl is-active SVC
$ curl -fsS http://127.0.0.1:PORT/health
$ ss -ltnp | grep PORT
$ curl -fsS https://HOST/health      # from another host
```

**Math:** Suppose the old error rate was $p$. A canary that serves $n$ requests with no error would happen by luck with probability $(1-p)^n \approx e^{-pn}$. To be 95% sure that the fault is gone, I need about

$$
n \ge \frac{3}{p},
$$

so an old error rate of 2% needs about 150 clean requests.

**Intuition:** A rollback is an undo button. It is useful only while the old state still fits the data.

**Next follow-up:** *What goes in the review afterwards?* I write a timeline with detection, mitigation and recovery times. I list the trigger, the root cause and the reasons that detection was slow. Each action has an owner and a date. Good actions are alerts on time to full, better health checks, rollout guards, configuration checks and limited automatic replacement.

---

## Part D: rapid fire

1. **What does `df -h` miss?** It misses inode exhaustion, which `df -i` shows. It also does not name the owner of the space.
2. **`df` says 100% but `du` finds little. Why?** A process probably holds a deleted file open. `lsof +L1` finds it.
3. **What is `ENOSPC`?** It is the error "No space left on device". It covers both blocks and inodes.
4. **Load is 60 and the CPU is idle. What is happening?** Tasks are in uninterruptible sleep, most often on a slow disk or a hung NFS mount.
5. **Which number in `free` matters?** The "available" column matters, because page cache can be reclaimed.
6. **What does exit code 137 mean?** The process got signal 9. An OOM kill is the first thing to check.
7. **How do you tell a host OOM from a cgroup OOM?** The kernel line says "Memory cgroup out of memory" for a cgroup limit.
8. **What do refused and timed out tell you?** Refused means that something answered with a reset. Timed out means that nothing answered.
9. **Why is a failed ping weak evidence?** Many networks block ICMP, so I test the TCP port as well.
10. **What does a pile of `CLOSE_WAIT` sockets mean?** The remote side closed, and our application did not.
11. **What does a pile of `TIME_WAIT` sockets mean?** Our side closes many short connections. Connection reuse is the usual fix.
12. **How do you see who owns port 8080?** I run `sudo ss -ltnp 'sport = :8080'`.
13. **How do you read the kernel log of the previous boot?** I run `journalctl -k -b -1`, which needs a persistent journal.
14. **Why prefer `getent hosts` over `dig` first?** It follows the same path as most applications, including `/etc/hosts`.
15. **How do you check a live certificate's dates?** I pipe `openssl s_client` with `-servername` into `openssl x509 -noout -dates`.
16. **How do you find the binary that a process really runs?** I read `/proc/PID/exe`. The text "(deleted)" means that the file was removed or replaced.
17. **Is `%util` at 100% proof of a full SSD?** No. It means that at least one request was active all the time. I check `await` and the queue.
18. **What does high `st` mean?** The hypervisor gives CPU time to other guests, so I move the instance.
19. **What is the risk of `strace -p PID`?** It can slow the process a lot. I drain the host first and use it briefly.
20. **Why not reboot first?** A reboot destroys memory state, sockets and stacks, and the fault may return without an explanation.
21. **When is an early reboot right?** It is right when customers are hurt, the host cannot be drained, and I have saved what I can.
22. **You changed a unit file and nothing happened. Why?** systemd needs `systemctl daemon-reload` and then a restart of the service.
23. **A filesystem became read-only. Why?** ext4 can remount itself read-only after an error. I check `/proc/mounts` and `dmesg`, and I treat the disk as suspect.
24. **What is the best alert for disk space?** The best one is the predicted time until full, with a fixed percentage as a backup.
25. **What can you delete safely on a full database host?** Old rotated server logs are the safest choice. I never delete write-ahead or binary logs by hand.
26. **When do you call an incident over?** I do so when customer signals are normal from outside, the host is stable under load, and the cause cannot return tonight.

---

## Common ways to lose points

- You ask for a dashboard before you name any command.
- You list twenty commands without a reason for each one.
- You restart the service before you save the logs.
- You stop at "the disk is full" and never ask what filled it.
- You give the durable fix while customers still see errors.
- You drain a host without checking the capacity of its peers.
