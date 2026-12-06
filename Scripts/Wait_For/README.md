# wait_for.py

Waits until a TCP port accepts connections, retrying with growing pauses, and gives up after a deadline. Built for startup ordering: block until a database, registry or API is actually accepting connections before starting whatever depends on it.

Standard library only — runs on macOS, Linux and Windows.

## Usage

```bash
python3 wait_for.py <host:port> [--timeout SECONDS] [--interval SECONDS] [--max-interval SECONDS]
```

| Argument | Default | Description |
|---|---|---|
| `target` | *(required)* | `host:port` to wait for. Host may be an IP or a hostname. |
| `--timeout` | `30` | Total seconds to keep trying before giving up |
| `--interval` | `1` | Wait after the first failed attempt |
| `--max-interval` | `8` | Longest single wait between attempts |

## Examples

Already up — ready on the first attempt:

```bash
$ python3 wait_for.py google.com:443
CONNECTION to google.com:443 is READY!
ATTEMPTS: 1
ELAPSED TIME: 0.0s
```

The service comes up while the script is waiting:

```bash
$ python3 wait_for.py 127.0.0.1:8000 --timeout 60
REFUSED     127.0.0.1:8000  (attempt 1, retrying in 1.0s)
REFUSED     127.0.0.1:8000  (attempt 2, retrying in 2.0s)
CONNECTION to 127.0.0.1:8000 is READY!
ATTEMPTS: 3
ELAPSED TIME: 3.0s
```

Nothing ever comes up — the final wait is shortened so the script stops on time:

```bash
$ python3 wait_for.py 127.0.0.1:8000 --timeout 10
REFUSED     127.0.0.1:8000  (attempt 1, retrying in 1.0s)
REFUSED     127.0.0.1:8000  (attempt 2, retrying in 2.0s)
REFUSED     127.0.0.1:8000  (attempt 3, retrying in 4.0s)
REFUSED     127.0.0.1:8000  (attempt 4, retrying in 3.0s)
CONNECTION to 127.0.0.1:8000 FAILED!!!
ATTEMPTS: 4
ELAPSED TIME: 10.0s
```

Start an app only once its database is reachable:

```bash
python3 wait_for.py db:5432 --timeout 60 && python3 app.py
```

## Why it exists

Containers start in parallel, so an application can come up before the database it needs and crash on its first connection. Docker Compose's plain `depends_on` only waits for the dependency's container to *start*, not for the service inside it to be ready. This script is the imperative fix; Compose healthchecks with `condition: service_healthy` are the declarative one.

## Backoff

Each failed attempt waits twice as long as the last, up to `--max-interval`:

```
try ✗ → wait 1s → try ✗ → wait 2s → try ✗ → wait 4s → try ✗ → wait 8s → try ✓ ready
                                                        (capped at --max-interval)
```

Retrying a service that's still starting at a fixed fast rate only adds load to it; backing off gives it room. Kubernetes uses the same pattern when it restarts a failing container (`CrashLoopBackOff`). If `--interval` is larger than `--max-interval`, the first wait is capped too.

## The deadline

Elapsed time is measured with `time.monotonic()`, a clock that only moves forward. The wall clock can jump when the system resyncs its time, and a jump would corrupt the deadline math.

No wait runs past `--timeout`: when less time is left than the next wait, the script sleeps only what remains.

Each connection attempt has its own 2-second limit. Without it, a host that silently drops packets could hold a single attempt for the operating system's default connect timeout — over a minute. A final attempt that begins just before the deadline can therefore finish up to 2 seconds past it.

## Failure reasons

| Reason | Meaning | Behavior |
|---|---|---|
| `REFUSED` | The host answered, but nothing is listening on that port | Retries |
| `TIMEOUT` | No answer at all — host down, unreachable, or a firewall silently dropping traffic | Retries |
| `ERROR (...)` | Anything else, such as no route to the host | Retries |
| `HOSTNAME_UNRESOLVED` | The hostname could not be resolved | Fails immediately |

A service that's stopped on a Windows host usually shows as `TIMEOUT`, not `REFUSED`. Windows Firewall's default stealth mode drops packets aimed at ports nothing is listening on instead of rejecting them.

## Unresolvable hostnames fail immediately

A hostname that doesn't resolve is treated as a misconfiguration — usually a typo — and fails at once rather than burning the full timeout.

The trade-off: on a Docker network, a container's name doesn't resolve until that container exists. Waiting on another Compose service by name can therefore fail here before the container is created. In that setting, waiting on an IP address, or changing this branch to retry, is the better fit.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | The target accepted a connection |
| `1` | Timed out, hostname unresolvable, or invalid target |
| `2` | Invalid arguments |

Invalid targets — no colon, a non-numeric port, or a port outside 1–65535 — fail immediately without retrying.

## Notes

TCP only. UDP services — Minecraft Bedrock on 19132, DNS's primary transport, WireGuard — have no handshake to detect, so they can't be checked this way.

A successful check opens one connection and closes it immediately without sending anything, so it's harmless to the service being probed.
