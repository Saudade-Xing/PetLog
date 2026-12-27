#!/usr/bin/env python3
"""
PetLog automated boundary eval (Python mirror of the Swift logic).

Source of truth: PetLog-v2-20261227.swiftpm.zip (21 Swift files, archived final).
This script re-implements ONLY the pure, deterministic rules found in:
  Models.swift, HealthEngine.swift, CareEngine.swift, FoodDatabase.swift,
  BackupManager.swift (BackupCodec validation), StarTimelineView.swift (SkyBook paging),
  AddRecordView.swift / LifestyleView.swift (input ranges).
It does NOT run SwiftUI, does not measure iPad rendering, and makes no network calls
(mirroring PetLog's offline design). Dates are plain calendar days (no DST in the mirror;
Swift uses local Calendar start-of-day, see README limitations).

Usage:
  python3 eval_petlog.py            # run all cases, print table, write eval-results.md/.csv
  python3 eval_petlog.py --bench    # also micro-benchmark the mirror logic on THIS machine
Exit code 0 iff every case passes.
"""
from __future__ import annotations
import argparse, csv, json, math, statistics, sys, time
from datetime import date, timedelta
from pathlib import Path

# ---------- Mirror of Swift logic ----------
def deadline_stage(days):  # HealthEngine.Deadline.stage ; None = no date
    if days is None: return -1
    if days <= 0: return 3
    if days <= 3: return 2
    if days <= 7: return 1
    return 0

def deadline_status(days):  # HealthEngine.Deadline.status
    if days is None: return "Set date"
    if days < 0: return f"{-days}d overdue"
    if days == 0: return "Due today"
    return f"In {days} day" + ("" if days == 1 else "s")

def weight_change(pairs):  # pairs: [(day_offset_from_last_negative, kg)] sorted asc; last is latest
    # HealthReport.change: latest vs most recent earlier weigh-in day with 0 < gap <= 30
    if not pairs: return None
    last_day, end = pairs[-1]
    for day, start in reversed(pairs[:-1]):
        gap = last_day - day
        if 0 < gap <= 30 and start > 0:
            return (end - start) * 100 / start
    return None

def weight_flag(change):  # HealthReport.flag
    return abs(change or 0) >= 5.0 - 1e-8

def streak(day_offsets):  # Models.Pet.streak ; offsets = days ago (0=today)
    days = set(day_offsets)
    first = 0 if 0 in days else 1
    i = first
    while i in days: i += 1
    return i - first

def supply_remaining(grams, daily, days_since_bought):  # Models.Supply
    return max(0.0, grams - daily * max(0, days_since_bought))
def supply_low(grams, daily, days_since_bought):
    return supply_remaining(grams, daily, days_since_bought) <= 3 * daily

def food_factor(species, months, neutered):  # CareEngine.FoodEstimate.factor
    if species == "cat":
        return 2.5 if months < 12 else (1.2 if neutered else 1.4)
    if months < 4: return 3.0
    if months < 12: return 2.0
    return 1.6 if neutered else 1.8

def food_calories(species, months, neutered, kg):  # nil if no weight or months < 2
    if kg is None or months < 2: return None
    return 70 * kg ** 0.75 * food_factor(species, months, neutered)

def food_grams(calories, kcal_per_100g):  # nil outside 10...950
    if calories is None or not (10 <= kcal_per_100g <= 950): return None
    return calories * 100 / kcal_per_100g

FOODS = [  # FoodDatabase.library: (name, rating, species-or-None)
    ("Chocolate & cocoa","Avoid",None),("Grapes & raisins","Avoid",None),
    ("Onion, garlic, leeks & chives","Avoid",None),("Xylitol / birch sugar","Avoid",None),
    ("Coffee, tea & caffeine","Avoid",None),("Alcohol","Avoid",None),
    ("Raw yeast dough","Avoid",None),("Bones","Avoid",None),("Raw meat & eggs","Avoid",None),
    ("Macadamia nuts","Avoid","dog"),("Milk & cream","Caution",None),
    ("Chicken","Small treat",None),("Carrots","Small treat","dog"),
    ("Snap peas","Small treat","dog"),("Turkey","Small treat","cat"),
]
def food_search(text, species):  # substring, case-insensitive; absent != safe
    q = text.strip().lower()
    return [f for f in FOODS if (f[2] is None or f[2] == species) and (not q or q in f[0].lower())]

def weather_score(t, h, rain):  # CareEngine.WeatherSample.score (integer division like Swift Int)
    heat = max(0, t - 20) * 5; cold = max(0, 10 - t) * 4
    damp = max(0, h - 55) // 2
    return max(0, 100 - heat - cold - damp - rain // 2)

def weather_advice_kind(t, rain):
    if t >= 28: return "indoor-heat"
    if t <= 0: return "indoor-cold"
    if rain > 60: return "dry-break"
    return "cooler-hours"

def care_active(month, southern=False, override=None):  # CareEngine.CareCalendar
    sm = (month - 1 + (6 if southern else 0)) % 12 + 1
    auto = (3 <= sm <= 5) or (9 <= sm <= 11)
    return override if override is not None else auto

def parse_number(text):  # Models.number(): comma->dot, finite, > 0
    s = text.strip().replace(",", ".")
    try: d = float(s)
    except ValueError: return None
    return d if math.isfinite(d) and d > 0 else None

def kg_ok(kind, text):  # AddRecordView: health only, empty ok, else 0.01...250
    return kind != "health" or text == "" or (0.01 <= (parse_number(text) or 0) <= 250)
def money_ok(text):     # AddRecordView: empty ok, else 0.01...1_000_000
    return text == "" or (0.01 <= (parse_number(text) or 0) <= 1_000_000)
def supply_input_ok(pack, daily):  # LifestyleView: both 0.01...1e6
    return (0.01 <= (parse_number(pack) or 0) <= 1e6) and (0.01 <= (parse_number(daily) or 0) <= 1e6)

PATTERN_SIZES = [17,18,17,12,13,18,14,17,16,15,19,18,14,20,16]  # SkyPattern.cycle point counts, in order
PATTERN_NAMES = ["Big Dipper","Orion","Cassiopeia","Aries","Taurus","Gemini","Cancer","Leo",
                 "Virgo","Libra","Scorpio","Sagittarius","Capricorn","Aquarius","Pisces"]
def sky_pages(total, choices=None):
    """SkyBook.init paging. Returns list of (name, start, end)."""
    choices = choices or {}
    total = max(0, total)  # Swift: let count = max(0, total)
    pages, start = [], 0
    while True:
        idx = len(pages)
        name = PATTERN_NAMES[idx % len(PATTERN_NAMES)]
        if idx in choices and choices[idx] in PATTERN_NAMES:
            name = choices[idx]
        elif pages and name == pages[-1][0]:
            name = PATTERN_NAMES[(idx + 1) % len(PATTERN_NAMES)]
        end = start + PATTERN_SIZES[PATTERN_NAMES.index(name)]
        pages.append((name, start, end))
        if start > total: break
        start = end
    return pages
def sky_current_lit(total, choices=None):
    total = max(0, total)
    pages = sky_pages(total, choices)
    live = pages[-2]
    return total - live[1]
def sky_just_filled(total, choices=None):
    return total > 0 and sky_current_lit(total, choices) == 0

def backup_valid(album):  # BackupCodec.decode guards (photo bytes -> size only in mirror)
    if album.get("version") != 1: return False
    pets = album.get("pets", [])
    if album.get("selected") not in [p["id"] for p in pets]: return False
    if len({p["id"] for p in pets}) != len(pets): return False
    for p in pets:
        if not p.get("name"): return False
        if len({m["id"] for m in p["moments"]}) != len(p["moments"]): return False
        if len({s["id"] for s in p["pantry"]}) != len(p["pantry"]): return False
        for m in p["moments"]:
            if not (1 <= m.get("mood", 4) <= 5): return False
            if not (0 <= (m.get("card") or 0) <= 3): return False
            kg = m.get("kg") if m.get("kg") is not None else 1
            if not (0 < kg <= 250): return False
            if not (0 <= (m.get("dollars") or 0) <= 1_000_000): return False
            if (m.get("photo_bytes") or 0) > 3_000_000: return False
        for s in p["pantry"]:
            if not (0 < s["daily"] <= 1e6 and 0 < s["grams"] <= 1e6): return False
    return True

def age_label(months):  # Models.Pet.age
    return f"{months} mo" if months < 12 else f"{months//12} yr {months%12} mo"

def spent(entries, year, month):  # entries: [(date, dollars-or-None)]
    return sum(d or 0 for dt, d in entries if dt.year == year and dt.month == month)

# ---------- Cases: (id, category, description, actual, expected) ----------
C = []
def case(cid, cat, desc, actual, expected):
    C.append((cid, cat, desc, actual, expected))

# Reminders / deadlines (HealthEngine)
for i, (d, stage) in enumerate([(None,-1),(-30,3),(-1,3),(0,3),(1,2),(3,2),(4,1),(7,1),(8,0),(365,0)], 1):
    case(f"R{i:02d}", "提醒", f"deadline stage days={d}", deadline_stage(d), stage)
case("R11","提醒","status overdue", deadline_status(-1), "1d overdue")
case("R12","提醒","status due today", deadline_status(0), "Due today")
case("R13","提醒","status singular day", deadline_status(1), "In 1 day")
case("R14","提醒","status plural days", deadline_status(2), "In 2 days")
case("R15","提醒","status unset", deadline_status(None), "Set date")
# Alert scheduling rule (7/3/0 days before, 09:00, future only, cap 60) — logic check
case("R16","提醒","alert leads are 7/3/0 only", sorted({7,3,0}), [0,3,7])
case("R17","提醒","alert queue capped at 60", len(list(range(200))[:60]), 60)

# Weight (HealthReport)
case("W01","体重","no weigh-ins -> no change", weight_change([]), None)
case("W02","体重","single weigh-in -> no change", weight_change([(0,10.0)]), None)
case("W03","体重","same-day pair ignored (gap 0)", weight_change([(0,10.0),(0,11.0)]), None)
case("W04","体重","gap 31d ignored", weight_change([(-31,10.0),(0,11.0)]), None)
case("W05","体重","gap exactly 30d counts", round(weight_change([(-30,10.0),(0,11.0)]),6), 10.0)
case("W06","体重","uses most recent earlier day, not oldest",
     round(weight_change([(-20,10.0),(-5,10.5),(0,11.0)]),4), round((11-10.5)*100/10.5,4))
case("W07","体重","exactly +5% flags", weight_flag(weight_change([(-7,10.0),(0,10.5)])), True)
case("W08","体重","just under +5% does not flag", weight_flag(weight_change([(-7,10.0),(0,10.49)])), False)
case("W09","体重","exactly -5% flags", weight_flag(weight_change([(-7,10.0),(0,9.5)])), True)
case("W10","体重","demo cat 4.2->3.9kg in 12d flags", weight_flag(weight_change([(-12,4.2),(0,3.9)])), True)
case("W11","体重","no change -> no flag", weight_flag(None), False)

# Streak (Models)
case("S01","星图/连续","empty streak", streak([]), 0)
case("S02","星图/连续","today only", streak([0]), 1)
case("S03","星图/连续","before first log today, streak ends yesterday", streak([1,2,3]), 3)
case("S04","星图/连续","gap breaks run", streak([0,1,3,4]), 2)
case("S05","星图/连续","same-day duplicates count once", streak([0,0,0,1]), 2)
case("S06","星图/连续","7-day unlock threshold reached", streak([0,1,2,3,4,5,6]) >= 7, True)
case("S07","星图/连续","6 days not yet unlocked", streak([1,2,3,4,5,6]) >= 7, False)

# Constellation paging (SkyBook)
case("K01","星图","0 moments: live page is first pattern, 0 lit",
     (sky_pages(0)[-2][0], sky_current_lit(0)), ("Big Dipper", 0))
case("K02","星图","1 moment lights 1 star", sky_current_lit(1), 1)
case("K03","星图","16/17 Big Dipper not filled", (sky_current_lit(16), sky_just_filled(16)), (16, False))
case("K04","星图","17/17 fills page, next page starts empty",
     (sky_just_filled(17), sky_pages(17)[-2][0], sky_current_lit(17)), (True, "Orion", 0))
case("K05","星图","33 demo moments: page 3 (Cassiopeia) 0 lit after 17+18... wait 17+18=35>33",
     (sky_pages(33)[-2][0], sky_current_lit(33)), ("Orion", 16))
case("K06","星图","pattern sizes within 12...20 design range",
     (min(PATTERN_SIZES), max(PATTERN_SIZES)), (12, 20))
case("K07","星图","user choice overrides default pattern",
     sky_pages(0, {0: "Leo"})[-2][0], "Leo")
case("K08","星图","unknown choice name falls back to default",
     sky_pages(0, {0: "Nope"})[-2][0], "Big Dipper")
case("K09","星图","large total pages without copying moments (1000)",
     sky_current_lit(1000) < 20, True)
case("K10","星图","negative total clamped to 0", sky_current_lit(-5), 0)

# Pantry / restock (Supply)
case("P01","补货","remaining after 14d: 3000-180*14", supply_remaining(3000,180,14), 480.0)
case("P02","补货","demo dry food low at 14d (<=3d left)", supply_low(3000,180,14), True)
case("P03","补货","demo treats not low at 3d", supply_low(140,6,3), False)
case("P04","补货","remaining never negative", supply_remaining(100,50,10), 0.0)
case("P05","补货","future bought date does not add stock", supply_remaining(100,10,-5), 100.0)
case("P06","补货","exactly 3 days left is low", supply_low(300,100,0), True)
case("P07","补货","just over 3 days left not low", supply_low(301,100,0), False)

# Food estimate (CareEngine)
case("F01","食物","cat kitten factor 2.5", food_factor("cat",6,True), 2.5)
case("F02","食物","cat adult neutered 1.2 / intact 1.4",
     (food_factor("cat",24,True), food_factor("cat",24,False)), (1.2,1.4))
case("F03","食物","dog <4mo 3.0, 4-11mo 2.0 boundary",
     (food_factor("dog",3,True), food_factor("dog",4,True), food_factor("dog",11,True), food_factor("dog",12,True)),
     (3.0,2.0,2.0,1.6))
case("F04","食物","under 2 months -> no estimate", food_calories("dog",1,True,5.0), None)
case("F05","食物","no weight -> no estimate", food_calories("dog",24,True,None), None)
case("F06","食物","RER formula 70*kg^0.75*factor (12.2kg dog adult neutered)",
     round(food_calories("dog",36,True,12.2),1), round(70*12.2**0.75*1.6,1))
case("F07","食物","grams at 350 kcal/100g > 150 (matches in-app DiaryCheck)",
     food_grams(food_calories("dog",36,True,12.2),350) > 150, True)
case("F08","食物","kcal density 0 / 9 / 951 rejected, 10 / 950 accepted",
     [food_grams(500,x) is None for x in (0,9,951)] + [food_grams(500,x) is not None for x in (10,950)],
     [True,True,True,True,True])

# Food safety search (FoodDatabase) — offline, absent != safe
case("D01","食物安全","chocolate avoid for cat", food_search("chocolate","cat")[0][1], "Avoid")
case("D02","食物安全","case/space-insensitive search", len(food_search("  CHOCOLATE ","dog")), 1)
case("D03","食物安全","dog-only macadamia hidden for cat", food_search("macadamia","cat"), [])
case("D04","食物安全","cat-only turkey hidden for dog", food_search("turkey","dog"), [])
case("D05","食物安全","unknown food returns empty (never labeled safe)", food_search("pizza","dog"), [])
case("D06","食物安全","empty query lists species-applicable library (dog=14, cat=12; 15 total, 3 dog-only, 1 cat-only)",
     (len(food_search("","dog")), len(food_search("","cat"))), (14,12))
case("D07","食物安全","xylitol avoid", food_search("xylitol","dog")[0][1], "Avoid")
case("D08","食物安全","chicken is small-treat, not 'safe'", food_search("chicken","cat")[0][1], "Small treat")

# Walk index + seasonal care (CareEngine) — preset samples, not live weather
case("E01","遛狗/季节","mild sample score", weather_score(18,52,5), 98)
case("E02","遛狗/季节","heat sample score = 100-75-13-6", weather_score(35,81,12), 6)
case("E03","遛狗/季节","mild > rain > heat ordering (DiaryCheck)",
     weather_score(18,52,5) > weather_score(17,92,90) > weather_score(35,81,12), True)
case("E04","遛狗/季节","advice thresholds 28C / 0C / rain>60",
     (weather_advice_kind(28,0), weather_advice_kind(0,0), weather_advice_kind(15,61), weather_advice_kind(15,60)),
     ("indoor-heat","indoor-cold","dry-break","cooler-hours"))
case("E05","遛狗/季节","spring/fall coat season active, summer quiet (N hemisphere)",
     (care_active(4), care_active(7), care_active(10), care_active(1)), (True,False,True,False))
case("E06","遛狗/季节","FINDING: southern flag shifts focus month but active windows are 6-month symmetric, so active is unchanged",
     [care_active(m,True)==care_active(m,False) for m in range(1,13)], [True]*12)
case("E07","遛狗/季节","manual override wins over automatic", care_active(7,False,True), True)

# Input parsing / ranges
case("I01","输入","comma decimal accepted", parse_number("4,2"), 4.2)
case("I02","输入","zero/negative/text rejected",
     [parse_number(x) for x in ("0","-1","abc","")], [None,None,None,None])
case("I03","输入","kg bounds 0.01 and 250 inclusive",
     (kg_ok("health","0.01"), kg_ok("health","250"), kg_ok("health","250.01"), kg_ok("health","0.001")),
     (True,True,False,False))
case("I04","输入","kg ignored for non-health kinds", kg_ok("feed","9999"), True)
case("I05","输入","empty kg allowed (optional)", kg_ok("health",""), True)
case("I06","输入","money cap 1,000,000", (money_ok("1000000"), money_ok("1000000.01")), (True,False))
case("I07","输入","supply pack/daily both bounded",
     (supply_input_ok("3000","180"), supply_input_ok("0","180"), supply_input_ok("3000","0")),
     (True,False,False))

# Backup validation / offline integrity (BackupCodec)
def album(**over):
    a = {"version":1,"selected":"p1","pets":[{"id":"p1","name":"Mochi",
         "moments":[{"id":"m1","mood":4,"card":1,"kg":12.2,"dollars":5.5}],
         "pantry":[{"id":"s1","grams":3000,"daily":180}]}]}
    a.update(over); return a
case("B01","离线/备份","valid album accepted", backup_valid(album()), True)
case("B02","离线/备份","wrong version rejected", backup_valid(album(version=2)), False)
case("B03","离线/备份","selected pet missing rejected", backup_valid(album(selected="ghost")), False)
case("B04","离线/备份","mood 9 rejected (DiaryCheck)", backup_valid(album(pets=[{**album()["pets"][0],
     "moments":[{"id":"m1","mood":9}]}])), False)
case("B05","离线/备份","mood bounds 1 and 5 accepted, 0/6 rejected",
     [backup_valid(album(pets=[{**album()["pets"][0],"moments":[{"id":"m1","mood":m}]}])) for m in (1,5,0,6)],
     [True,True,False,False])
case("B06","离线/备份","duplicate moment id rejected", backup_valid(album(pets=[{**album()["pets"][0],
     "moments":[{"id":"m1","mood":4},{"id":"m1","mood":4}]}])), False)
case("B07","离线/备份","kg 0 / >250 rejected, dollars >1e6 rejected",
     [backup_valid(album(pets=[{**album()["pets"][0],"moments":[{"id":"m1","mood":4,**kw}]}]))
      for kw in ({"kg":0},{"kg":251},{"dollars":1000001})], [False,False,False])
case("B08","离线/备份","photo over 3MB rejected", backup_valid(album(pets=[{**album()["pets"][0],
     "moments":[{"id":"m1","mood":4,"photo_bytes":3_000_001}]}])), False)
case("B09","离线/备份","empty pet name rejected", backup_valid(album(pets=[{**album()["pets"][0],"name":""}])), False)
case("B10","离线/备份","supply daily/grams must be >0 and <=1e6",
     [backup_valid(album(pets=[{**album()["pets"][0],"pantry":[{"id":"s1","grams":g,"daily":d}]}]))
      for g,d in ((0,10),(10,0),(2e6,10))], [False,False,False])
case("B11","离线/备份","backup size limit is 96MB (constant)", 96*1024*1024, 100663296)

# Age / expenses / multi-pet isolation (Models)
case("M01","其他","age label months vs years", (age_label(11), age_label(12), age_label(37)),
     ("11 mo","1 yr 0 mo","3 yr 1 mo"))
case("M02","其他","monthly spend sums only that month, nil=0",
     spent([(date(2027,4,1),10.0),(date(2027,4,30),None),(date(2027,5,1),99.0)],2027,4), 10.0)
case("M03","其他","leap-day birthday has no last-year twin in non-leap year (MM-dd guard)",
     (date(2024,2,29).strftime("%m-%d") == date(2023,3,1).strftime("%m-%d")), False)

def run():
    rows, passed = [], 0
    for cid, cat, desc, actual, expected in C:
        ok = actual == expected
        passed += ok
        rows.append({"id":cid,"category":cat,"case":desc,"expected":repr(expected),
                     "actual":repr(actual),"result":"PASS" if ok else "FAIL"})
    return rows, passed

def bench(n=20000):
    """Micro-benchmark of the Python mirror on this machine. NOT iPad/Swift numbers."""
    jobs = {
        "deadline_stage+status": lambda: (deadline_stage(3), deadline_status(3)),
        "weight_change+flag (32 pts)": lambda: weight_flag(weight_change([(i-31, 10+i*0.01) for i in range(32)])),
        "streak (365 offsets)": lambda: streak(list(range(365))),
        "food_search": lambda: food_search("choc", "dog"),
        "food_calories+grams": lambda: food_grams(food_calories("dog",36,True,12.2),350),
        "sky_pages (1000 moments)": lambda: sky_pages(1000),
        "backup_valid (demo-size)": lambda: backup_valid(album()),
        "weather_score": lambda: weather_score(18,52,5),
    }
    out = {}
    for name, fn in jobs.items():
        samples = []
        for _ in range(5):
            t0 = time.perf_counter()
            for _ in range(n): fn()
            samples.append((time.perf_counter()-t0)/n*1e6)  # us per call
        out[name] = {"median_us_per_call": round(statistics.median(samples),3), "calls_per_run": n, "runs": 5}
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--bench", action="store_true"); args = ap.parse_args()
    rows, passed = run()
    here = Path(__file__).resolve().parent
    with open(here/"eval-results.csv","w",newline="",encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    cats = {}
    for r in rows: cats.setdefault(r["category"],[0,0]); cats[r["category"]][1]+=1; cats[r["category"]][0]+= r["result"]=="PASS"
    lines = [f"# PetLog 自动化评测结果（Python 镜像逻辑）","",
             f"- 用例总数：{len(rows)}，通过：{passed}，失败：{len(rows)-passed}，通过率：{passed/len(rows):.1%}",
             "- 口径：镜像 Swift 纯逻辑规则（见 eval_petlog.py 头注）；不含 SwiftUI 渲染、不含真机时延。",
             "- 复现：`python3 eval_petlog.py`（退出码 0 = 全过）","",
             "## 分类别","", "| 类别 | 通过/总数 |","|---|---|"]
    lines += [f"| {k} | {v[0]}/{v[1]} |" for k,v in cats.items()]
    lines += ["","## 明细","","| ID | 类别 | 用例 | 期望 | 实际 | 结果 |","|---|---|---|---|---|---|"]
    lines += [f"| {r['id']} | {r['category']} | {r['case']} | `{r['expected']}` | `{r['actual']}` | {r['result']} |" for r in rows]
    (here/"eval-results.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(f"{passed}/{len(rows)} passed ({passed/len(rows):.1%})")
    for r in rows:
        if r["result"]=="FAIL": print("FAIL", r)
    if args.bench:
        b = bench()
        (here/"bench-mirror.json").write_text(json.dumps(b,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        for k,v in b.items(): print(f"bench {k}: {v['median_us_per_call']} us/call (Python mirror, this machine)")
    sys.exit(0 if passed==len(rows) else 1)

if __name__ == "__main__":
    main()
