"""Rewrites the upstream-PR block in README.md. Runs daily from .github/workflows/update.yml."""
import json, os, re, urllib.parse, urllib.request
from collections import Counter

USER = "AymanKhan9"
MERGED = f"author:{USER} is:pr is:merged"


def search(q, n=1, page=1):
    url = "https://api.github.com/search/issues?" + urllib.parse.urlencode({"q": q, "sort": "updated", "order": "desc", "per_page": n, "page": page})
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"})
    return json.load(urllib.request.urlopen(req))


latest = search(f"{MERGED} -user:{USER}", 4)
total = latest["total_count"]

# count merged PRs per upstream repo, so any new project shows up on its own
# ponytail: search API caps at 1000 results; fine until ~1000 merged PRs
per_repo = Counter()
for page in range(1, 11):
    items = search(f"{MERGED} -user:{USER}", 100, page)["items"]
    per_repo.update("/".join(i["repository_url"].split("/")[-2:]) for i in items)
    if len(items) < 100:
        break


def line(pr):
    repo = pr["repository_url"].split("/")[-1]
    title = re.sub(r"^\w+(\([^)]*\))?!?:\s*", "", pr["title"])  # drop "fix(scope): "
    return f'- [`{repo}#{pr["number"]}`]({pr["html_url"]}) — {title}'


def contributions():
    body = json.dumps({"query": f'{{user(login:"{USER}"){{contributionsCollection{{contributionCalendar{{totalContributions}}}}}}}}'}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body, {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"})
    return json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]


def badge(label, value, color, href):
    # static shields badge with the number baked in, so it can't rate-limit or break
    esc = lambda s: urllib.parse.quote(str(s).replace("-", "--").replace(" ", "_"), safe="")
    return f"[![{label}: {value}](https://img.shields.io/badge/{esc(label)}-{esc(value)}-{color}?style=flat-square)]({href})"


# public search page: github.com/pulls needs a login
all_url = "https://github.com/search?" + urllib.parse.urlencode({"q": f"is:pr author:{USER} is:merged -user:{USER}", "type": "pullrequests"})
pr_url = lambda repo: f"https://github.com/{repo}/pulls?q=" + urllib.parse.quote(f"is:pr author:{USER} is:merged")
badges = " ".join([
    badge("merged PRs upstream", total, "2ea043", all_url),
    *(badge(repo, f"{n} merged", "8957e5", pr_url(repo)) for repo, n in per_repo.most_common(3)),
    badge("contributions last year", contributions(), "0969da", f"https://github.com/{USER}"),
])
block = badges + "\n\nLatest merged:\n\n" + "\n".join(line(p) for p in latest["items"])
readme = open("README.md").read()
new = re.sub(r"(<!-- merged starts -->).*?(<!-- merged ends -->)", lambda m: m[1] + "\n" + block + "\n" + m[2], readme, flags=re.S)
assert new.count("<!-- merged starts -->") == 1, "markers missing"
open("README.md", "w").write(new)
