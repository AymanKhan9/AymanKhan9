"""Rewrites the merged-PR block in README.md. Runs daily from .github/workflows/update.yml."""
import json, os, re, urllib.parse, urllib.request

USER = "AymanKhan9"
q = urllib.parse.quote(f"author:{USER} is:pr is:merged -user:{USER}")
req = urllib.request.Request(
    f"https://api.github.com/search/issues?q={q}&sort=updated&order=desc&per_page=6",
    headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"},
)
data = json.load(urllib.request.urlopen(req))


def line(pr):
    repo = pr["repository_url"].split("/")[-1]
    title = re.sub(r"^\w+(\([^)]*\))?!?:\s*", "", pr["title"])  # drop "fix(scope): "
    return f'- <a href="{pr["html_url"]}">{repo}#{pr["number"]}</a> {title}'


block = "\n".join(line(p) for p in data["items"])
block += f'\n\n<a href="https://github.com/pulls?q=is%3Apr+author%3A{USER}+is%3Amerged+-user%3A{USER}">all {data["total_count"]} merged →</a>'
readme = open("README.md").read()
new = re.sub(r"(<!-- merged starts -->).*?(<!-- merged ends -->)", lambda m: m[1] + "\n" + block + "\n" + m[2], readme, flags=re.S)
assert new.count("<!-- merged starts -->") == 1, "markers missing"
open("README.md", "w").write(new)
