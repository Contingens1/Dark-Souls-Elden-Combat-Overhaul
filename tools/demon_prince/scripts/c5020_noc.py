"""Night build 2026-12-24: the second phase gets its pictures. Every picture that hurts rides on the bullet that hurts, so both are always in the same place.
Bullet chains follow the DS3 rows (gemini/demon_prince_efekty/work/ds3_c5020_bullets.json); what differs from DS3 is marked OURS with the reason."""
FX = dict(laser_charge=200000500, laser_mouth=200000501, laser_beam=200000502, laser_ground=200000503, hand_fire=200000512, orb=200000513, orb_shot=200000514, orb_hit=200000515,
          meteor_mouth=200000521, meteor=200000522, meteor_hit=200000523, smoulder=200000525, rise_blast=200000526, charge_short=200000527, mouth_short=200000528, wave=200000529,
          laser_blast=200000530, laser_lance=200000535, glob=200000531, glob_wait=200000532, ground_fire=200000533, glob_blast=200000534)
STILL = {"dist": 0.0, "shootInterval": 0.0, "gravityInRange": 0.0, "gravityOutRange": 0.0, "initVellocity": 0.0, "maxVellocity": 0.0, "minVellocity": 0.0, "numShoot": 1, "homingAngle": 0, "shootAngle": 0,
         "shootAngleInterval": 0, "shootAngleXZ": 0, "lockShootLimitAng": 0, "EmittePosType": 0, "isPenetrate": 1, "isPenetrateMap": 1, "isUseSharedHitList": 1, "sfxId_Hit": -1, "sfxId_Flick": -1, "HitBulletID": -1, "spreadTime": 0.0, "hitRadiusMax": -1.0}
NONE = {"atkId_Bullet": 0, "sfxId_Bullet": -1, "sfxId_Hit": -1, "sfxId_Flick": -1}
# The orb rises from the hand and slows down (DS3: helper c5022 floats up over 4 s; path measured on the video only roughly: GUESS).
RISE = {"dist": 60.0, "shootInterval": 0.0, "gravityInRange": 0.0, "gravityOutRange": 0.0, "initVellocity": 2.8, "accelInRange": -0.6, "accelOutRange": -0.6, "maxVellocity": 2.8, "minVellocity": 0.15, "accelTime": 0.0,
        "numShoot": 1, "homingAngle": 0, "shootAngle": 0, "shootAngleInterval": 0, "shootAngleXZ": 90, "lockShootLimitAng": 0, "EmittePosType": 0, "isPenetrate": 1, "isPenetrateMap": 1, "sfxId_Hit": -1, "sfxId_Flick": -1}
AIM = 0.25   # life of the aimer 502067
OVERRIDE = {
    # OURS: the ground fire hurts 0.25 s instead of 1.4 s and 1.2 m instead of 1.5 m, otherwise one roll cannot cross the burning line.
    # The beam is the trail of the bullets that hurt; one hit per pass (shared list, 1.5 s; two passes = two hits, checked in the lab).
    502000: {"sfxId_Bullet": FX["laser_beam"], "HitBulletID": 502001, "initVellocity": 280.0, "maxVellocity": 280.0, "minVellocity": 280.0, "shootInterval": 0.05, "life": 0.6, "isUseSharedHitList": 1, "dmgHitRecordLifeTime": 1.5},
    502001: {"atkId_Bullet": 502055, "sfxId_Bullet": FX["laser_ground"], "life": 0.25, "hitRadius": 1.20, "hitRadiusMax": 1.20, "isUseSharedHitList": 1, "dmgHitRecordLifeTime": 1.0},
    # OURS: radius 0.75 like the sweep and like the picture (1.5 m wide); the port had 0.95. DS3: a ray of 0.1 m and a burst of 1.5 m on the floor.
    # Reach: read from the DS3 files (narz/promien_ds3.py): the mouth points at the floor 14-21 m ahead, 5020140 could fly 50 m; the leap 3025 is 30 m there too. Nothing to change.
    502003: {"hitRadius": 0.75, "sfxId_Bullet": FX["laser_lance"], "HitBulletID": 502004, "initVellocity": 280.0, "maxVellocity": 280.0, "minVellocity": 280.0, "life": 0.6, "isUseSharedHitList": 1, "dmgHitRecordLifeTime": 1.5},
    502010: {**RISE, "atkId_Bullet": 502042, "sfxId_Bullet": FX["orb"], "life": 11.75, "hitRadius": 0.9, "dmgHitRecordLifeTime": 1.5, "HitBulletID": -1},
    # Meteors: thrown up from the raised mouth, then they fall on the player (DS3 5021100 -> 5021102 -> 5021103).
    502012: {**NONE, "sfxId_Bullet": FX["orb_shot"], "HitBulletID": 502017, "life": 1.30, "dist": 60.0, "shootInterval": 0.0, "gravityInRange": 14.0, "gravityOutRange": 14.0, "initVellocity": 26.0, "maxVellocity": 26.0, "minVellocity": 5.0,
             "hitRadius": 0.1, "numShoot": 1, "homingAngle": 0, "shootAngle": 10, "shootAngleInterval": 0, "shootAngleXZ": 76, "lockShootLimitAng": 0, "isPenetrate": 1, "isPenetrateMap": 1},
    502013: {**NONE, "sfxId_Bullet": FX["orb_shot"], "HitBulletID": 502019, "life": 1.05, "dist": 60.0, "shootInterval": 0.0, "gravityInRange": 14.0, "gravityOutRange": 14.0, "initVellocity": 26.0, "maxVellocity": 26.0, "minVellocity": 5.0,
             "hitRadius": 0.1, "numShoot": 1, "homingAngle": 0, "shootAngle": 130, "shootAngleInterval": 0, "shootAngleXZ": 70, "lockShootLimitAng": 0, "isPenetrate": 1, "isPenetrateMap": 1},
    502015: {**NONE, "sfxId_Bullet": FX["orb_shot"], "HitBulletID": 502018, "life": 1.45, "dist": 60.0, "shootInterval": 0.0, "gravityInRange": 14.0, "gravityOutRange": 14.0, "initVellocity": 26.0, "maxVellocity": 26.0, "minVellocity": 5.0,
             "hitRadius": 0.1, "numShoot": 1, "homingAngle": 0, "shootAngle": -110, "shootAngleInterval": 0, "shootAngleXZ": 80, "lockShootLimitAng": 0, "isPenetrate": 1, "isPenetrateMap": 1, "EmittePosType": 0},
    # OURS: DS3 grows 2.0 -> 3.8 m over 0.7 s; a fair blast (fale_i_wybuchy.md) is over in 0.25 s.
    502014: {"sfxId_Bullet": FX["meteor_hit"], "life": 0.25, "hitRadius": 1.5, "hitRadiusMax": 3.2, "spreadTime": 0.20, "isUseSharedHitList": 1, "dmgHitRecordLifeTime": 1.0},
    # Slams: DS3 has 0.3 s, 4.5 m, grown in 0.15 s (5020191 / 5020206); here only the 0.15 s of growth, because the body hit starts 0.17 s earlier (3022) and one roll protects 0.43 s.
    # With 0.25 s the danger lasted 2.33-2.75 s of 3022 = 0.42 s, no margin: in the fight a roll that passed the claw was hit by the ring (-423 at +2.755).
    # Lab: a standing player is hit at 5 m, not at 6 m (at 6 m only with a longer life); the flames of the picture end before 6 m too. spreadTime 0.12 changed nothing.
    502025: {"life": 0.15, "hitRadius": 2.0, "hitRadiusMax": 4.5, "spreadTime": 0.15},
    502026: {"sfxId_Bullet": FX["wave"], "sfxId_Hit": FX["orb_hit"]},
}
ROCK = {"atkId_Bullet": 0, "sfxId_Bullet": FX["meteor"], "sfxId_Hit": -1, "sfxId_Flick": -1, "HitBulletID": 502014, "life": 8.0, "dist": 300.0, "shootInterval": 0.0, "gravityInRange": 0.0, "gravityOutRange": 0.0,
        "hormingStopRange": 5.0, "initVellocity": 4.0, "accelInRange": 20.0, "accelOutRange": 28.0, "maxVellocity": 22.0, "minVellocity": 4.0, "accelTime": 1.2, "homingBeginDist": 0.6, "hitRadius": 1.0, "hitRadiusMax": -1.0, "spreadTime": 0.0,
        "hormingOffsetRange": 8.0, "dmgHitRecordLifeTime": 1.0, "numShoot": 1, "homingAngle": 50, "shootAngle": 0, "shootAngleInterval": 0, "shootAngleXZ": 0, "lockShootLimitAng": 180, "EmittePosType": 0, "isPenetrate": 0, "isPenetrateMap": 0, "isUseSharedHitList": 0}
# id: (judge, name, template, fields)
NEW = {
    502004: (None, "laser_final_blast", 6310, {**STILL, "atkId_Bullet": 502041, "sfxId_Bullet": FX["laser_blast"], "life": 0.30, "hitRadius": 1.8, "hitRadiusMax": 2.6, "spreadTime": 0.2, "dmgHitRecordLifeTime": 1.0}),
    # Homing stops 5 m away, scatter 8 m, both from DS3. Tried 9 / 12 m: in two fights 0 and 1 of 12 fell where the player could see them (before: 5 hits of 12), the special attack vanished.
    # OURS: the falling rock itself does not hurt, its burst does: otherwise one meteor hit twice (0.02-0.04 s apart in the fight).
    # The fall has two legs (OURS). The west side of the south edge lies under rock (ceiling 26 m, a ledge 7-13 m); the rocks climb to 31 m, so there they burst on the ceiling, 12-23 m from the player (12-25: 0 hits in three series, in the middle of the arena 9 in one).
    # The first leg passes through the map, the second one (502069) is the old rock again. Path, speed and homing stay. The first leg ends when the rock is on its way down and below the ceiling: one row per throw, times from salwa/met3.txt and met4.txt
    # (the rocks of 502012 land after 3.0-4.1 s, of 502015 after 3.7-5.0, of 502013 after 4.7).
    **{i: (None, n, 6300, {**ROCK, "life": t, "HitBulletID": 502069, "isPenetrate": 1, "isPenetrateMap": 1}) for i, n, t in ((502017, "meteor_fall", 2.4), (502018, "meteor_fall_015", 3.5), (502019, "meteor_fall_013", 3.2))},
    502069: (None, "meteor_fall_end", 6300, {**ROCK, "initVellocity": 22.0, "accelInRange": 0.0, "accelOutRange": 0.0, "minVellocity": 22.0, "accelTime": 0.0, "homingBeginDist": 0.0}),
    # The volleys of the hanging orbs. A bullet made by HitBulletID starts in the flight direction of its parent, and the fuses (below) fly straight up: until 12-25 all comets went into the sky (0 hits in more than 10 fights).
    # So each fuse ends in an aimer: almost still, invisible, it turns to the player within its short life, and the comets start where it points. DS3: helper c5022 turns to the player and shoots 5022750-773.
    # homingAngle is degrees per second: 720 * 0.25 = 180, enough from straight up to straight down. Life and speed: GUESS (as short and as still as possible).
    502067: (None, "orb_aim", 6300, {**NONE, "HitBulletID": 502066, "life": AIM, "dist": 60.0, "shootInterval": 0.0, "gravityInRange": 0.0, "gravityOutRange": 0.0, "initVellocity": 0.3, "accelInRange": 0.0, "accelOutRange": 0.0, "maxVellocity": 0.3, "minVellocity": 0.3,
             "accelTime": 0.0, "hormingStopRange": 0.0, "homingBeginDist": 0.0, "hormingOffsetRange": 0.0, "hitRadius": 0.1, "hitRadiusMax": -1.0, "spreadTime": 0.0, "numShoot": 1, "homingAngle": 720, "shootAngle": 0, "shootAngleInterval": 0, "shootAngleXZ": 0,
             "lockShootLimitAng": 180, "EmittePosType": 0, "isPenetrate": 1, "isPenetrateMap": 1, "isUseSharedHitList": 0}),
    # DS3 5022750: four comets, 22 m/s, radius 0.5, homing 2-11 deg/s, stops 1 m away, aims up to 2 m beside the player, one hit per volley (shared list, 1.5 s).
    # OURS: no gravity and no lift. DS3 picks one of three arcs by distance (up to 16 m, 16-24 m, farther), a DSR bullet cannot; a straight line is right at every distance.
    # OURS: a fixed fan -4 -1 2 5 instead of DS3's random +-8 deg (DSR has no random angle); one comet always goes almost straight at the player.
    502066: (None, "orb_volley", 6300, {"atkId_Bullet": 502056, "sfxId_Bullet": FX["orb_shot"], "sfxId_Hit": FX["orb_hit"], "sfxId_Flick": -1, "HitBulletID": -1, "life": 4.0, "dist": 60.0, "shootInterval": 0.0, "gravityInRange": 0.0, "gravityOutRange": 0.0,
             "hormingStopRange": 1.0, "initVellocity": 22.0, "maxVellocity": 22.0, "minVellocity": 22.0, "hitRadius": 0.5, "hitRadiusMax": -1.0, "spreadTime": 0.0, "hormingOffsetRange": 2.0, "dmgHitRecordLifeTime": 1.5, "numShoot": 4, "homingAngle": 6,
             "shootAngle": -4, "shootAngleInterval": 3, "shootAngleXZ": 0, "lockShootLimitAng": 180, "EmittePosType": 0, "isPenetrate": 0, "isPenetrateMap": 0, "isUseSharedHitList": 1}),
    # 3026, the opening leap: three globs from the hand, they lie glowing, then burst (DS3 5020240 -> 242 -> 244)
    502070: (436, "leap_globs", 6300, {"atkId_Bullet": 502048, "sfxId_Bullet": FX["glob"], "sfxId_Hit": -1, "sfxId_Flick": -1, "HitBulletID": 502071, "life": 6.0, "dist": 60.0, "shootInterval": 0.0, "gravityInRange": 7.0, "gravityOutRange": 7.0,
             "initVellocity": 17.0, "maxVellocity": 17.0, "minVellocity": 10.0, "hitRadius": 0.6, "hitRadiusMax": -1.0, "spreadTime": 0.0, "dmgHitRecordLifeTime": 1.0, "numShoot": 3, "homingAngle": 0, "shootAngle": -20, "shootAngleInterval": 20,
             "shootAngleXZ": 12, "lockShootLimitAng": 40, "EmittePosType": 0, "isPenetrate": 1, "isPenetrateMap": 0, "isUseSharedHitList": 1}),
    502071: (None, "leap_glob_wait", 6310, {**STILL, **NONE, "sfxId_Bullet": FX["glob_wait"], "life": 1.10, "hitRadius": 0.1, "HitBulletID": 502072}),
    502072: (None, "leap_glob_blast", 6310, {**STILL, "atkId_Bullet": 502047, "sfxId_Bullet": FX["glob_blast"], "life": 0.25, "hitRadius": 2.0, "hitRadiusMax": 4.5, "spreadTime": 0.20, "dmgHitRecordLifeTime": 1.0}),
    # 3025, the back leap: a gust to the floor and a fan of fire along it (DS3 5020250 -> 5020251, nine tongues)
    502073: (437, "gust_down", 6300, {**NONE, "HitBulletID": 502074, "life": 2.0, "dist": 60.0, "shootInterval": 0.0, "gravityInRange": 0.0, "gravityOutRange": 0.0, "initVellocity": 40.0, "maxVellocity": 40.0, "minVellocity": 40.0, "hitRadius": 0.2, "hitRadiusMax": -1.0,
             "spreadTime": 0.0, "numShoot": 1, "homingAngle": 0, "shootAngle": 0, "shootAngleInterval": 0, "shootAngleXZ": -35, "lockShootLimitAng": 0, "EmittePosType": 0, "isPenetrate": 1, "isPenetrateMap": 0, "isUseSharedHitList": 1}),
    502074: (None, "gust_fan", 6300, {"atkId_Bullet": 502048, "sfxId_Bullet": FX["wave"], "sfxId_Hit": -1, "sfxId_Flick": -1, "HitBulletID": -1, "life": 0.80, "dist": 60.0, "shootInterval": 0.0, "gravityInRange": 6.0, "gravityOutRange": 6.0,
             "initVellocity": 22.0, "maxVellocity": 22.0, "minVellocity": 22.0, "hitRadius": 0.8, "hitRadiusMax": 1.6, "spreadTime": 0.8, "dmgHitRecordLifeTime": 2.0, "numShoot": 9, "homingAngle": 0, "shootAngle": -48, "shootAngleInterval": 12,
             "shootAngleXZ": 8, "lockShootLimitAng": 0, "EmittePosType": 2, "launchConditionType": 255, "isPenetrate": 1, "isPenetrateMap": 1, "isUseSharedHitList": 1}),
    # Fire left on the floor under a dive (DS3 5020211 -> 5020212). OURS: 0.7 s and 1.6 m instead of 2.0 s and 3.3 m, and a light burn: the dive itself already hit 0.16 s earlier.
    502075: (438, "dive_drop", 6300, {**NONE, "HitBulletID": 502076, "life": 0.6, "dist": 60.0, "shootInterval": 0.12, "gravityInRange": 600.0, "gravityOutRange": 600.0, "initVellocity": 30.0, "maxVellocity": 200.0, "minVellocity": 30.0, "hitRadius": 0.2, "hitRadiusMax": -1.0,
             "spreadTime": 0.0, "numShoot": 1, "homingAngle": 0, "shootAngle": 0, "shootAngleInterval": 0, "shootAngleXZ": -60, "lockShootLimitAng": 0, "EmittePosType": 0, "isPenetrate": 1, "isPenetrateMap": 0, "isUseSharedHitList": 1}),
    502076: (None, "dive_fire", 6310, {**STILL, "atkId_Bullet": 502055, "sfxId_Bullet": FX["ground_fire"], "life": 0.70, "hitRadius": 0.8, "hitRadiusMax": 1.6, "spreadTime": 0.30, "dmgHitRecordLifeTime": 1.5}),
}
# Volleys of the hanging orbs: invisible twins with the orb's path; when one ends the aimer turns to the player and fires four comets. DS3 video: the first one 4.4 s after the orbs appear, each orb fires a pair 0.4 s apart,
# the next pair (other orb) 1.1-1.5 s later. OURS: single volleys 1.25 s apart instead of the pairs. Tried 0.66 s: a player hit once could not get away any more (rolling at every moment: 6 hits of 6), 12-25.
# OURS: the first volley 5.0 s after the orbs instead of 4.4: the gust of the back leap 3025, which always follows 3013, hits 5.9 s after the start of 3013 and holds the player for 1.5 s; with 4.4 the first comets came 0.1-0.2 s after he could move again.
# The last volley leaves at 14.1 s and lands 0.3-1.1 s later, the first meteor of 3012 hits at 16.4 s (three fights).
VOLLEYS = {1: ((430, 5.0), (432, 7.5), (434, 10.0)), 2: ((431, 6.25), (433, 8.75), (435, 11.25))}
for hand, rows in VOLLEYS.items():
    for j, t in rows: NEW[502060 + j - 430] = (j, f"orb_fuse_{j}", 6300, {**RISE, **NONE, "life": round(t - AIM, 3), "hitRadius": 0.1, "HitBulletID": 502067})

# TAE: per clip the event kinds to drop, then the new ones: (time, "fx", effect, dmy) | (time, end, "bul", judge, dmy, follow flags)
ORBS = lambda t: [(t, t + .033, "bul", 410, h, (0, 0, 0)) for h in (1, 2)] + [(t, t + .033, "bul", j, h, (0, 0, 0)) for h, rows in VOLLEYS.items() for j, _ in rows]
# One meteor at a time, 0.5 s apart (DS3 throws nine at once with random lives; DSR bullets have no random life, all nine would land in the same moment).
# 0.33 s was too dense: a standing player took 10 of 17, and a roll with its recovery lasts longer than the gap. GUESS.
METEORS = [(round(2.20 + .5 * k, 3), round(2.233 + .5 * k, 3), "bul", 411 + k % 3, 10, (0, 0, 0)) for k in range(12)]
# With an end time and a slot the effect rides on its bone (stock clips: slots 1-22, always long events; slot -1 only drops it on the spot). 10-12 are taken by the aura and the claws.
TAE = {
    3012: dict(drop_bul=(411, 412, 413), add=[(1.17, "fx", "meteor_mouth", 10, 9.4, 13), *METEORS]),
    3013: dict(drop_bul=(410,), add=[(1.67, "fx", "hand_fire", 1, 2.9, 15), (1.67, "fx", "hand_fire", 2, 2.9, 16), *ORBS(2.83)]),
    3023: dict(drop_bul=(410,), add=[(0.17, "fx", "hand_fire", 1, 1.4, 15), (0.17, "fx", "hand_fire", 2, 1.4, 16), *ORBS(1.33)]),
    3014: dict(add=[(0.50, "fx", "laser_charge", 10, 2.6, 13), (2.57, "fx", "laser_mouth", 10, 9.1, 14)]),
    3015: dict(add=[(0.45, "fx", "charge_short", 10, 2.1, 13), (2.07, "fx", "mouth_short", 10, 3.4, 14)]),
    3025: dict(drop_bul=(426,), add=[(1.57, 1.60, "bul", 437, 10, (0, 0, 0))]),
    3026: dict(drop_bul=(426,), add=[(1.45, "fx", "hand_fire", 1, 2.7, 15), (2.67, 2.70, "bul", 436, 1, (0, 0, 0))]),
    3020: dict(drop_bul=(426,), add=[(3.03, 3.77, "bul", 438, 10, (1, 1, 0))]),
    3021: dict(drop_bul=(426,), add=[(0.90, 1.60, "bul", 438, 10, (1, 1, 0))]),
    3027: dict(drop_bul=(426,), add=[(8.00, 8.53, "bul", 438, 10, (1, 1, 0))]),
    4012: dict(drop_fx=(200000517,), add=[(9.70 - 1.5, "fx", "smoulder", 220), (17.87, "fx", "rise_blast", 220)]),
}


# Fire left where the beam touched the floor: a light tick, the beam itself is the hit. GUESS (DS3 hurts only through this fire; here both would stack to three hits).
# Comet of the hanging orbs: DS3 gives it 148 fire against 521 of a meteor (28 %); 28 % of our meteor 502043 (80 + 285) is 104. Stamina, poise and push scaled down by eye: GUESS.
# Damage level 2 (flinch 0.92 s): with 3 (1.5 s, longer than the 1.2 s between two volleys) a player hit once was caught by every following volley although he pressed roll all the time; with 2 he rolled out of the next one 9 times of 9 (12-25).
ATK = ((502055, None, "c5020_bul_laser_ground", 0, 80, 25, 15, 1, 0.0), (502056, None, "c5020_bul_comet", 0, 104, 50, 30, 2, 1.0))
def merge_atk(specs, cls, none): return tuple(specs) + tuple(cls(*r, none, sp_attribute=2) for r in ATK)
def merge(specs, cls):
    out = []
    for s in specs: out.append(cls(s.bullet_id, s.judge_id, s.name, s.template_id, {**s.fields, **OVERRIDE.get(s.bullet_id, {})}))
    return tuple(out) + tuple(cls(i, j, "c5020_bul_" + n, t, f) for i, (j, n, t, f) in sorted(NEW.items()))
