import argparse, sys, requests
from urllib.parse import urlparse

start_parse = argparse.ArgumentParser(description="Lists the images and tags in your private docker container registry")

start_parse.add_argument("registry", type=str, help="The Base URL of the Docker private registry")
start_parse.add_argument("--name", help="Show only the specific image and tags")
start_parse.add_argument("--timeout", type=float, default=5, help="Seconds to wait for each request")

parser = start_parse.parse_args()

registry_url = parser.registry.strip()
parsed_url = urlparse(registry_url)

if parsed_url.scheme in ("http", "https") and parsed_url.netloc:
    base_url = parsed_url.scheme + "://" + parsed_url.netloc
else:
    print(f"Invalid Docker Private Registry URL: {registry_url} ---> Must start with http:// or https://", file=sys.stderr)
    sys.exit(1)

def get(path):
    try:
        return requests.get(base_url + path, timeout=parser.timeout)
    except requests.RequestException as e:
        print(f"Cannot reach {base_url} ---> {type(e).__name__}", file=sys.stderr)
        sys.exit(1)

v2_request_code = get("/v2/").status_code

if v2_request_code == 401:
    print(f"Requires Authentication, exiting...", file=sys.stderr)
    sys.exit(1)
elif v2_request_code != 200:
    print(f"Not a Private Docker Registry... Status Code: {v2_request_code}", file=sys.stderr)
    sys.exit(1)

if parser.name:
    repository = [parser.name]
else:
    try:
        repository = get("/v2/_catalog").json()["repositories"]
    except (ValueError, KeyError, TypeError):
        print(f"Not a Private Docker Registry ---> {base_url}/v2/_catalog did not return a repository list", file=sys.stderr)
        sys.exit(1)

repository_tags_list = []
failed = 0

for image in repository:
    image_path_request = get("/v2/" + image + "/tags/list")

    if image_path_request.status_code == 404:
        print(f"Repository not found... {image}", file=sys.stderr)
        failed += 1
        continue
    elif image_path_request.status_code != 200:
        print(f"Could not list tags for {image}... Status Code: {image_path_request.status_code}", file=sys.stderr)
        failed += 1
        continue

    tags = image_path_request.json().get("tags") or []
    repository_tags_list.append((image, sorted(tags)))

if failed and not repository_tags_list:
    sys.exit(1)

sorted_repository_tags = sorted(repository_tags_list, key=lambda x: x[0])

image_count = 0
tag_count = 0

print("IMAGES|TAGS")
for image, tags in sorted_repository_tags:
    image_count += 1
    tag_count += len(tags)

    print(f"{image}  {', '.join(tags) if tags else '(no tags)'}")

print(f"\nSUMMARY:\n\nNumber of Images: {image_count}\nNumber of Tags: {tag_count}")

sys.exit(1 if failed else 0)
