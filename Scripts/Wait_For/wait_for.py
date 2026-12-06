import argparse, sys, time, socket

start_parse = argparse.ArgumentParser(description="Waits until a TCP port accepts connections, retrying with growing pauses, and gives up after a deadline.")

start_parse.add_argument("target", type=str, help="Awaits a host:port")
start_parse.add_argument("--timeout", type=float, default=30, help="Total time to wait")
start_parse.add_argument("--interval", type=float, default=1, help="Interval to wait between sleeping")
start_parse.add_argument("--max-interval", type=float, default=8, help="Max interval for sleep time")

parser = start_parse.parse_args()

host, sep, port = parser.target.rpartition(":")

attempts = 0
sleep_time = parser.interval
max_sleep = parser.max_interval

start = time.monotonic()

success_flag = False

if not sep or not host:
    print(f"INVALID HOST & COLON     {parser.target} (expected host:port)", file=sys.stderr)
    sys.exit(1)

try:
    port = int(port)
except ValueError:
    print(f"INVALID PORT    {port} (port is not a number)", file=sys.stderr)
    sys.exit(1)

if not 1<= port <= 65535:
    print(f"INVALID PORT RANGE    {port} (port must be 1-65535)", file=sys.stderr)
    sys.exit(1)

while (time.monotonic() - start) < parser.timeout:
    if sleep_time >= max_sleep:
        sleep_time = max_sleep

    attempts += 1

    try:
        with socket.create_connection((host, port), timeout=2):
            pass
        success_flag = True
        break
    except ConnectionRefusedError:
        reason = "REFUSED"
    except socket.timeout:
        reason = "TIMEOUT"
    except socket.gaierror:
        print(f"HOSTNAME_UNRESOLVED     {host}:{port}", file=sys.stderr)
        break
    except OSError as e:
        reason = f"ERROR ({e})"

    remaining = parser.timeout - (time.monotonic() - start)

    if remaining <= 0:
        break

    wait = min(sleep_time, max_sleep)

    print(f"{reason}     {host}:{port}  (attempt {attempts}, retrying in {wait:.1f}s)")
    time.sleep(wait)

    sleep_time = min(sleep_time * 2, max_sleep)

elapsed = time.monotonic() - start

if success_flag:
    print(f"CONNECTION to {host}:{port} is READY!")
    print(f"ATTEMPTS: {attempts}")
    print(f"ELAPSED TIME: {elapsed:.1f}s")
    sys.exit(0)
else:
    print(f"CONNECTION to {host}:{port} FAILED!!!", file=sys.stderr)
    print(f"ATTEMPTS: {attempts}", file=sys.stderr)
    print(f"ELAPSED TIME: {elapsed:.1f}s", file=sys.stderr)
    sys.exit(1)
