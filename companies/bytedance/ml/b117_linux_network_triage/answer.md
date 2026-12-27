# b117 answer bank: Spoken Linux and networking troubleshooting round

Each concept has four parts: a one-breath answer to say first, the math, an intuition, and the next follow-up with its answer. Commands assume Linux with sudo.

## 0. The method to use for every triage prompt

**One-breath answer:** I first check scope and impact on the dashboards, and I ask what changed. I reproduce the problem, split the path in half, and test one hypothesis at a time. I restore service first, then fix the root cause and add an alert.

**The math:** A path with $n$ components needs about $\lceil \log_2 n \rceil$ checks when each check rules out half of it. A path with 8 hops needs 3 checks, while a walk from one end can need 8.

**Intuition:** A command is useful only when its result can change your mind. Say "if this is a DNS fault, then a request to the IP address will work", and then run the command.

**Next follow-up:** When do you roll back before you know the cause?

**Answer:** I roll back when the start time matches a deploy or a config change and the rollback is safe. I keep logs, a thread dump and graphs first, because a restart destroys evidence. A database migration can make a rollback unsafe, so I check that before I act.

## 1. Full disk

### 1.1 First commands and finding large files

**One-breath answer:** I run `df -h` to find the full filesystem and `df -i` to rule out inode exhaustion. I then run `du` on that one filesystem to find the large directory. If `du` adds up to much less than `df`, I run `lsof +L1` to look for deleted files that are still open.

```bash
df -hT                                   # which filesystem is full, and its type
df -i                                    # are the inodes used up?
sudo du -xh --max-depth=1 / | sort -h    # -x stays on one filesystem
sudo find /var -xdev -type f -size +500M -printf '%s %p\n' | sort -n
sudo lsof -nP +L1                        # open files with link count below 1
sudo fuser -vm /var                      # processes that use this filesystem
```

The short order to say aloud is `df -h`, `du -sh /*`, `lsof +L1`, `fuser`, and then one process at a time. I prefer `du -x`, because `du -sh /*` also counts other mounted filesystems. `fuser` lists the processes that use the filesystem, and `ls -l /proc/PID/fd` then shows which files each one holds open.

**The math:** The time left before the disk fills is the free space divided by the growth rate.

$$t_{\text{full}} = \frac{F}{r}$$

With 8 GB free and growth of 2 GB per hour, 4 hours remain. This number decides whether to clean up now or to page someone.

**Intuition:** `df` asks the filesystem how many blocks are allocated. `du` walks the directory tree and adds up the files that have names. The two tools measure different things, so the gap between them is evidence.

**Next follow-up:** What do you delete first?

**Answer:** I start with data that can be rebuilt. Examples are old rotated logs, package caches (`apt clean`), old journal files (`journalctl --vacuum-size=500M`) and unused images (`docker image prune`). I do not delete an active log file, because the process keeps it open and the space does not come back. I never remove database files such as write-ahead logs by hand.

### 1.2 The disk is full, but no large file is visible

**One-breath answer:** The most likely cause is a deleted file that a process still holds open. The name is gone, so `du` cannot see it, but the blocks stay allocated until the last file descriptor closes. `sudo lsof +L1` shows the process, the descriptor and the size.

**The math:** A file's blocks are freed only when both counts reach zero.

$$\text{freed} \iff n_{\text{links}} = 0 \;\wedge\; n_{\text{open}} = 0$$

The hidden space is approximately $\text{used}_{\text{df}} - \text{total}_{\text{du}}$. In the practice example, 100 GB used and 38 GB visible leave about 62 GB to explain.

**Intuition:** A filename is only a label that points to an inode. Deleting the name does not remove the data while someone is still using it.

**Other causes to list:**

| Cause | Evidence | Fix |
|---|---|---|
| Inodes are used up by many tiny files | `df -i` shows 100% | Delete the small files, and fix the program that makes them |
| Files are hidden under a mount point | `sudo mount --bind / /mnt/root` and then `du` on `/mnt/root` shows them | Remove them through the bind mount |
| `du` could not read some directories | `du` without sudo prints permission errors | Run it again with sudo |
| ext4 keeps reserved blocks for root (5% by default) | `tune2fs -l DEVICE` lists the reserved block count | Lower it with `tune2fs -m 1` on a data disk |
| Many medium files add up | `du` by directory, or container layers under `/var/lib/docker` | Prune, and add log rotation limits |
| Snapshots hold old blocks (LVM, Btrfs, ZFS) | The snapshot list of that tool | Remove old snapshots |

**Next follow-up:** You cannot restart the process. How do you free the space?

**Answer:** I read the PID and descriptor number from `lsof`, and then I truncate the file through `/proc`:

```bash
sudo sh -c ': > /proc/1234/fd/5'
```

The size drops to zero and the blocks return. This destroys the content, so I copy the file first if the log matters. If the process did not open the file in append mode, its next write lands at the old offset. The file then looks large again, but it is sparse and uses few blocks. A cleaner option is to ask the process to reopen its logs, if it supports a signal for that.

**One more follow-up:** How do you stop this from happening again?

**Answer:** I set up `logrotate` with a `postrotate` step that tells the process to reopen its log. `copytruncate` is the fallback for programs that cannot reopen, and it can lose a few lines. I also alert on the predicted time to full, because a fixed 90% threshold is late for a fast leak.

### 1.3 The 90-second spoken version

> I would confirm which filesystem is full with `df -h`, and I would check `df -i` in the same minute, because full inodes give the same error. Then I would run `du` with the `-x` flag on that filesystem and follow the largest directory down. If `du` finds the space, it is usually logs, caches or container data, so I clean what can be rebuilt and fix rotation. If `du` shows much less than `df`, I suspect a deleted file that is still open. `lsof +L1` gives me the process and the size. I restart that process or make it reopen its log, and if I cannot, I truncate the descriptor through `/proc`. Finally I add log rotation and an alert on the growth rate.

## 2. Slow backend

### 2.1 Where to look first

**One-breath answer:** I open the service dashboard and look at rate, errors and duration, split by endpoint and by host. That tells me whether traffic rose, whether errors rose, and whether one host or all hosts are slow. Then I open one slow trace to see which span takes the time.

**The math:** RED covers a service: rate, errors and duration. USE covers a resource: utilization, saturation and errors. Little's law connects them, where $L$ is the number of requests in progress, $\lambda$ is the arrival rate and $W$ is the mean time in the system.

$$L = \lambda W$$

At 200 requests per second and 0.05 s each, 10 requests are in progress. If latency rises to 0.5 s, 100 requests are in progress, and a pool of 50 workers is full.

**Intuition:** RED says that users are hurting, and USE says which resource is the reason.

**Next follow-up:** The median is normal and p99 is ten times higher. What does that tell you?

**Answer:** Most requests are fine, so a full outage of a shared resource is unlikely. I look for something that hits a few requests: garbage collection pauses, lock waits, one bad host, cache misses, a large customer, or retransmissions. Fan-out makes the tail more visible. If one page calls 100 backends and each is slow 1% of the time, then

$$1 - 0.99^{100} \approx 0.634$$

About 63% of pages see at least one slow call.

### 2.2 Moving through the layers

**One-breath answer:** I go from the user inward: client and network, load balancer, application server, downstream services, then database and cache. At each layer I compare the time that the caller sees with the time that the callee reports. If the callee also reports a long time, I move one layer inward. If only the caller sees it, the delay sits between them, in the network or in a queue.

**The math:** The end-to-end time of a sequential request is a sum, so one large term stands out.

$$T = T_{\text{DNS}} + T_{\text{TCP}} + T_{\text{TLS}} + T_{\text{queue}} + T_{\text{app}} + T_{\text{downstream}} + T_{\text{transfer}}$$

`curl` prints most of these terms as running totals from the start of the request:

```bash
curl -s -o /dev/null -w 'dns %{time_namelookup} tcp %{time_connect} tls %{time_appconnect} first %{time_starttransfer} total %{time_total}\n' "$URL"
```

**Intuition:** If the load balancer measures 900 ms and the application logs 40 ms, the time was spent waiting before the application started its timer.

| Layer | Question | Evidence | Example of a cause |
|---|---|---|---|
| Network | Is there loss or added round-trip time? | `ss -ti`, `mtr`, `nstat` retransmit counters | A bad link causes retransmissions |
| Load balancer | Is traffic uneven, or are hosts out of rotation? | Per-host rate and health checks | Two of six hosts carry all traffic |
| Application | Is it busy, waiting or paused? | `top -H`, thread dumps, GC logs, pool gauges | The worker pool is full |
| Downstream | Which call is slow, and is it retried? | Trace spans and client-side timings | A timeout of 30 s holds every worker |
| Database and cache | Did a query plan or the hit rate change? | Slow query log, `EXPLAIN`, lock waits, hit rate | A missing index causes a full scan |
| Infrastructure | Is the host or its neighbor the limit? | `vmstat 1`, `iostat -xz 1`, CPU steal, cgroup throttling | The container reached its CPU quota |

**Shorter order:** If the interviewer wants a brief version, I name monitoring, application metrics, downstream timings, database and cache statistics, and then infrastructure. I give one example from the table for each.

**Next follow-up:** All hosts became slow at the same minute. What does that suggest?

**Answer:** A shared cause is most likely, such as the database, a common dependency, DNS, a config push or a traffic spike. I compare the start time with the deploy log first. If only one host were slow, I would drain it, keep it for study, and compare it with a healthy one.

### 2.3 CPU

**One-breath answer:** I use `top`, `mpstat -P ALL 1` and `pidstat 1` to see whether the time is user, system, I/O wait or steal. Then I profile the hot process with `perf top` or a language profiler. I also check `cpu.stat` in the cgroup, because a throttled container is slow while the host looks idle.

**The math:** For a simple single-server queue with random arrivals (M/M/1), service time $S$ and utilization $\rho$, the mean response time is

$$W = \frac{S}{1 - \rho}$$

With $S = 10$ ms, the result is 20 ms at 50%, 50 ms at 80%, 100 ms at 90% and 200 ms at 95%.

**Intuition:** A queue grows sharply when the server has little idle time left to absorb a burst.

**Next follow-up:** Load average is 40 on 8 cores, but CPU use is low. Why?

**Answer:** Linux load average counts tasks that run or wait for a CPU, and also tasks in uninterruptible sleep (state D). These tasks usually wait for disk or network storage. I list them with `ps -eo state,pid,wchan:32,cmd | awk '$1 ~ /^D/'` and then check `iostat -xz 1`.

### 2.4 Memory pressure

**One-breath answer:** I read the `available` column of `free -m`, because free memory alone is normally low on Linux. I look for swap traffic in `vmstat 1`, stall time in `/proc/pressure/memory`, and kills in `dmesg -T | grep -i oom`.

**The math:** Mean access time with a page-fault fraction $p$ is

$$T = (1 - p)\,T_{\text{RAM}} + p\,T_{\text{disk}}$$

With 100 ns for memory and 100 µs for an SSD read, a fault rate of only 1% gives about 1.1 µs, which is 11 times slower.

**Intuition:** The page cache borrows idle memory and gives it back on demand. The trouble starts when the kernel must evict pages that are still in use.

**Next follow-up:** A container was killed, but the host had plenty of free memory. Why?

**Answer:** The container reached its own cgroup memory limit, so the kernel killed a process inside that cgroup. Exit code 137 means signal 9, because $128 + 9 = 137$. I check `docker inspect` for `OOMKilled`, then decide whether the limit is too low or the program leaks.

### 2.5 Garbage collection

**One-breath answer:** Garbage collection adds pauses or uses CPU, so it mostly shows up in p99. I line up GC log times with the latency spikes. Then I check allocation rate, heap size after a full collection, and pause length.

**The math:** The share of time lost to pauses is pause length times frequency. A 200 ms pause every 4 s costs $0.2 / 4 = 5\%$ of the time. At any moment, a new request has about a 5% chance of arriving during a pause.

**Intuition:** A heap that returns to the same low level after each collection is healthy. A floor that keeps rising suggests a leak.

**Next follow-up:** Would a larger heap fix it?

**Answer:** It makes collections rarer, but some collectors then pause longer, and a leak only takes longer to fail. I prefer to reduce allocation in the hot path first. After that, I would test a low-pause collector and compare p99 under the same load.

### 2.6 Lock contention

**One-breath answer:** The sign is low CPU with high latency and many blocked threads. I take three thread dumps a few seconds apart and look for many threads that wait on the same lock. Then I look at what the holder is doing.

**The math:** Amdahl's law limits the speedup on $n$ workers when a fraction $s$ of the work is serial.

$$\text{speedup}(n) = \frac{1}{s + \frac{1 - s}{n}} \le \frac{1}{s}$$

If 10% of the work holds one lock, the speedup can never exceed 10.

**Intuition:** More workers do not help when they all wait for one key. They only make the line longer.

**Next follow-up:** How do you fix it?

**Answer:** I shorten the critical section and move network and disk calls out of it. Then I split the lock by key or use a read-write lock when reads dominate. For database locks, I shorten the transaction and update rows in one fixed order to avoid deadlocks.

### 2.7 A slow dependency

**One-breath answer:** The trace shows that most of the time is inside one outgoing call. I protect the service first with a short timeout, a circuit breaker and a fallback. Then I work with the owner of the dependency on the cause.

**The math:** Retries multiply across layers. With $a$ attempts at each of $k$ layers, the lowest service can receive $a^k$ calls for one user request. Three attempts at three layers give $3^3 = 27$ calls.

**Intuition:** A dependency that fails quickly costs little. A dependency that answers slowly holds your workers until the pool is empty.

**Next follow-up:** How do you choose the timeout and the retry policy?

**Answer:** I set the timeout a little above the dependency's normal p99 and below the caller's remaining deadline. I retry only idempotent calls, at one layer only, with exponential backoff and random jitter. I also cap retries at a small share of traffic, such as 10%.

### 2.8 Database and cache

**One-breath answer:** I check the slow query log, active sessions, lock waits, connection pool use and replication lag. I run `EXPLAIN` on the worst query to see whether it scans the table. For the cache, I check hit rate, evictions and hot keys.

**The math:** With cache hit rate $h$ and request rate $R$, the database receives $(1 - h)R$. A drop in hit rate from 99% to 95% raises that load from $0.01R$ to $0.05R$, which is five times more.

**Intuition:** A small change in a high hit rate is a large change in database load.

**Next follow-up:** The connection pool is exhausted. Do you make it larger?

**Answer:** Usually not first. Little's law says that the connections in use equal query rate times query time, so a slow query fills any pool. I find the slow query or the leaked connection. A larger pool can push more work onto a database that is already overloaded.

### 2.9 DNS as a cause of slowness

**One-breath answer:** A slow or lossy resolver adds delay before any connection starts. The sign is a large `time_namelookup` in `curl`, often close to a whole number of seconds. I compare the configured resolver with another one by using `dig` and its query time.

**The math:** The glibc resolver waits 5 s by default before it retries. If a fraction $q$ of lookups lose their first query, the mean added delay is about $5q$ seconds. A 1% loss adds only 50 ms to the mean, but it adds 5 s to about 1% of lookups.

**Intuition:** Steps of exactly 5 s point to a timeout. Real work rarely takes such a regular time.

**Next follow-up:** Why can DNS be slow only inside Kubernetes?

**Answer:** Pods normally use `ndots:5`, so a name with fewer than five dots is first tried with each search suffix. One external name can then cause several failed queries. I add a trailing dot to the name, lower `ndots`, or run a DNS cache on each node.

## 3. The browser cannot reach the backend

### 3.1 The full list of failure points

**One-breath answer:** I ask for the exact browser error first, because it usually names the layer. Then I follow the request in order: browser, DNS, routing and firewall, TCP, TLS, CDN or load balancer, application, and its dependencies.

| Step | What can fail | Test | Typical sign |
|---|---|---|---|
| Browser | CORS, mixed content, an extension, a proxy, a stale service worker | Developer tools, a private window, `curl` | `curl` works and the browser fails |
| DNS | Wrong record, expired domain, broken resolver, stale cache | `dig`, `getent hosts` | The name is not resolved |
| Route and firewall | Security group, firewall rule, missing route, broken IPv6 path | `ip route get`, `mtr`, `curl -4` and `curl -6` | The connection times out |
| TCP | Nothing listens, a full accept queue, a wrong port | `nc -vz HOST 443`, `ss -ltnp` | The connection is refused |
| TLS | Expired certificate, wrong name, missing intermediate, no shared version | `openssl s_client -connect HOST:443 -servername HOST` | A certificate error |
| CDN or load balancer | No healthy target, a wrong health check, a wrong host rule | Target health page and access log | 502, 503 or 504 |
| Service | It crashed, it binds only to 127.0.0.1, or it is overloaded | `systemctl status`, `journalctl -u NAME`, local `curl` | It works locally and fails remotely |
| Dependency | The database or the auth service is down | Application logs and traces | 500 |

**The math:** Components in series multiply their availability.

$$A = \prod_{i=1}^{n} A_i$$

Six components at 99.9% each give $0.999^6 \approx 99.4\%$. This is why a long path needs redundancy at each step.

**Intuition:** "Refused" means that a machine answered and said no. "Timed out" means that nobody answered, so a firewall drop or a routing fault is more likely.

**Next follow-up:** `curl` works from your laptop, but the browser fails. Why?

**Answer:** The network path and the server work, so I look at browser rules. A missing CORS header, an HTTP call from an HTTPS page, a proxy, an extension or a cached HSTS rule can cause this. The console message normally names the rule.

### 3.2 DNS lookup path, proof and repair

**One-breath answer:** The browser and the operating system check their caches and the hosts file. Then the stub resolver asks a recursive resolver. The recursive resolver asks a root server, then the TLD server, then the authoritative server, and it caches the answer for the TTL.

**How to prove it:**

```bash
getent hosts api.example.com        # the answer that most programs on this host get
dig api.example.com                 # the configured resolver
dig @1.1.1.1 api.example.com        # a different resolver
dig +trace api.example.com          # the path from the root down
curl --resolve "$HOST:443:203.0.113.10" "$URL"   # HOST is the API name, URL is its health check
```

The last command skips DNS but keeps the right name for TLS and HTTP. If it works while the normal `curl` fails, DNS is the cause.

| Result | Meaning | Repair |
|---|---|---|
| NXDOMAIN | The name does not exist | Add the record, or renew the domain |
| SERVFAIL | The resolver could not get a valid answer | Check DNSSEC, delegation and authoritative servers |
| Timeout | The resolver cannot be reached | Fix the resolver address or port 53 for UDP and TCP |
| Wrong address | The record or a cache is stale | Correct the record, and flush caches or wait for the TTL |
| `dig` works and `getent` fails | The local setup differs | Check `/etc/hosts`, `/etc/nsswitch.conf` and `resolvectl status` |

**The math:** After a record changes, a resolver that obeys the TTL can serve the old answer for up to TTL seconds. If queries hit a cache steadily, about $1 - t/\text{TTL}$ of the caches are still stale $t$ seconds after the change. With a TTL of 3600 s, about half are stale after 30 minutes.

**Intuition:** DNS changes do not spread outward. Old copies simply expire at different times.

**Next follow-up:** How do you plan a safe DNS migration?

**Answer:** I lower the TTL to 60 s at least one old TTL before the change. I run the old and new servers together, switch the record, and watch traffic drain from the old one. I raise the TTL again after the old server gets no traffic.

### 3.3 TLS handshake

**One-breath answer:** The client sends supported versions, ciphers and the server name. The server returns its key share and its certificate chain. The client checks the chain, the name and the dates, and both sides derive the same session keys. TLS 1.3 needs one round trip before application data, and a full TLS 1.2 handshake needs two.

**The math:** In a Diffie-Hellman exchange, each side sends $g^a$ or $g^b$, and both compute the same secret.

$$(g^b)^a = (g^a)^b = g^{ab} \bmod p$$

For a round-trip time of 80 ms, a new TCP connection with TLS 1.3 needs 2 round trips, or 160 ms, before the request is sent. TLS 1.2 needs 3, or 240 ms.

**Intuition:** The certificate proves who the server is. The key exchange creates the secret, and fast symmetric encryption then protects the data.

**Next follow-up:** A site works in a browser but fails in `curl` with an unknown issuer. Why?

**Answer:** The server probably does not send the intermediate certificate. Many browsers can find it or have it cached, but `curl` normally cannot. The repair is to install the full chain on the server.

### 3.4 Load balancer and health checks

**One-breath answer:** A layer 4 balancer forwards connections by address and port. A layer 7 balancer ends the HTTP connection and can route by host or path. When clients get 502 or 503, I check target health, the health check path, the port and the timeouts.

**The math:** With $N$ hosts at utilization $\rho$, losing $f$ of them raises the load on the rest to

$$\rho' = \rho \cdot \frac{N}{N - f}$$

Six hosts at 70% that lose two go to $0.7 \times 6/4 = 105\%$, so the failure can spread to the rest.

**Intuition:** A health check should answer one question: can this host serve traffic now? A check that also tests the shared database removes every host at once when the database slows down.

**Next follow-up:** Rare 502 errors appear with no crash. What is a common cause?

**Answer:** The application closes idle keep-alive connections earlier than the balancer does. The balancer then sends a request on a connection that is being closed. I set the application's keep-alive timeout longer than the balancer's idle timeout.

## 4. Networking basics

### 4.1 HTTP response codes

**One-breath answer:** 1xx is informational, 2xx is success, 3xx redirects, 4xx means that the request is at fault, and 5xx means that the server side failed.

| Code | Meaning | What to say about it |
|---|---|---|
| 200 | OK | The request succeeded |
| 301 | Moved permanently | Browsers can cache it, so a wrong one is hard to undo |
| 302 | Found, a temporary redirect | A client may change POST to GET here, while 307 and 308 keep the method |
| 304 | Not modified | The client's cached copy is still valid |
| 400 | Bad request | The syntax or a field is invalid |
| 401 | Not authenticated | The credentials are missing or invalid |
| 403 | Forbidden | The server understood the request and refuses it |
| 404 | Not found | The path or the resource does not exist |
| 429 | Too many requests | Slow down, and obey `Retry-After` if it is present |
| 500 | Internal server error | The application hit an unhandled error |
| 502 | Bad gateway | A proxy got an invalid reply or no usable connection |
| 503 | Service unavailable | The service is overloaded, in maintenance or has no healthy target |
| 504 | Gateway timeout | A proxy waited too long for the upstream |

**The math:** The error budget of a 99.9% target over 30 days is $0.001 \times 30 \times 1440 = 43.2$ minutes. A 5% error rate uses the budget $0.05 / 0.001 = 50$ times faster than allowed.

**Intuition:** 502 and 504 are written by a proxy that sits in front of the application. The application log can therefore show nothing at all.

**Next follow-up:** The client gets a 504, but the application log shows a 200. How is this possible?

**Answer:** The application finished after the proxy had already stopped waiting. I compare the application's duration with the proxy timeout. The repair is to make the request faster or to move long work to a background job. A longer timeout only hides the delay.

### 4.2 IPv4 and IPv6

**One-breath answer:** IPv4 addresses have 32 bits, and IPv6 addresses have 128 bits. IPv6 has a fixed 40-byte base header with no header checksum, uses neighbor discovery in place of ARP, and has no broadcast. Its routers never fragment packets, and it does not need NAT to save addresses.

**The math:** IPv4 has $2^{32} \approx 4.29 \times 10^9$ addresses, and IPv6 has $2^{128} \approx 3.4 \times 10^{38}$. An IPv4 prefix of length $p$ has $2^{32-p} - 2$ usable hosts for $p \le 30$, so a /24 has 254.

**Intuition:** IPv4 ran short of addresses, so many devices share one through NAT. IPv6 gives each device its own address, and a firewall then does the job of blocking inbound traffic.

**Next follow-up:** Some users see slow page loads only on dual-stack networks. Why?

**Answer:** The name has an AAAA record, but the IPv6 path is broken. A client that tries IPv6 first waits before it falls back to IPv4. Modern browsers race both with a short head start, which is called Happy Eyeballs, but some tools do not. I compare `curl -6` with `curl -4`, then fix the path or remove the AAAA record.

### 4.3 Port forwarding and tunnelling

**One-breath answer:** Port forwarding maps one address and port to another, usually by rewriting the destination at a NAT gateway. Tunnelling wraps whole packets or streams inside another protocol to cross a network. SSH local forwarding does both, because it forwards a port through an encrypted tunnel.

```bash
# Forwarding with NAT. It also needs net.ipv4.ip_forward=1 and a FORWARD rule.
sudo iptables -t nat -A PREROUTING -p tcp --dport 8080 -j DNAT --to-destination 10.0.0.5:80

ssh -L 5432:db.internal:5432 bastion    # a local port reaches a remote database
ssh -R 9000:localhost:3000 server       # a remote port reaches my local application
ssh -D 1080 bastion                     # a SOCKS proxy for many destinations
```

**The math:** Every tunnel adds headers, so the inner MTU shrinks. VXLAN over IPv4 adds 50 bytes, so $1500 - 50 = 1450$. Plain port forwarding with NAT adds no bytes.

**Intuition:** Forwarding changes the address on the envelope. Tunnelling puts the whole envelope inside a second one.

**Next follow-up:** The DNAT rule is in place, but connections hang. What do you check?

**Answer:** I check IP forwarding, the FORWARD chain, and the return path. The server must send replies back through the same gateway, or the client drops them because the source address is wrong. I use `tcpdump` on both interfaces to see where the packets stop. Source NAT on the gateway repairs the return path but hides the client address.

### 4.4 Attaching a network device to a node

**One-breath answer:** I first ask whether the node is a physical server, a VM or a container. In every case the steps are the same: attach the device, check that the kernel sees it, bring the link up, give it an address and a route, make the setup permanent, and test it.

```bash
# Physical server
lspci -nn | grep -i ethernet            # does the bus see the card?
ip -br link                             # did a driver create an interface?
sudo ip link set eth1 up
sudo ip addr add 10.0.1.10/24 dev eth1
ethtool eth1                            # speed, duplex and link state
ping -c 3 -I eth1 10.0.1.1

# Virtual machine through libvirt
virsh attach-interface --domain vm1 --type bridge --source br0 --model virtio --live --config

# Container on a second Docker network
docker network connect backend-net web1

# Network namespace with a virtual cable (a veth pair)
sudo ip netns add ns1
sudo ip link add veth0 type veth peer name veth1
sudo ip link set veth1 netns ns1
```

`ip` commands do not survive a reboot. I put the setup into netplan, NetworkManager or systemd-networkd.

**The math:** A /24 on the new interface creates a direct route to $2^8 = 256$ addresses. Two interfaces on the same subnet create two equal routes, which is a common source of confusion.

**Intuition:** The device is like a door. The address says which house it belongs to, and the route says when to use this door.

**Next follow-up:** The link is up and has an address, but no traffic passes. What do you check?

**Answer:** I go up the layers. I check the VLAN and the switch port, then `ip neigh` for ARP, then `ip route get DEST`, then the firewall. A second card can also fail because replies leave through the default route on the first card. Strict reverse path filtering then drops packets, and policy routing solves it.

### 4.5 CDN

**One-breath answer:** A CDN keeps copies of content on servers near users. DNS or anycast sends each user to a near edge server. The edge serves a cached copy or fetches it from the origin. This cuts latency, lowers origin load and absorbs some attack traffic.

**The math:** With hit rate $h$, the origin load is $(1 - h)R$, and the mean latency is

$$T = h\,T_{\text{edge}} + (1 - h)(T_{\text{edge}} + T_{\text{origin}}) = T_{\text{edge}} + (1 - h)\,T_{\text{origin}}$$

With 20 ms to the edge, 200 ms to the origin and $h = 0.9$, the mean is 40 ms.

**Intuition:** A CDN is a set of local shops in front of one warehouse.

**Next follow-up:** Users see an old version after a deploy. What do you do?

**Answer:** I purge the changed paths now. For the lasting repair, I put a content hash in each asset name, so a new version has a new URL and can be cached for a year. I give the HTML page a short cache time. I also check that private pages send `Cache-Control: private` or `no-store`.

### 4.6 libvirt

**One-breath answer:** libvirt is an open source toolkit that manages virtual machines through one API. It has a daemon, a library and the `virsh` command, and it drives hypervisors such as QEMU/KVM and Xen. It also manages virtual networks and storage pools, and it describes each VM in XML.

**The math:** CPU overcommit is the sum of virtual CPUs divided by physical cores. Ten VMs with 8 vCPUs on 40 cores have a ratio of $80/40 = 2$. A high ratio shows up as steal time inside the guests.

**Intuition:** KVM is the kernel part that runs guest code on the CPU. QEMU emulates the devices. libvirt is the manager that starts, stops and configures them.

**Next follow-up:** A VM has no network. How do you check it from the host?

**Answer:** I run `virsh list --all`, `virsh domiflist vm1` and `virsh net-list --all`. I check that the VM's tap device is attached to the right bridge with `bridge link`. Then I run `tcpdump` on the tap device to see whether packets leave the guest.

## 5. TCP segment and packet size

**One-breath answer:** The link's MTU limits the size of an IP packet, and it is 1500 bytes on standard Ethernet. The TCP maximum segment size (MSS) is the MTU minus the IP and TCP headers, so it is 1460 bytes for IPv4. Each side announces its MSS in the SYN, and path MTU discovery lowers the size if a later link is smaller.

**The terms:** A segment is the TCP unit, a packet is the IP unit, and a frame is the link-layer unit. A frame carries a packet, and the packet carries a segment. MSS counts only TCP payload bytes. MTU counts the whole IP packet but not the Ethernet header.

**The math:**

$$\text{MSS}_{\text{IPv4}} = 1500 - 20 - 20 = 1460, \qquad \text{MSS}_{\text{IPv6}} = 1500 - 40 - 20 = 1440$$

TCP timestamps use 12 more bytes, so a full IPv4 segment often carries 1448 bytes. A transfer of $10^6$ bytes needs $\lceil 10^6 / 1460 \rceil = 685$ full-size segments.

On the wire, Ethernet adds 38 bytes per packet: 14 for the header, 4 for the checksum, 8 for the preamble and 12 for the gap. The best payload share is therefore

$$\frac{1460}{1538} \approx 94.9\%, \qquad \frac{8960}{9038} \approx 99.1\% \text{ with an MTU of 9000}$$

**What sets the size of one segment:** The sender uses the smallest of three values: the data it has, the MSS, and the room left in the send window. That window is the smaller of the receiver's window and the congestion window. Nagle's algorithm can hold back a small segment while earlier data is unacknowledged.

**Size and speed are different:** Window size limits throughput to about $\text{window} / \text{RTT}$. Filling a 1 Gbps link with an 80 ms round trip needs a window of $10^9 \times 0.08 / 8 = 10$ MB.

**Intuition:** The MTU is the size limit of the truck, and the MSS is the cargo space left after the paperwork.

**Next follow-up:** Small requests work through a VPN, but large responses hang. Why?

**Answer:** The tunnel lowers the path MTU, and a firewall drops the ICMP "fragmentation needed" messages. The sender never learns the smaller size, so it keeps sending large packets that are dropped. This is a path MTU black hole. I test it with a ping that may not be fragmented:

```bash
ping -M do -s 1472 HOST     # 1472 + 8 ICMP + 20 IP = 1500
ping -M do -s 1372 HOST     # a total of 1400
```

I repair it by allowing that ICMP type, by lowering the interface MTU, or by clamping the MSS on the gateway.

**One more follow-up:** `tcpdump` shows a TCP segment of 30,000 bytes on a 1500-byte link. Is that an error?

**Answer:** No. With segmentation offload, the kernel gives the network card one large segment, and the card cuts it into MSS-sized pieces. `tcpdump` on the sender captures the data before that step. I can confirm it with `ethtool -k eth0`, or by capturing on another machine.

## 6. Hosting an application on Linux

**One-breath answer:** I can install it on the host with `apt` and run it under systemd, run it as a Docker container, or run it in a VM. The host option is simplest, the container packages the dependencies, and the VM gives the strongest isolation because it has its own kernel.

**Option A, package and systemd:**

```bash
sudo apt update && sudo apt install -y nginx
sudo systemctl enable --now nginx
systemctl status nginx
curl -I localhost
```

For my own program, I create a user, copy the files and write a unit file:

```ini
# /etc/systemd/system/myapp.service
[Unit]
Description=My application
After=network-online.target
Wants=network-online.target

[Service]
User=myapp
WorkingDirectory=/opt/myapp
ExecStart=/opt/myapp/bin/server --port 8080
Restart=on-failure
RestartSec=2

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now myapp
journalctl -u myapp -f
```

**Option B, Docker:**

```bash
docker build -t myapp:1.0 .
docker run -d --name myapp --restart unless-stopped \
  -p 8080:8080 --memory 512m --cpus 1 \
  --log-opt max-size=50m --log-opt max-file=3 \
  -v myapp-data:/data myapp:1.0
docker ps
docker logs -f myapp
```

**Option C, virtual machine:**

1. Check hardware support with `lscpu | grep -i virtualization`.
2. Install the tools with `sudo apt install qemu-kvm libvirt-daemon-system virtinst`. On newer releases the first package is `qemu-system-x86`.
3. Create the VM:

```bash
sudo virt-install --name web1 --memory 2048 --vcpus 2 \
  --disk size=20 --cdrom /var/lib/libvirt/images/server.iso \
  --osinfo detect=on,require=off --network network=default
```

4. Install the guest system, log in over SSH, and follow option A inside the guest.
5. Take a snapshot, and set `virsh autostart web1`.

**After any option:** Put a reverse proxy with TLS in front, open only the needed ports, and add a health check, logs, backups and alerts.

**The math:** If each VM needs about 512 MB for its own system and the application needs 256 MB, a 16 GB host fits about $16384 / 768 \approx 21$ VMs. Containers share the kernel, so the same host fits up to about $16384 / 256 = 64$ applications before other overhead. The 512 MB figure is only an example.

**Intuition:** A VM is a separate house with its own foundation. A container is an apartment that shares the building's foundation, which is the kernel.

**Next follow-up:** The container runs, but nobody can reach its port. What do you check?

**Answer:** I run `docker ps` to check that the port is published. I then check that the program listens on `0.0.0.0` and not on `127.0.0.1` inside the container. I test from inside with `docker exec`, then from the host, then from outside. If only the outside test fails, the firewall or the cloud security group is the cause.

## 7. PXE, routes and the MAC layer

### 7.1 PXE network boot

**One-breath answer:** The network card's firmware asks for an address with DHCP. The DHCP reply also names a boot server and a boot file. The firmware downloads a small bootloader over TFTP, and the bootloader fetches a kernel and an initramfs. The installer then runs, often with an automatic answer file.

**The math:** Classic TFTP sends one 512-byte block per round trip, so its rate is at most $512 / \text{RTT}$. At 1 ms, that is about 0.5 MB/s, and a 100 MB image takes more than 3 minutes. This is why modern setups fetch large files over HTTP or use larger TFTP blocks.

**Intuition:** The machine has no disk to read, so it asks the network three questions: who am I, what do I load, and where is it?

**Next follow-up:** A server hangs at PXE boot. How do you debug it?

**Answer:** I check the order of events with `tcpdump -ni eth0 port 67 or port 68 or port 69`. Port 69 shows only the first TFTP request, because the data moves on other ports. If there is no DHCP offer, I check the VLAN, the DHCP relay and the spanning-tree delay on the switch port. If the offer arrives but the download fails, I check the file name, the TFTP server and the firewall. A BIOS boot file sent to a UEFI machine is another common fault.

### 7.2 IP routes

**One-breath answer:** For each packet, the kernel picks the route with the longest matching prefix. If two routes have the same prefix, the lower metric wins. If nothing else matches, the default route sends the packet to the gateway.

```bash
ip route show
ip route get 10.20.3.4                                  # the route that is really used
sudo ip route add 10.20.0.0/16 via 192.168.1.1 dev eth0
ip rule show                                            # policy routing
```

**The math:** An address $a$ matches the prefix $n/p$ when the first $p$ bits are equal.

$$a \wedge \text{mask}(p) = n$$

For 10.20.3.4, a table with 0.0.0.0/0, 10.0.0.0/8 and 10.20.0.0/16 selects the /16, because 16 is the longest match.

**Intuition:** The most specific signpost wins, and the default route is the sign that says "everywhere else".

**Next follow-up:** You can ping out, but replies to inbound connections never arrive. Why?

**Answer:** The return path can differ from the inbound path. The server may send replies through another interface, and a stateful firewall on that path drops them. I run `ip route get CLIENT from SERVER_IP` and capture on both interfaces. The repair is a missing route or a policy routing rule.

### 7.3 MAC layer

**One-breath answer:** A MAC address is a 48-bit identifier for an interface on the local network. Switches use it to forward frames. A host uses ARP to find the MAC address that belongs to an IPv4 address, and IPv6 uses neighbor discovery.

**The math:** There are $2^{48} \approx 2.8 \times 10^{14}$ addresses. The first 24 bits normally identify the vendor, which leaves $2^{24} \approx 16.8$ million addresses per block.

**Intuition:** The IP address names the final destination, and the MAC address names the next stop. Without NAT, the IP addresses stay the same along the path, and the MAC addresses change at every router.

**Next follow-up:** You send a packet to a server in another subnet. Which destination MAC address does the frame carry?

**Answer:** It carries the MAC address of the default gateway. The host sees that the server is outside its own subnet, so it uses ARP for the gateway and not for the server. `ip neigh` shows the entry.

## 8. Shell scripts to write by hand

**One-breath answer:** I start with `set -euo pipefail`, check the arguments, quote every variable, send errors to stderr and return a clear exit code. I say how I would test it before I say that it is done.

**The math:** The log script reads the file once, so it takes $O(n)$ time for $n$ lines. It uses $O(k)$ memory for $k$ distinct paths, plus $O(k \log k)$ time for the sort.

**Intuition:** An operations script often runs at night when nobody watches it. A loud failure is better than a silent wrong result.

**Script 1, disk and inode alert:**

```bash
#!/usr/bin/env bash
# Usage: disk_alert.sh [threshold_percent]
# Exit 0: all below. Exit 1: at least one at or above, or df failed. Exit 2: bad usage.
set -euo pipefail

threshold=${1:-85}
if ! [[ $threshold =~ ^[0-9]{1,3}$ ]] || (( 10#$threshold > 100 )); then
  echo "usage: $0 [threshold 0-100]" >&2
  exit 2
fi
threshold=$(( 10#$threshold ))   # base 10, because bash reads 08 as bad octal

check() {                       # $1 = label, stdin = df -P style table
  local label=$1 hit=0 fs size used avail pct mount value
  while read -r fs size used avail pct mount; do
    value=${pct%\%}
    [[ $value =~ ^[0-9]+$ ]] || continue     # skips the header and "-"
    if (( value >= threshold )); then
      printf '%s %s%% %s (%s)\n' "$label" "$value" "$mount" "$fs"
      hit=1
    fi
  done
  return "$hit"
}

status=0
# Snap packages on Ubuntu are squashfs mounts that always show 100%.
df -P  -x squashfs | check blocks || status=1
df -Pi -x squashfs | check inodes || status=1
exit "$status"
```

**Script 2, share of 5xx responses by path from an access log in the combined format:**

```bash
#!/usr/bin/env bash
# Usage: top5xx.sh access.log [count]
set -euo pipefail

log=${1:?usage: top5xx.sh access.log [count]}
count=${2:-10}
[[ -r $log ]] || { echo "cannot read $log" >&2; exit 2; }
[[ $count =~ ^[0-9]+$ ]] || { echo "count must be a number" >&2; exit 2; }

awk '
  { path = $7; sub(/\?.*/, "", path); total[path]++ }
  $9 ~ /^5[0-9][0-9]$/ { bad[path]++ }
  END {
    for (p in bad)
      printf "%.2f %d %d %s\n", 100 * bad[p] / total[p], bad[p], total[p], p
  }
' "$log" | sort -k1,1nr -k2,2nr | awk -v n="$count" 'NR <= n'
```

**Script 3, health check with retries and backoff:**

```bash
#!/usr/bin/env bash
# Usage: wait_healthy.sh URL [attempts]
set -euo pipefail

url=${1:?usage: wait_healthy.sh URL [attempts]}
attempts=${2:-5}
[[ $attempts =~ ^[1-9][0-9]*$ ]] || { echo "attempts must be 1 or more" >&2; exit 2; }
delay=1

for (( i = 1; i <= attempts; i++ )); do
  if curl --fail --silent --show-error --max-time 3 --output /dev/null "$url"; then
    echo "healthy after $i attempt(s)"
    exit 0
  fi
  if (( i < attempts )); then
    sleep "$delay"
    delay=$(( delay * 2 ))
  fi
done
echo "still unhealthy after $attempts attempts" >&2
exit 1
```

**Next follow-up:** Script 2 works on a small log. What fails on a very large one?

**Answer:** Time grows linearly, and that is acceptable. Memory grows with the number of distinct paths, so paths that contain user ids can use too much. I would replace ids with a placeholder before counting. I would also read only the recent part of the log, or let the log system do the count.

**One more follow-up:** Why does script 2 end with `awk` and not with `head`?

**Answer:** `head` exits early, and `sort` can then receive SIGPIPE. With `pipefail`, the whole script would report a failure although its output is right. The final `awk` reads all of its input, so this cannot happen.

## 9. Answers for the variants

**Network-monitoring role:** Be ready to say how you would watch a network. Poll interface counters with SNMP or stream them with telemetry, collect flow records to see who talks to whom, and run active probes for loss and delay. Link use is the change in byte count times 8, divided by the interval and the link speed.

$$u = \frac{8\,\Delta B}{\Delta t \cdot C}$$

A change of 3.75 GB in 60 s on a 1 Gbps link gives 50%. The next question is often about short bursts. A 60 s average hides a burst of 100 ms, so drop counters and queue depth are better evidence.

**Phone screen on common commands:** Group the commands by question, because a grouped list is easier to say aloud.

| Question | Commands |
|---|---|
| What is running? | `ps aux`, `top`, `systemctl status`, `journalctl -u NAME` |
| What uses CPU, memory or disk? | `pidstat 1`, `vmstat 1`, `iostat -xz 1`, `free -m`, `df -h`, `du -xh` |
| What is on the network? | `ss -ltnp`, `ip addr`, `ip route`, `dig`, `curl -v`, `tcpdump` |
| Which files or ports does a process use? | `lsof -p PID`, `ls -l /proc/PID/fd`, `lsof -i :8080` |
| What does it do right now? | `strace -f -p PID`, `perf top` |
| How do I search text? | `grep -r`, `awk`, `sed`, `sort`, `uniq -c`, `tail -F` |

**Coding close:** For the bracket question, push each opener on a stack and match each closer with the top. Return true only when the stack is empty at the end. It takes $O(n)$ time and $O(n)$ space, and b005 holds the full entry.

## 10. Rapid-fire questions

1. **What is the difference between `df` and `du`?** `df` reads allocated blocks from the filesystem, and `du` adds up the files that it can reach by name.
2. **What does `lsof +L1` show?** It shows open files whose link count is below 1, which means deleted files that are still open.
3. **Why does a disk with free space report "No space left on device"?** The inodes may be used up, or a quota may be reached.
4. **What is the difference between a hard link and a symbolic link?** A hard link is a second name for the same inode. A symbolic link is a small file that holds a path.
5. **What is a zombie process?** It has exited, but its parent has not read its exit status. It holds a process table entry and almost no memory.
6. **What is the difference between SIGTERM and SIGKILL?** A process can catch SIGTERM and clean up. It cannot catch or ignore SIGKILL.
7. **What does load average count on Linux?** It counts tasks that run, wait for a CPU, or are in uninterruptible sleep.
8. **What does CPU steal mean?** The guest wanted to run, but the hypervisor gave the CPU to someone else.
9. **What is the difference between TCP and UDP?** TCP gives an ordered, reliable byte stream with congestion control. UDP sends separate datagrams with no delivery guarantee.
10. **Why does TIME_WAIT exist?** It lets late packets expire and lets the final ACK be sent again. Linux holds it for 60 s.
11. **What does a large number of CLOSE_WAIT sockets mean?** The other side closed, but the local application has not closed its socket. It is usually an application bug.
12. **How many outgoing connections can one host open to one server port?** The default Linux range has about 28,000 local ports per source address. With 60 s in TIME_WAIT and no port reuse, that allows about 470 new connections per second.
13. **When does DNS use TCP?** It uses TCP for zone transfers and when a UDP answer is truncated.
14. **What is the difference between an A record and a CNAME?** An A record gives an IPv4 address, and a CNAME points to another name.
15. **What is the difference between 401 and 403?** 401 means that the server does not know who you are. 403 means that you are not allowed.
16. **What is the difference between 502 and 504?** For 502, the proxy got a bad reply or no connection. For 504, the proxy waited too long.
17. **What does "connection refused" mean?** The host answered with a reset, usually because nothing listens on that port.
18. **What does "connection timed out" mean?** No answer came back, so suspect a dropped packet, a firewall or a dead host.
19. **What is the MTU of standard Ethernet, and what is the usual IPv4 MSS?** They are 1500 bytes and 1460 bytes.
20. **What is the smallest MTU that an IPv6 link must support?** It is 1280 bytes.
21. **What does ARP do?** It finds the MAC address for an IPv4 address on the local network.
22. **What is the difference between a switch and a router?** A switch forwards frames by MAC address within one network. A router forwards packets by IP address between networks.
23. **What do Linux namespaces and cgroups do?** Namespaces limit what a process can see, and cgroups limit what it can use.
24. **What does exit code 137 mean?** The process was killed by signal 9, often by the out-of-memory killer.
25. **How do you see which process listens on port 8080?** Run `sudo ss -ltnp 'sport = :8080'` or `sudo lsof -iTCP:8080 -sTCP:LISTEN`.

## 11. How the interviewer judges this round

**Strong signals:** You state a hypothesis before each command, and you say what each result would mean. You ask about scope and recent changes. You separate restoring service from finding the root cause. You say "I do not know, and I would check it this way" when that is true.

**Common mistakes:**

- The candidate lists commands with no hypothesis.
- The candidate forgets deleted open files or inodes in the full-disk question.
- The candidate restarts the service first and loses the evidence.
- The candidate mixes up segment, packet and frame, or MSS and MTU.
- The candidate gives a long answer to a short question. Stop after the one-breath answer, and let the interviewer choose where to go deeper.
