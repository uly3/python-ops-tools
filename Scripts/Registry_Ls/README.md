# registry_ls.py

Lists the images and tags stored in a private Docker registry, using the registry's HTTP API. The Docker CLI has no command that shows what's inside a registry; this answers "what have I pushed, and under which tags?"

## Usage

```bash
python3 registry_ls.py <registry_url> [--name IMAGE] [--timeout SECONDS]
```

| Argument | Default | Description |
|---|---|---|
| `registry` | *(required)* | Base URL of the registry, e.g. `http://10.0.99.20:5000` |
| `--name IMAGE` | none | Show only this image |
| `--timeout` | `5` | Seconds to wait for each request |

## Examples

A home lab registry:

```bash
$ python3 registry_ls.py http://10.0.99.20:5000
IMAGES|TAGS
docker-minecraft-bedrock-image  v1

SUMMARY:

Number of Images: 1
Number of Tags: 1
```

A registry with more in it — images and tags are sorted, and an image whose tags were all deleted shows `(no tags)`:

```bash
$ python3 registry_ls.py http://127.0.0.1:5055
IMAGES|TAGS
homelab/minecraft-bedrock  1.21.44, 1.21.50, latest
practice/alpine  3.20, latest
retired-app  (no tags)

SUMMARY:

Number of Images: 3
Number of Tags: 5
```

One image:

```bash
$ python3 registry_ls.py http://127.0.0.1:5055 --name practice/alpine
IMAGES|TAGS
practice/alpine  3.20, latest

SUMMARY:

Number of Images: 1
Number of Tags: 2
```

## How it works

Three calls to the Docker Registry HTTP API:

| Request | Returns |
|---|---|
| `GET /v2/` | `200` if the server is a registry, `401` if it requires a login |
| `GET /v2/_catalog` | `{"repositories": ["name", ...]}` |
| `GET /v2/<name>/tags/list` | `{"name": "<name>", "tags": ["latest", ...]}` |

With `--name`, the catalog is skipped and only that image's tags are requested.

## Details worth knowing

**`"tags": null`.** When every tag of an image has been deleted, the registry still lists the image but returns `null` for its tags. A default passed to `.get("tags", ...)` doesn't apply here, because the key exists — its value is just `null`. The script treats `null` as an empty list and prints `(no tags)`.

**A `200` doesn't prove it's a registry.** Web servers often answer unknown paths with a login page and a `200`. The catalog response is checked to be JSON containing a `repositories` list, so a non-registry is reported as one instead of crashing on the HTML.

**Image names can contain slashes.** `practice/alpine` goes into the URL as-is — `/v2/practice/alpine/tags/list` — which is what the API expects.

**Every request has a timeout.** `requests` has no default timeout, so a registry that accepts the connection but never answers would hang the script indefinitely. Each request gives up after `--timeout` seconds instead.

## Errors and exit codes

| Code | Meaning |
|---|---|
| `0` | Listing printed |
| `1` | Invalid URL, host unreachable or timed out, login required, not a registry, image not found, or an image's tags couldn't be listed |
| `2` | Invalid arguments |

An unreachable host is reported in one line with the reason — `ConnectionError` when nothing is listening, `ReadTimeout` when it never answers, `SSLError` when `https://` is used against a registry that only serves plain HTTP.

If one image's tags can't be fetched during a full listing, that image is reported to stderr, the rest are still listed, and the script exits `1`.

## Testing without a registry

A registry is just a web server answering a few URLs with JSON, so a folder of files can stand in for one:

```bash
mkdir -p fake_registry && cd fake_registry
mkdir -p v2/homelab/minecraft-bedrock/tags v2/practice/alpine/tags v2/retired-app/tags
echo '{}' > v2/index.html
echo '{"repositories": ["retired-app", "practice/alpine", "homelab/minecraft-bedrock"]}' > v2/_catalog
echo '{"name": "homelab/minecraft-bedrock", "tags": ["latest", "1.21.50", "1.21.44"]}' > v2/homelab/minecraft-bedrock/tags/list
echo '{"name": "practice/alpine", "tags": ["latest", "3.20"]}' > v2/practice/alpine/tags/list
echo '{"name": "retired-app", "tags": null}' > v2/retired-app/tags/list
cd ..

python3 -m http.server 5055 --bind 127.0.0.1 --directory fake_registry
```

Then point the script at `http://127.0.0.1:5055`. The larger examples above came from this setup.

A real registry with only one image and one tag hides counting mistakes — counting images and counting tags give the same answer — so test against something with several of each.

## Limitations

No authentication: a registry that requires a login is reported and the script exits.

Reads the first page of the catalog only. Large registries paginate their catalog; a home lab registry fits comfortably in one page.

Requires `requests` (`pip install requests`).
