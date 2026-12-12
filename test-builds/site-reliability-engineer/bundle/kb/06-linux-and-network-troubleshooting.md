# Linux and network troubleshooting

_Last verified: 2026-12-11. Covers JD items: Linux troubleshooting, networking, DNS, resource limits, noisy neighbours, cgroups/namespaces, TCP/IP and TLS (N, G, F); eBPF (Edge)._

## What it is and when the role uses it
When Kubernetes-level views run out, the SRE goes to the node and the packet: CPU and memory pressure, cgroup
limits, file descriptors, conntrack, DNS resolution, TCP retransmits, TLS failures. Use with `kb/05` for pods.

## Key concepts
- **USE method** (Brendan Gregg): for each resource, check Utilization, Saturation, Errors.
- **Load average** counts runnable + uninterruptible (D state, usually I/O) tasks; compare with CPU count.
- **cgroups v2**: `/sys/fs/cgroup/.../cpu.max`, `cpu.stat` (`nr_throttled`, `throttled_usec`), `memory.max`,
  `memory.events` (`oom_kill`). Containers are cgroups + namespaces.
- **PSI (pressure stall information)**: `/proc/pressure/{cpu,memory,io}`: share of time tasks waited. Better
  saturation signal than utilization.
- **conntrack**: kernel NAT table used by kube-proxy (iptables mode); full table = dropped new connections.
- **Kubernetes DNS**: pod `resolv.conf` has `ndots:5` and search domains, so `api.example.com` triggers up to 5
  lookups first. Trailing dot (`api.example.com.`) or lower `ndots` avoids it.
- **TIME_WAIT / ephemeral ports**: many short outbound connections exhaust ports; use keep-alive and pooling.

## Procedures and commands
60-second node check:
```bash
uptime; dmesg -T | tail -20                      # OOM kills, NIC errors, hung tasks
vmstat 1 5                                       # r (run queue), si/so (swap), wa (I/O wait)
mpstat -P ALL 1 3; pidstat 1 3                   # per-CPU and per-process CPU (sysstat)
iostat -xz 1 3                                   # %util, await per device
free -m; cat /proc/pressure/memory /proc/pressure/cpu /proc/pressure/io
sar -n DEV,TCP,ETCP 1 3                          # throughput, retransmits
ss -s; ss -tanp state established | wc -l        # socket summary
```
Containers and cgroups:
```bash
crictl ps; crictl inspect $CID | jq '.info.pid'          # on an EKS node (containerd)
nsenter -t $PID -n ss -tanp                               # run a tool in the container's net namespace
cat /sys/fs/cgroup/kubepods.slice/**/cpu.stat 2>/dev/null | grep throttled
cat /proc/$PID/limits | grep 'open files'; ls /proc/$PID/fd | wc -l
```
Network and DNS:
```bash
dig +search tracking-db.tracking.svc.cluster.local; dig @169.254.20.10 example.com   # NodeLocal DNSCache IP if used
kubectl -n kube-system logs -l k8s-app=kube-dns --tail=100 | grep -i -E 'timeout|SERVFAIL'
conntrack -S; sysctl net.netfilter.nf_conntrack_count net.netfilter.nf_conntrack_max
mtr -rwc 50 $HOST                                       # path loss/latency
curl -sv -o /dev/null -w 'dns=%{time_namelookup} connect=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer} total=%{time_total}\n' https://$HOST/healthz
openssl s_client -connect $HOST:443 -servername $HOST </dev/null 2>/dev/null | openssl x509 -noout -dates -subject -issuer
tcpdump -i any -nn port 53 -c 200 -w /tmp/dns.pcap      # capture; read with tcpdump -r or Wireshark
```
eBPF tools (bcc / bpftrace, where installed): `execsnoop`, `opensnoop`, `tcpretrans`, `biolatency`, `runqlat`.
Cilium/Hubble shops: `hubble observe --namespace tracking --verdict DROPPED`.

## Decision rules
- Check saturation (PSI, run queue, throttling) before utilization; 60% CPU with heavy throttling is a problem.
- DNS latency in pods: first try NodeLocal DNSCache and fixing `ndots`, then scale CoreDNS.
- If `nf_conntrack_count` approaches max, raise max (node sysctl via launch template / Karpenter userData) and
  find the connection churn source.
- Use `curl -w` timing breakdown to localize latency to DNS, TCP connect, TLS or server time before guessing.
- Capture packets only with a filter and count limit; full captures on busy nodes drop packets and fill disks.

## Pitfalls
- Reading `top` CPU% inside a container: it shows host CPUs, not the cgroup quota.
- Intermittent 5 s DNS delays: classic conntrack race on UDP for A/AAAA parallel lookups; mitigate with
  `single-request-reopen` option or NodeLocal DNSCache.
- MTU mismatches (VPN, overlay) cause hangs on large responses while small requests work.
- Certificate chain missing intermediates works in browsers (cached) but fails in Go/Python clients.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| cgroups | v2 default on EKS-optimized AL2023 / Bottlerocket AMIs (verify per AMI) | 2026-12-11 |

## Sources
- Brendan Gregg, Linux Performance Analysis in 60,000 ms: https://www.brendangregg.com/Articles/Netflix_Linux_Perf_Analysis_60s.pdf
- USE method: https://www.brendangregg.com/usemethod.html
- PSI docs: https://docs.kernel.org/accounting/psi.html
- Kubernetes DNS debugging: https://kubernetes.io/docs/tasks/administer-cluster/dns-debugging-resolution/
- NodeLocal DNSCache: https://kubernetes.io/docs/tasks/administer-cluster/nodelocaldns/
