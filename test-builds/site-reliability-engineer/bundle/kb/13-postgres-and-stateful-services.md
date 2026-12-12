# Data stores: PostgreSQL on RDS and stateful services

_Last verified: 2026-12-11. Covers JD items: PostgreSQL performance tuning and backup/restore drills (N preferred, G); stateful workloads and high-throughput data systems such as ClickHouse, Kafka, Redis (S, G, F; Supporting)._

## What it is and when the role uses it
Databases are where most hard incidents end up: connection exhaustion, slow queries, locks, replication lag,
storage full. The SRE doesn't own schemas, but must diagnose these quickly, tune the platform, and prove backups.

## Key concepts
- **Connections**: each Postgres connection is a process (~several MB). Use a pooler (PgBouncer in transaction
  mode, or RDS Proxy). `max_connections` is not a throughput knob.
- **`pg_stat_statements`**: per-query totals; first stop for "the DB is slow".
- **Locks**: DDL takes `ACCESS EXCLUSIVE`; it queues behind long transactions and everything queues behind it.
- **Vacuum / bloat / XID wraparound**: autovacuum must keep up; long-running transactions block cleanup.
- **Replication lag**: read replicas are async; reads after writes may be stale.
- **RDS observability**: Performance Insights / CloudWatch Database Insights (DB load by wait event), Enhanced
  Monitoring (OS), CloudWatch `FreeStorageSpace`, `DatabaseConnections`, `ReplicaLag`, `CPUUtilization`.

## Procedures and commands
```sql
-- what's running now, longest first
SELECT pid, now() - xact_start AS xact_age, state, wait_event_type, wait_event, left(query, 120)
FROM pg_stat_activity WHERE state <> 'idle' ORDER BY xact_age DESC NULLS LAST LIMIT 20;
-- who blocks whom
SELECT pid, pg_blocking_pids(pid) AS blocked_by, left(query, 80) FROM pg_stat_activity WHERE cardinality(pg_blocking_pids(pid)) > 0;
-- top queries by total time (needs pg_stat_statements)
SELECT calls, round(total_exec_time) AS total_ms, round(mean_exec_time,1) AS mean_ms, rows, left(query, 100)
FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 15;
-- connections by state / app
SELECT usename, application_name, state, count(*) FROM pg_stat_activity GROUP BY 1,2,3 ORDER BY 4 DESC;
-- tables needing vacuum
SELECT relname, n_dead_tup, last_autovacuum FROM pg_stat_user_tables ORDER BY n_dead_tup DESC LIMIT 10;
-- XID age
SELECT datname, age(datfrozenxid) FROM pg_database ORDER BY 2 DESC;
EXPLAIN (ANALYZE, BUFFERS) <query>;      -- on a replica or with care: ANALYZE executes the query
SELECT pg_cancel_backend(<pid>);         -- cancel query; pg_terminate_backend kills session. Ask first in prod.
```
Safe DDL in production:
```sql
SET lock_timeout = '3s'; SET statement_timeout = '15min';
CREATE INDEX CONCURRENTLY idx_shipments_carrier ON shipments (carrier_id);
ALTER TABLE shipments ADD COLUMN eta timestamptz;          -- no default rewrite on PG 11+ for constant defaults
```
RDS operations: see `kb/09` and the restore drill in `kb/12`. Parameter changes: `aws rds modify-db-parameter-group`
(static params need reboot). Engine upgrades: RDS Blue/Green Deployments to cut downtime to about a minute.

Other stateful systems (brief):
- **Kafka**: watch consumer lag (`kafka-consumer-groups.sh --describe --group G`), under-replicated partitions, ISR shrinks.
- **ClickHouse**: `system.query_log`, `system.parts` (too many parts = merges falling behind), `system.replication_queue`.
- **Redis/ElastiCache**: `INFO memory` (evictions, fragmentation), `SLOWLOG GET 20`, big keys (`--bigkeys`).

## Decision rules
- Connection errors under load: add/resize the pooler before raising `max_connections`.
- New index on a big table: always `CONCURRENTLY`, with `lock_timeout`; check for invalid indexes after a failure.
- Read-your-writes paths read from the primary; analytics and reports from replicas.
- Storage: enable storage autoscaling with a max, and alert at 80% of max; running out stops writes.
- Stateful sets on Kubernetes need PDBs, anti-affinity across AZs, and tested volume restore; prefer managed services when the team is small.

## Pitfalls
- A migration waiting for a lock blocks all queries on the table (lock queue); `lock_timeout` prevents the pile-up.
- Long-running idle-in-transaction sessions block vacuum; set `idle_in_transaction_session_timeout`.
- `EXPLAIN ANALYZE` on a `DELETE`/`UPDATE` actually runs it (wrap in `BEGIN; … ROLLBACK;`).
- Failover tests that ignore client DNS caching (JVM/Go resolvers) → minutes of errors after a 60 s failover.

## Versions and currency
| Component | Current | Checked |
|---|---|---|
| PostgreSQL | 18.7 (2026-11-12); 14 reached final release in Nov 2026 | 2026-12-11 |
| RDS for PostgreSQL | 18.x supported (18.4 announced 2026-05; later minors (verify)) | 2026-12-11 |

## Sources
- PostgreSQL release notes 18.7: https://www.postgresql.org/docs/18/release-18-7.html
- pg_stat_statements: https://www.postgresql.org/docs/current/pgstatstatements.html
- Explicit locking: https://www.postgresql.org/docs/current/explicit-locking.html
- RDS Blue/Green Deployments: https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/blue-green-deployments.html
- RDS PostgreSQL minor versions (May 2026): https://aws.amazon.com/about-aws/whats-new/2026/05/amazon-rds-postgresql/
