"""Rewrites the upstream-PR block in README.md. Runs daily from .github/workflows/update.yml."""
import json, os, re, urllib.parse, urllib.request

USER = "AymanKhan9"
MERGED = f"author:{USER} is:pr is:merged"


def search(q, n=1):
    url = "https://api.github.com/search/issues?" + urllib.parse.urlencode({"q": q, "sort": "updated", "order": "desc", "per_page": n})
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"})
    return json.load(urllib.request.urlopen(req))


def link(repo, label):
    q = urllib.parse.quote(f"is:pr author:{USER} is:merged")
    return f"[{label}](https://github.com/{repo}/pulls?q={q})"


latest = search(f"{MERGED} -user:{USER}", 4)
t3 = search(f"{MERGED} repo:pingdotgg/t3code")["total_count"]
orca = search(f"{MERGED} repo:stablyai/orca")["total_count"]
total = latest["total_count"]


def line(pr):
    repo = pr["repository_url"].split("/")[-1]
    title = re.sub(r"^\w+(\([^)]*\))?!?:\s*", "", pr["title"])  # drop "fix(scope): "
    return f'- [`{repo}#{pr["number"]}`]({pr["html_url"]}) — {title}'


# public search page: github.com/pulls needs a login
all_url = "https://github.com/search?" + urllib.parse.urlencode({"q": f"is:pr author:{USER} is:merged -user:{USER}", "type": "pullrequests"})
block = (
    f"[{total} merged pull requests]({all_url}) upstream, including {t3} in {link('pingdotgg/t3code', 'pingdotgg/t3code')} "
    f"and {orca} in {link('stablyai/orca', 'stablyai/orca')}. Latest:\n\n"
    + "\n".join(line(p) for p in latest["items"])
)
readme = open("README.md").read()
new = re.sub(r"(<!-- merged starts -->).*?(<!-- merged ends -->)", lambda m: m[1] + "\n" + block + "\n" + m[2], readme, flags=re.S)
assert new.count("<!-- merged starts -->") == 1, "markers missing"
open("README.md", "w").write(new)
