GOAL_FirePrelate391000_Battle = 391000
REGISTER_GOAL(GOAL_FirePrelate391000_Battle, "FirePrelate391000Battle")
REGISTER_GOAL_NO_UPDATE(GOAL_FirePrelate391000_Battle, 1)

-- Firesage (c3910), ancient fire priest: six fire spells, two emergency staff blows.
--   3000 fireball        3001 ground fire wave   3002 eruption (3009: wider, below 60% HP)
--   3003 rain of fire    3004 back-hop + 3 orbs  3005 free-hand combustion
--   3006 staff swing (3008 follow-up)            3007 heavy staff slam
-- All distances, odds and cooldowns are first guesses to be tuned in the game, not Elden Ring values.
-- He never runs: the dash distance in Approach_Act is 999 and clip 0500 is the walk.
-- Timers: 0 fireball, 1 wave, 2 eruption, 3 rain, 4 back-hop, 5 combustion, 6 swing, 7 slam

-- Pause after an attack, the player's opening. In the log (2026-12-13) 89% of his attacks started right after the previous one:
-- ActAfter_AdjustSpace never runs, because every act returns odds 0. He does not attack here, but he is not frozen either (player,
-- 2026-12-13): he turns after the target at his own 90 deg/s, and after the big spells he often walks slowly around it.
-- The lengths and the 60% are guesses.
function FirePrelate391000_Rest(ai, goal, sec)
    local t = sec + ai:GetRandam_Int(0, 4) * 0.1
    if sec >= 1.4 and ai:GetRandam_Int(1, 100) <= 60 then
        goal:AddSubGoal(GOAL_COMMON_Wait, 0.5, TARGET_ENE_0, 0, 0, 0)
        goal:AddSubGoal(GOAL_COMMON_SidewayMove, t - 0.5, TARGET_ENE_0, ai:GetRandam_Int(0, 1), 60, true, true, -1)
    else
        goal:AddSubGoal(GOAL_COMMON_Wait, t, TARGET_ENE_0, 0, 0, 0)
    end
    return
end

function FirePrelate391000Battle_Activate(ai, goal)
    if ai:GetNumber(0) == 0 then
        ai:SetNumber(0, 1)
        ai:SetTimer(3, 12)
        goal:AddSubGoal(GOAL_COMMON_Wait, 0.6, TARGET_SELF, 0, 0, 0)
        return
    end

    local actPerArr = {}
    local actFuncArr = {}
    local defFuncParamTbl = {}
    Common_Clear_Param(actPerArr, actFuncArr, defFuncParamTbl)

    local dist = ai:GetDist(TARGET_ENE_0)
    local onEdge = ai:IsRideEdgeFlag(TARGET_SELF)
    local lowHp = ai:GetHpRate(TARGET_SELF) <= 0.6

    if ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_B, 120) then
        actPerArr[9] = 70
        if dist <= 5 and ai:IsFinishTimer(2) then
            actPerArr[3] = 60
        end
    elseif dist >= 14 then
        actPerArr[1] = 60
        actPerArr[10] = 25
        if lowHp and ai:IsFinishTimer(3) then
            actPerArr[4] = 40
        end
    elseif dist >= 6 then
        if ai:IsFinishTimer(0) then
            actPerArr[1] = 40
        end
        if dist <= 8 and ai:IsFinishTimer(1) then
            actPerArr[2] = 40
        end
        if lowHp and ai:IsFinishTimer(3) then
            actPerArr[4] = 50
        end
        actPerArr[10] = 20
    elseif dist >= 3 then
        if ai:IsFinishTimer(1) then
            actPerArr[2] = 25
        end
        if ai:IsFinishTimer(2) then
            actPerArr[3] = 25
        end
        if ai:IsFinishTimer(6) then
            actPerArr[7] = 20
        end
        if ai:IsFinishTimer(7) then
            actPerArr[8] = 20
        end
        if lowHp and ai:IsFinishTimer(3) then
            actPerArr[4] = 35
        end
        if ai:IsFinishTimer(0) then
            actPerArr[1] = 10
        end
        actPerArr[10] = 10
    else
        if ai:IsFinishTimer(5) then
            actPerArr[6] = 30
        end
        if ai:IsFinishTimer(4) and not onEdge then
            actPerArr[5] = 30
        end
        if ai:IsFinishTimer(2) then
            actPerArr[3] = 25
        end
        if ai:IsFinishTimer(6) then
            actPerArr[7] = 30
        end
        actPerArr[10] = 10
    end

    actFuncArr[1] = REGIST_FUNC(ai, goal, FirePrelate391000_Act01)
    actFuncArr[2] = REGIST_FUNC(ai, goal, FirePrelate391000_Act02)
    actFuncArr[3] = REGIST_FUNC(ai, goal, FirePrelate391000_Act03)
    actFuncArr[4] = REGIST_FUNC(ai, goal, FirePrelate391000_Act04)
    actFuncArr[5] = REGIST_FUNC(ai, goal, FirePrelate391000_Act05)
    actFuncArr[6] = REGIST_FUNC(ai, goal, FirePrelate391000_Act06)
    actFuncArr[7] = REGIST_FUNC(ai, goal, FirePrelate391000_Act07)
    actFuncArr[8] = REGIST_FUNC(ai, goal, FirePrelate391000_Act08)
    actFuncArr[9] = REGIST_FUNC(ai, goal, FirePrelate391000_Act09)
    actFuncArr[10] = REGIST_FUNC(ai, goal, FirePrelate391000_Act10)

    local atkAfterFunc = REGIST_FUNC(ai, goal, FirePrelate391000_ActAfter_AdjustSpace)
    Common_Battle_Activate(ai, goal, actPerArr, actFuncArr, atkAfterFunc, defFuncParamTbl)
    return
end

-- Fireball from the crystal; from far away sometimes two in a row
function FirePrelate391000_Act01(ai, goal, paramTbl)
    Approach_Act(ai, goal, 18, 999, 0)
    ai:SetTimer(0, 4)
    goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3000, TARGET_ENE_0, DIST_None, 0.8, 20)
    if ai:GetRandam_Int(1, 100) <= 35 then
        goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3000, TARGET_ENE_0, DIST_None, 0.4, 20)
    end
    FirePrelate391000_Rest(ai, goal, 0.5)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Fire wave along the ground
function FirePrelate391000_Act02(ai, goal, paramTbl)
    ai:SetTimer(1, 8)
    goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3001, TARGET_ENE_0, DIST_None, 0.8, 20)
    FirePrelate391000_Rest(ai, goal, 0.9)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Eruption around himself
function FirePrelate391000_Act03(ai, goal, paramTbl)
    ai:SetTimer(2, 12)
    if ai:GetHpRate(TARGET_SELF) <= 0.6 then
        goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3009, TARGET_ENE_0, DIST_None, 0, 180)
    else
        goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3002, TARGET_ENE_0, DIST_None, 0, 180)
    end
    FirePrelate391000_Rest(ai, goal, 2.0)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Rain of fire
function FirePrelate391000_Act04(ai, goal, paramTbl)
    ai:SetTimer(3, 25)
    goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 12, 3003, TARGET_ENE_0, DIST_None, 0.6, 30)
    FirePrelate391000_Rest(ai, goal, 2.5)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Back-hop with three fire orbs
function FirePrelate391000_Act05(ai, goal, paramTbl)
    ai:SetTimer(4, 10)
    goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3004, TARGET_ENE_0, DIST_None, 0.3, 45)
    FirePrelate391000_Rest(ai, goal, 0.8)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Combustion from the free hand
function FirePrelate391000_Act06(ai, goal, paramTbl)
    ai:SetTimer(5, 7)
    goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3005, TARGET_ENE_0, DIST_None, 0.3, 45)
    FirePrelate391000_Rest(ai, goal, 1.0)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Staff swing, sometimes with the follow-up
function FirePrelate391000_Act07(ai, goal, paramTbl)
    Approach_Act(ai, goal, 4.5, 999, 0)
    ai:SetTimer(6, 5)
    if ai:GetRandam_Int(1, 100) <= 40 then
        goal:AddSubGoal(GOAL_COMMON_ComboAttackTunableSpin, 10, 3006, TARGET_ENE_0, DIST_Middle, 0.4, 35)
        goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3008, TARGET_ENE_0, DIST_Middle, 0)
    else
        goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3006, TARGET_ENE_0, DIST_None, 0.4, 35)
    end
    FirePrelate391000_Rest(ai, goal, 0.8)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Heavy staff slam
function FirePrelate391000_Act08(ai, goal, paramTbl)
    Approach_Act(ai, goal, 5.5, 999, 0)
    ai:SetTimer(7, 12)
    goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3007, TARGET_ENE_0, DIST_None, 0.5, 30)
    FirePrelate391000_Rest(ai, goal, 1.6)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Turn toward the target
function FirePrelate391000_Act09(ai, goal, paramTbl)
    goal:AddSubGoal(GOAL_COMMON_Turn, 2.0, TARGET_ENE_0, 90, 0, 0)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

-- Slow side step while the cooldowns run
function FirePrelate391000_Act10(ai, goal, paramTbl)
    local bRight = 1
    if ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_R, 180) then
        bRight = 0
    end
    goal:AddSubGoal(GOAL_COMMON_SidewayMove, 1.8, TARGET_ENE_0, bRight, 60, true, true, -1)
    GetWellSpace_Odds = 0
    return GetWellSpace_Odds
end

function FirePrelate391000_ActAfter_AdjustSpace(ai, goal, paramTbl)
    goal:AddSubGoal(GOAL_COMMON_Wait, 0.4, TARGET_SELF, 0, 0, 0)
    return
end

function FirePrelate391000Battle_Update(ai, goal)
    return Update_Default_NoSubGoal(ai, goal)
end

function FirePrelate391000Battle_Terminate(ai, goal)
    return
end

function FirePrelate391000Battle_Interupt(ai, goal)
    return false
end
