"""Draw a galaxy-style contribution stats card from GitHub's own data.

Counts every contribution GitHub shows on the profile, private ones included
when "Include private contributions" is on. Runs in the commit-blocks workflow.
"""
import datetime as dt, json, os, random, sys, urllib.request

USER = os.environ.get("GH_USER", "Maneeshk29")
OUT = sys.argv[1] if len(sys.argv) > 1 else "dist/galaxy-stats.svg"


def gql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]


def fetch_days():
    years = gql("query($u:String!){user(login:$u){contributionsCollection{contributionYears}}}", {"u": USER})
    years = years["user"]["contributionsCollection"]["contributionYears"]
    q = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){contributionsCollection(from:$f,to:$t){
      contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    days = {}
    for y in years:
        d = gql(q, {"u": USER, "f": f"{y}-01-01T00:00:00Z", "t": f"{y}-12-31T23:59:59Z"})
        for w in d["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for day in w["contributionDays"]:
                days[day["date"]] = day["contributionCount"]
    return days


def stats(days, today):
    dates = sorted(d for d in days if d <= today.isoformat())
    total = sum(days[d] for d in dates)
    year_ago = (today - dt.timedelta(days=364)).isoformat()
    last_year = sum(days[d] for d in dates if d >= year_ago)
    first = next((d for d in dates if days[d] > 0), None)
    longest, run, best_end = 0, 0, None
    for d in dates:
        run = run + 1 if days[d] > 0 else 0
        if run > longest:
            longest, best_end = run, d
    # current streak: today may still be empty, so start from yesterday then
    cur, day = 0, today
    if days.get(day.isoformat(), 0) == 0:
        day -= dt.timedelta(days=1)
    while days.get(day.isoformat(), 0) > 0:
        cur += 1
        day -= dt.timedelta(days=1)
    best_start = None
    if best_end:
        best_start = (dt.date.fromisoformat(best_end) - dt.timedelta(days=longest - 1)).isoformat()
    return dict(total=total, last_year=last_year, first=first, longest=longest,
                best_start=best_start, best_end=best_end, current=cur)


def fmt(d):
    return dt.date.fromisoformat(d).strftime("%b %-d, %Y") if d else "—"


def render(s, today):
    W, H = 880, 210
    rnd = random.Random(29)
    stars = "".join(
        f'<circle cx="{rnd.uniform(0,W):.1f}" cy="{rnd.uniform(0,H):.1f}" r="{rnd.uniform(.3,1.1):.2f}" fill="#fff" opacity="{rnd.uniform(.15,.6):.2f}"'
        + (f' class="t" style="animation-duration:{rnd.uniform(2.5,6):.1f}s;animation-delay:-{rnd.uniform(0,6):.1f}s"/>' if rnd.random() < .35 else "/>")
        for _ in range(70))
    F = "font-family=\"'Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif\""
    cols = [
        (f"{s['total']:,}", "All-time contributions", f"since {fmt(s['first'])}", "#E0E7FF"),
        (f"{s['last_year']:,}", "Last 12 months", "public + private", "#7DD3FC"),
        (f"{s['current']}", "Current streak", "days in a row", "#C4B5FD"),
        (f"{s['longest']}", "Longest streak", f"{fmt(s['best_start'])} – {fmt(s['best_end'])}" if s['best_end'] else "—", "#F0ABFC"),
    ]
    cw = W / 4
    body = ""
    for i, (num, label, sub, color) in enumerate(cols):
        x = cw * i + cw / 2
        body += f'<text x="{x:.0f}" y="92" text-anchor="middle" {F} font-size="38" font-weight="700" fill="{color}" filter="url(#g)">{num}</text>'
        body += f'<text x="{x:.0f}" y="124" text-anchor="middle" {F} font-size="14" font-weight="600" fill="#E2E8F0">{label}</text>'
        body += f'<text x="{x:.0f}" y="146" text-anchor="middle" {F} font-size="11.5" fill="#94A3B8">{sub}</text>'
        if i:
            body += f'<line x1="{cw*i:.0f}" y1="52" x2="{cw*i:.0f}" y2="156" stroke="#fff" stroke-opacity=".08"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>.t{{animation:tw ease-in-out infinite alternate}}@keyframes tw{{0%{{opacity:.1}}100%{{opacity:.8}}}}</style>
<defs>
<clipPath id="c"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="24"/></clipPath>
<filter id="b" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="45"/></filter>
<filter id="g" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="3" result="x"/><feComponentTransfer in="x" result="y"><feFuncA type="linear" slope=".4"/></feComponentTransfer><feMerge><feMergeNode in="y"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<linearGradient id="glass" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".1"/><stop offset=".5" stop-color="#fff" stop-opacity=".03"/><stop offset="1" stop-color="#fff" stop-opacity=".02"/></linearGradient>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".5"/><stop offset=".4" stop-color="#fff" stop-opacity=".1"/><stop offset="1" stop-color="#fff" stop-opacity=".25"/></linearGradient>
<linearGradient id="shine" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".2"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
</defs>
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="#05060B"/>
<circle cx="120" cy="20" r="120" fill="#6D28D9" opacity=".34" filter="url(#b)"/>
<circle cx="{W-110}" cy="{H}" r="120" fill="#0EA5E9" opacity=".26" filter="url(#b)"/>
<circle cx="{W/2:.0f}" cy="{H+40}" r="90" fill="#DB2777" opacity=".18" filter="url(#b)"/>
{stars}
<rect width="{W}" height="{H}" fill="url(#glass)"/>
<path d="M0 0 H{W} V48 Q{W*0.6:.0f} 84 0 60 Z" fill="url(#shine)" opacity=".5"/>
<text x="30" y="34" {F} font-size="12" font-weight="700" letter-spacing="2" fill="#A5B4FC">✦ COMMIT ORBIT</text>
<text x="{W-30}" y="34" text-anchor="end" {F} font-size="11.5" fill="#64748B">updated {today.strftime("%b %-d, %Y")}</text>
{body}
<text x="{W/2:.0f}" y="{H-22}" text-anchor="middle" {F} font-size="11" fill="#64748B">Counted from GitHub's contribution calendar, private contributions included</text>
</g>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="24" fill="none" stroke="url(#edge)" stroke-width="1.4"/>
</svg>'''


if __name__ == "__main__":
    today = dt.datetime.now(dt.timezone.utc).date()
    if os.environ.get("DEMO_DAYS"):
        days = json.load(open(os.environ["DEMO_DAYS"]))
    else:
        days = fetch_days()
    s = stats(days, today)
    print(s)
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    open(OUT, "w").write(render(s, today))
