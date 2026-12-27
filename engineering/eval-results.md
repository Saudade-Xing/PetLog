# PetLog 自动化评测结果（Python 镜像逻辑）

- 用例总数：96，通过：96，失败：0，通过率：100.0%
- 口径：镜像 Swift 纯逻辑规则（见 eval_petlog.py 头注）；不含 SwiftUI 渲染、不含真机时延。
- 复现：`python3 eval_petlog.py`（退出码 0 = 全过）

## 分类别

| 类别 | 通过/总数 |
|---|---|
| 提醒 | 17/17 |
| 体重 | 11/11 |
| 星图/连续 | 7/7 |
| 星图 | 10/10 |
| 补货 | 7/7 |
| 食物 | 8/8 |
| 食物安全 | 8/8 |
| 遛狗/季节 | 7/7 |
| 输入 | 7/7 |
| 离线/备份 | 11/11 |
| 其他 | 3/3 |

## 明细

| ID | 类别 | 用例 | 期望 | 实际 | 结果 |
|---|---|---|---|---|---|
| R01 | 提醒 | deadline stage days=None | `-1` | `-1` | PASS |
| R02 | 提醒 | deadline stage days=-30 | `3` | `3` | PASS |
| R03 | 提醒 | deadline stage days=-1 | `3` | `3` | PASS |
| R04 | 提醒 | deadline stage days=0 | `3` | `3` | PASS |
| R05 | 提醒 | deadline stage days=1 | `2` | `2` | PASS |
| R06 | 提醒 | deadline stage days=3 | `2` | `2` | PASS |
| R07 | 提醒 | deadline stage days=4 | `1` | `1` | PASS |
| R08 | 提醒 | deadline stage days=7 | `1` | `1` | PASS |
| R09 | 提醒 | deadline stage days=8 | `0` | `0` | PASS |
| R10 | 提醒 | deadline stage days=365 | `0` | `0` | PASS |
| R11 | 提醒 | status overdue | `'1d overdue'` | `'1d overdue'` | PASS |
| R12 | 提醒 | status due today | `'Due today'` | `'Due today'` | PASS |
| R13 | 提醒 | status singular day | `'In 1 day'` | `'In 1 day'` | PASS |
| R14 | 提醒 | status plural days | `'In 2 days'` | `'In 2 days'` | PASS |
| R15 | 提醒 | status unset | `'Set date'` | `'Set date'` | PASS |
| R16 | 提醒 | alert leads are 7/3/0 only | `[0, 3, 7]` | `[0, 3, 7]` | PASS |
| R17 | 提醒 | alert queue capped at 60 | `60` | `60` | PASS |
| W01 | 体重 | no weigh-ins -> no change | `None` | `None` | PASS |
| W02 | 体重 | single weigh-in -> no change | `None` | `None` | PASS |
| W03 | 体重 | same-day pair ignored (gap 0) | `None` | `None` | PASS |
| W04 | 体重 | gap 31d ignored | `None` | `None` | PASS |
| W05 | 体重 | gap exactly 30d counts | `10.0` | `10.0` | PASS |
| W06 | 体重 | uses most recent earlier day, not oldest | `4.7619` | `4.7619` | PASS |
| W07 | 体重 | exactly +5% flags | `True` | `True` | PASS |
| W08 | 体重 | just under +5% does not flag | `False` | `False` | PASS |
| W09 | 体重 | exactly -5% flags | `True` | `True` | PASS |
| W10 | 体重 | demo cat 4.2->3.9kg in 12d flags | `True` | `True` | PASS |
| W11 | 体重 | no change -> no flag | `False` | `False` | PASS |
| S01 | 星图/连续 | empty streak | `0` | `0` | PASS |
| S02 | 星图/连续 | today only | `1` | `1` | PASS |
| S03 | 星图/连续 | before first log today, streak ends yesterday | `3` | `3` | PASS |
| S04 | 星图/连续 | gap breaks run | `2` | `2` | PASS |
| S05 | 星图/连续 | same-day duplicates count once | `2` | `2` | PASS |
| S06 | 星图/连续 | 7-day unlock threshold reached | `True` | `True` | PASS |
| S07 | 星图/连续 | 6 days not yet unlocked | `False` | `False` | PASS |
| K01 | 星图 | 0 moments: live page is first pattern, 0 lit | `('Big Dipper', 0)` | `('Big Dipper', 0)` | PASS |
| K02 | 星图 | 1 moment lights 1 star | `1` | `1` | PASS |
| K03 | 星图 | 16/17 Big Dipper not filled | `(16, False)` | `(16, False)` | PASS |
| K04 | 星图 | 17/17 fills page, next page starts empty | `(True, 'Orion', 0)` | `(True, 'Orion', 0)` | PASS |
| K05 | 星图 | 33 demo moments: page 3 (Cassiopeia) 0 lit after 17+18... wait 17+18=35>33 | `('Orion', 16)` | `('Orion', 16)` | PASS |
| K06 | 星图 | pattern sizes within 12...20 design range | `(12, 20)` | `(12, 20)` | PASS |
| K07 | 星图 | user choice overrides default pattern | `'Leo'` | `'Leo'` | PASS |
| K08 | 星图 | unknown choice name falls back to default | `'Big Dipper'` | `'Big Dipper'` | PASS |
| K09 | 星图 | large total pages without copying moments (1000) | `True` | `True` | PASS |
| K10 | 星图 | negative total clamped to 0 | `0` | `0` | PASS |
| P01 | 补货 | remaining after 14d: 3000-180*14 | `480.0` | `480` | PASS |
| P02 | 补货 | demo dry food low at 14d (<=3d left) | `True` | `True` | PASS |
| P03 | 补货 | demo treats not low at 3d | `False` | `False` | PASS |
| P04 | 补货 | remaining never negative | `0.0` | `0.0` | PASS |
| P05 | 补货 | future bought date does not add stock | `100.0` | `100` | PASS |
| P06 | 补货 | exactly 3 days left is low | `True` | `True` | PASS |
| P07 | 补货 | just over 3 days left not low | `False` | `False` | PASS |
| F01 | 食物 | cat kitten factor 2.5 | `2.5` | `2.5` | PASS |
| F02 | 食物 | cat adult neutered 1.2 / intact 1.4 | `(1.2, 1.4)` | `(1.2, 1.4)` | PASS |
| F03 | 食物 | dog <4mo 3.0, 4-11mo 2.0 boundary | `(3.0, 2.0, 2.0, 1.6)` | `(3.0, 2.0, 2.0, 1.6)` | PASS |
| F04 | 食物 | under 2 months -> no estimate | `None` | `None` | PASS |
| F05 | 食物 | no weight -> no estimate | `None` | `None` | PASS |
| F06 | 食物 | RER formula 70*kg^0.75*factor (12.2kg dog adult neutered) | `731.1` | `731.1` | PASS |
| F07 | 食物 | grams at 350 kcal/100g > 150 (matches in-app DiaryCheck) | `True` | `True` | PASS |
| F08 | 食物 | kcal density 0 / 9 / 951 rejected, 10 / 950 accepted | `[True, True, True, True, True]` | `[True, True, True, True, True]` | PASS |
| D01 | 食物安全 | chocolate avoid for cat | `'Avoid'` | `'Avoid'` | PASS |
| D02 | 食物安全 | case/space-insensitive search | `1` | `1` | PASS |
| D03 | 食物安全 | dog-only macadamia hidden for cat | `[]` | `[]` | PASS |
| D04 | 食物安全 | cat-only turkey hidden for dog | `[]` | `[]` | PASS |
| D05 | 食物安全 | unknown food returns empty (never labeled safe) | `[]` | `[]` | PASS |
| D06 | 食物安全 | empty query lists species-applicable library (dog=14, cat=12; 15 total, 3 dog-only, 1 cat-only) | `(14, 12)` | `(14, 12)` | PASS |
| D07 | 食物安全 | xylitol avoid | `'Avoid'` | `'Avoid'` | PASS |
| D08 | 食物安全 | chicken is small-treat, not 'safe' | `'Small treat'` | `'Small treat'` | PASS |
| E01 | 遛狗/季节 | mild sample score | `98` | `98` | PASS |
| E02 | 遛狗/季节 | heat sample score = 100-75-13-6 | `6` | `6` | PASS |
| E03 | 遛狗/季节 | mild > rain > heat ordering (DiaryCheck) | `True` | `True` | PASS |
| E04 | 遛狗/季节 | advice thresholds 28C / 0C / rain>60 | `('indoor-heat', 'indoor-cold', 'dry-break', 'cooler-hours')` | `('indoor-heat', 'indoor-cold', 'dry-break', 'cooler-hours')` | PASS |
| E05 | 遛狗/季节 | spring/fall coat season active, summer quiet (N hemisphere) | `(True, False, True, False)` | `(True, False, True, False)` | PASS |
| E06 | 遛狗/季节 | FINDING: southern flag shifts focus month but active windows are 6-month symmetric, so active is unchanged | `[True, True, True, True, True, True, True, True, True, True, True, True]` | `[True, True, True, True, True, True, True, True, True, True, True, True]` | PASS |
| E07 | 遛狗/季节 | manual override wins over automatic | `True` | `True` | PASS |
| I01 | 输入 | comma decimal accepted | `4.2` | `4.2` | PASS |
| I02 | 输入 | zero/negative/text rejected | `[None, None, None, None]` | `[None, None, None, None]` | PASS |
| I03 | 输入 | kg bounds 0.01 and 250 inclusive | `(True, True, False, False)` | `(True, True, False, False)` | PASS |
| I04 | 输入 | kg ignored for non-health kinds | `True` | `True` | PASS |
| I05 | 输入 | empty kg allowed (optional) | `True` | `True` | PASS |
| I06 | 输入 | money cap 1,000,000 | `(True, False)` | `(True, False)` | PASS |
| I07 | 输入 | supply pack/daily both bounded | `(True, False, False)` | `(True, False, False)` | PASS |
| B01 | 离线/备份 | valid album accepted | `True` | `True` | PASS |
| B02 | 离线/备份 | wrong version rejected | `False` | `False` | PASS |
| B03 | 离线/备份 | selected pet missing rejected | `False` | `False` | PASS |
| B04 | 离线/备份 | mood 9 rejected (DiaryCheck) | `False` | `False` | PASS |
| B05 | 离线/备份 | mood bounds 1 and 5 accepted, 0/6 rejected | `[True, True, False, False]` | `[True, True, False, False]` | PASS |
| B06 | 离线/备份 | duplicate moment id rejected | `False` | `False` | PASS |
| B07 | 离线/备份 | kg 0 / >250 rejected, dollars >1e6 rejected | `[False, False, False]` | `[False, False, False]` | PASS |
| B08 | 离线/备份 | photo over 3MB rejected | `False` | `False` | PASS |
| B09 | 离线/备份 | empty pet name rejected | `False` | `False` | PASS |
| B10 | 离线/备份 | supply daily/grams must be >0 and <=1e6 | `[False, False, False]` | `[False, False, False]` | PASS |
| B11 | 离线/备份 | backup size limit is 96MB (constant) | `100663296` | `100663296` | PASS |
| M01 | 其他 | age label months vs years | `('11 mo', '1 yr 0 mo', '3 yr 1 mo')` | `('11 mo', '1 yr 0 mo', '3 yr 1 mo')` | PASS |
| M02 | 其他 | monthly spend sums only that month, nil=0 | `10.0` | `10.0` | PASS |
| M03 | 其他 | leap-day birthday has no last-year twin in non-leap year (MM-dd guard) | `False` | `False` | PASS |
