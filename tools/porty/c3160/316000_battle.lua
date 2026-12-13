GOAL_Dragonslayer316000_Battle = 316000
REGISTER_GOAL(GOAL_Dragonslayer316000_Battle, "Dragonslayer316000Battle")
REGISTER_GOAL_NO_UPDATE(GOAL_Dragonslayer316000_Battle, 1)

-- Dragonslayer Armour (c3160) v1 Battle AI (DS3 -> DSR)
-- Uses all 12 v1 attacks:
--   3000 (axe lunge), 3001 (close axe), 3002 (axe combo follow-up), 3003 (axe sweep),
--   3004 (shield bash), 3005 (+180 deg behind-right axe turn), 3006 (-180 deg behind-left shield turn),
--   3015 (greatshield charge), 3017 (shield AoE slam), 3020 (shield combo sweep),
--   3022 (guard-success shield counter R1), 3023 (heavy lightning axe slam + R5 punish).
-- Native c2790 guard (9910) + INTERUPT_SuccessGuard (R1/R3) + backstep SpinStep (701 = DS3 6001).
-- Timers (replacing DS3 SetCoolTime; cooling weight = 1):
--   0 = 3000 (6s), 1 = 3001/3003 (6s), 2 = 3004 (6s), 3 = 3005 (6s),
--   4 = 3006 (6s), 5 = 3015 (6s), 6 = 3023 (20s), 7 = R5 interrupt (12s).

local function c3160_CoolWeight(ai, timerIdx, baseWeight)
    if baseWeight <= 0 then
        return 0
    end
    if ai:IsFinishTimer(timerIdx) then
        return baseWeight
    end
    return 1
end

function Dragonslayer316000Battle_Activate(ai, goal)
    -- Brief opening pause so aggro transition is readable
    if ai:GetNumber(0) == 0 then
        ai:SetNumber(0, 1)
        goal:AddSubGoal(GOAL_COMMON_Wait, 0.6, TARGET_SELF, 0, 0, 0)
        return
    end

    local actPerArr = {}
    local actFuncArr = {}
    local defFuncParamTbl = {}
    Common_Clear_Param(actPerArr, actFuncArr, defFuncParamTbl)

    local targetDist = ai:GetDist(TARGET_ENE_0)
    local selfOnEdge = ai:IsRideEdgeFlag(TARGET_SELF)
    local moveAtkOdds = 1
    if selfOnEdge or ai:IsRideEdgeFlag(TARGET_ENE_0) then
        moveAtkOdds = 0
    end

    -- Band selection matching DS3 316000_battle.lua
    -- Note: DSR Common_Battle_Activate DEF_MAX_ACT = 20, so movement slots live at 11..14
    if ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_B, 120) then
        if targetDist <= 4.0 then
            if ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_R, 180) then
                -- Band A1: behind-right close -> 3005 (+180 deg axe) / Turn
                actPerArr[4] = c3160_CoolWeight(ai, 3, 60)
                actPerArr[11] = 40
            else
                -- Band A2: behind-left close -> 3006 (-180 deg shield) / Turn
                actPerArr[5] = c3160_CoolWeight(ai, 4, 60)
                actPerArr[11] = 40
            end
        else
            -- Band A3: behind > 4m -> 3015 (charge) / Turn
            actPerArr[6] = c3160_CoolWeight(ai, 5, 40 * moveAtkOdds)
            actPerArr[11] = 60
        end
    elseif targetDist >= 8.0 then
        -- Band C: far >= 8m -> 3000 (axe lunge) / 3015 (greatshield charge)
        actPerArr[1] = c3160_CoolWeight(ai, 0, 40 * moveAtkOdds)
        actPerArr[6] = c3160_CoolWeight(ai, 5, 30 * moveAtkOdds)
        if actPerArr[1] == 0 and actPerArr[6] == 0 then
            -- Edge-safe fallback when long lunges are suppressed
            actPerArr[2] = 50
            actPerArr[12] = 50
        end
    elseif targetDist >= 1.5 then
        -- Band D: mid 1.5..8m -> 3001/3003 (50), 3004 (10), SidewayMove w/ guard (25)
        actPerArr[2] = c3160_CoolWeight(ai, 1, 50)
        actPerArr[3] = c3160_CoolWeight(ai, 2, 10)
        actPerArr[12] = 25
    else
        -- Band E: close < 1.5m -> 3001/3003 (10), 3004 (10), 3023 (10), SidewayMove (20), SpinStep (10), LeaveTarget (10)
        actPerArr[2] = c3160_CoolWeight(ai, 1, 10)
        actPerArr[3] = c3160_CoolWeight(ai, 2, 10)
        actPerArr[10] = c3160_CoolWeight(ai, 6, 10)
        actPerArr[12] = 20
        if not selfOnEdge then
            actPerArr[13] = 10
            actPerArr[14] = 10
        end
    end

    actFuncArr[1] = REGIST_FUNC(ai, goal, Dragonslayer316000_Act01)
    actFuncArr[2] = REGIST_FUNC(ai, goal, Dragonslayer316000_Act02)
    actFuncArr[3] = REGIST_FUNC(ai, goal, Dragonslayer316000_Act03)
    actFuncArr[4] = REGIST_FUNC(ai, goal, Dragonslayer316000_Act04)
    actFuncArr[5] = REGIST_FUNC(ai, goal, Dragonslayer316000_Act05)
    actFuncArr[6] = REGIST_FUNC(ai, goal, Dragonslayer316000_Act06)
    actFuncArr[10] = REGIST_FUNC(ai, goal, Dragonslayer316000_Act10)
    actFuncArr[11] = REGIST_FUNC(ai, goal, Dragonslayer316000_Act11)
    actFuncArr[12] = REGIST_FUNC(ai, goal, Dragonslayer316000_Act12)
    actFuncArr[13] = REGIST_FUNC(ai, goal, Dragonslayer316000_Act13)
    actFuncArr[14] = REGIST_FUNC(ai, goal, Dragonslayer316000_Act14)

    local atkAfterFunc = REGIST_FUNC(ai, goal, Dragonslayer316000_ActAfter_AdjustSpace)
    Common_Battle_Activate(ai, goal, actPerArr, actFuncArr, atkAfterFunc, defFuncParamTbl)
    return
end

-- Act01: 3000 axe lunge (fwd 12.2m, guard approach 100%)
--   roll < 40: single 3000
--   roll 40..70: 3000 -> 3017
--   roll 71..100: 3000 -> 3017 -> 3020
function Dragonslayer316000_Act01(ai, goal, paramTbl)
    Approach_Act(ai, goal, 11.5, 13.5, 100)
    ai:SetTimer(0, 6)
    local fate = ai:GetRandam_Int(1, 100)
    if fate < 40 then
        goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3000, TARGET_ENE_0, DIST_None, 0.4, 30)
    elseif fate <= 70 then
        goal:AddSubGoal(GOAL_COMMON_ComboAttackTunableSpin, 10, 3000, TARGET_ENE_0, DIST_Middle, 0.4, 30)
        goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3017, TARGET_ENE_0, DIST_None, 0)
    else
        goal:AddSubGoal(GOAL_COMMON_ComboAttackTunableSpin, 10, 3000, TARGET_ENE_0, DIST_Middle, 0.4, 30)
        goal:AddSubGoal(GOAL_COMMON_ComboRepeat, 10, 3017, TARGET_ENE_0, DIST_Middle, 0)
        goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3020, TARGET_ENE_0, DIST_None, 0)
    end
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Act02: 3001 (close axe, <=2.9m no approach) / 3003 (sweep axe, >2.9m approach)
--   <= 2.9m: <=70 -> 3001->3002; 71..80 -> 3001->3017; 81..85 -> 3003->3017; 86..100 -> 3003
--   >  2.9m: <=80 -> 3003->3002; 81..100 -> 3003->3017
function Dragonslayer316000_Act02(ai, goal, paramTbl)
    local targetDist = ai:GetDist(TARGET_ENE_0)
    local fate = ai:GetRandam_Int(1, 100)
    ai:SetTimer(1, 6)
    if targetDist <= 2.9 then
        if fate <= 70 then
            goal:AddSubGoal(GOAL_COMMON_ComboAttackTunableSpin, 10, 3001, TARGET_ENE_0, DIST_Middle, 0.4, 35)
            goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3002, TARGET_ENE_0, DIST_None, 0)
        elseif fate <= 80 then
            goal:AddSubGoal(GOAL_COMMON_ComboAttackTunableSpin, 10, 3001, TARGET_ENE_0, DIST_Middle, 0.4, 35)
            goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3017, TARGET_ENE_0, DIST_None, 0)
        elseif fate <= 85 then
            goal:AddSubGoal(GOAL_COMMON_ComboAttackTunableSpin, 10, 3003, TARGET_ENE_0, DIST_Middle, 0.4, 35)
            goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3017, TARGET_ENE_0, DIST_None, 0)
        else
            goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3003, TARGET_ENE_0, DIST_None, 0.4, 35)
        end
    else
        Approach_Act(ai, goal, 4.2, 6.2, 0)
        if fate <= 80 then
            goal:AddSubGoal(GOAL_COMMON_ComboAttackTunableSpin, 10, 3003, TARGET_ENE_0, DIST_Middle, 0.4, 35)
            goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3002, TARGET_ENE_0, DIST_None, 0)
        elseif fate <= 90 then
            goal:AddSubGoal(GOAL_COMMON_ComboAttackTunableSpin, 10, 3003, TARGET_ENE_0, DIST_Middle, 0.4, 35)
            goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3017, TARGET_ENE_0, DIST_None, 0)
        else
            goal:AddSubGoal(GOAL_COMMON_ComboAttackTunableSpin, 10, 3003, TARGET_ENE_0, DIST_Middle, 0.4, 35)
            goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3017, TARGET_ENE_0, DIST_None, 0)
        end
    end
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Act03: 3004 shield bash (fwd 3.6m, guard approach 100%)
function Dragonslayer316000_Act03(ai, goal, paramTbl)
    Approach_Act(ai, goal, 3.0, 5.0, 100)
    ai:SetTimer(2, 6)
    goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3004, TARGET_ENE_0, DIST_None, 0.4, 35)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Act04: 3005 behind-right +180 deg axe turn (NonspinningAttack: turnTime=0, frontAngle=180, zero pre-spin!)
function Dragonslayer316000_Act04(ai, goal, paramTbl)
    ai:SetTimer(3, 6)
    goal:AddSubGoal(GOAL_COMMON_NonspinningAttack, 10, 3005, TARGET_ENE_0, DIST_None, 0)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Act05: 3006 behind-left -180 deg shield turn (NonspinningAttack: turnTime=0, frontAngle=180, zero pre-spin!)
function Dragonslayer316000_Act05(ai, goal, paramTbl)
    ai:SetTimer(4, 6)
    goal:AddSubGoal(GOAL_COMMON_NonspinningAttack, 10, 3006, TARGET_ENE_0, DIST_None, 0)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Act06: 3015 greatshield charge (fwd 12.6m)
function Dragonslayer316000_Act06(ai, goal, paramTbl)
    Approach_Act(ai, goal, 11.5, 13.5, 0)
    ai:SetTimer(5, 6)
    goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3015, TARGET_ENE_0, DIST_None, 0.4, 25)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Act10: 3023 heavy lightning axe slam (Band E, cooldown 20s)
function Dragonslayer316000_Act10(ai, goal, paramTbl)
    Approach_Act(ai, goal, 5.0, 7.0, 0)
    ai:SetTimer(6, 20)
    goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3023, TARGET_ENE_0, DIST_None, 0.4, 35)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Act11 (DS3 Act20): Turn toward player
function Dragonslayer316000_Act11(ai, goal, paramTbl)
    goal:AddSubGoal(GOAL_COMMON_Turn, 2.0, TARGET_ENE_0, 90, 0, 0)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Act12 (DS3 Act21): Guarding strafe (shield up 9910)
function Dragonslayer316000_Act12(ai, goal, paramTbl)
    local bRight = 1
    if ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_R, 180) then
        bRight = 0
    end
    goal:AddSubGoal(GOAL_COMMON_SidewayMove, 2.4, TARGET_ENE_0, bRight, 60, true, true, 9910)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Act13 (DS3 Act22): Backstep SpinStep (slot 701 = DS3 6001)
function Dragonslayer316000_Act13(ai, goal, paramTbl)
    goal:AddSubGoal(GOAL_COMMON_SpinStep, 5.0, 701, TARGET_ENE_0, 0, AI_DIR_TYPE_B, 4)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Act14 (DS3 Act23): Backing off while guarding (9910)
function Dragonslayer316000_Act14(ai, goal, paramTbl)
    goal:AddSubGoal(GOAL_COMMON_LeaveTarget, 1.8, TARGET_ENE_0, 5.5, TARGET_ENE_0, true, 9910)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

function Dragonslayer316000_ActAfter_AdjustSpace(ai, goal, paramTbl)
    return
end

function Dragonslayer316000Battle_Update(ai, goal)
    return Update_Default_NoSubGoal(ai, goal)
end

function Dragonslayer316000Battle_Terminate(ai, goal)
    return
end

function Dragonslayer316000Battle_Interupt(ai, goal)
    local targetDist = ai:GetDist(TARGET_ENE_0)
    local fate = ai:GetRandam_Int(1, 100)

    -- R1 / R3: Native DSR INTERUPT_SuccessGuard (triggered when blocking with 9910)
    if ai:IsInterupt(INTERUPT_SuccessGuard) then
        if targetDist < 4.0 and fate <= 50 then
            -- R1: close shield-counter slam (3022)
            goal:ClearSubGoal()
            goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3022, TARGET_ENE_0, DIST_None, 0, 90)
            return true
        else
            -- R3: advance behind greatshield (9910)
            goal:ClearSubGoal()
            goal:AddSubGoal(GOAL_COMMON_ApproachTarget, 2.0, TARGET_ENE_0, 5.0, TARGET_SELF, false, 9910)
            return true
        end
    end

    -- R5 substitute (DS3 5025 close-range punish: 3023 -> 3017)
    if ai:IsInterupt(INTERUPT_Damaged) then
        if targetDist <= 4.0 and ai:IsFinishTimer(7) and fate <= 30 then
            ai:SetTimer(7, 12)
            goal:ClearSubGoal()
            goal:AddSubGoal(GOAL_COMMON_ComboAttackTunableSpin, 10, 3023, TARGET_ENE_0, DIST_Middle, 0.3, 45)
            goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3017, TARGET_ENE_0, DIST_None, 0)
            return true
        end
    end

    if ai:IsInterupt(INTERUPT_FindAttack) then
        if targetDist <= 3.5 and ai:IsFinishTimer(7) and fate <= 15 then
            ai:SetTimer(7, 12)
            goal:ClearSubGoal()
            goal:AddSubGoal(GOAL_COMMON_ComboAttackTunableSpin, 10, 3023, TARGET_ENE_0, DIST_Middle, 0.3, 45)
            goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3017, TARGET_ENE_0, DIST_None, 0)
            return true
        end
    end

    return false
end
