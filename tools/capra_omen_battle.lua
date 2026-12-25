REGISTER_GOAL(GOAL_Nata224000_Battle, "Nata224000Battle")
REGISTER_GOAL_NO_UPDATE(GOAL_Nata224000_Battle, 1)

-- (mod) Capra Demon with the complete Omenkiller move set (tools/capra_omen.py), choices after Elden Ring's 307000:
-- attack by distance and side, 10 s cooldown per attack (a cooled attack keeps weight 1), pairs 3000 -> 3001 and 3006 -> 3007.
-- Distances: capsule to capsule (centre to centre minus about 1.0 m), from the measured reach of the ported clips:
--   3004 up to 2.5 m, 3006 up to 3.0, 3000 up to 3.2, 3003 3.2 to 5.2, 3002 (leap) 4.2 to 6.0.
-- timers: 0 = 3000, 1 = 3002, 2 = 3003, 3 = 3004, 4 = 3006

function Nata224000_Cool(ai, odds, timerNo)
    if 0 < odds and ai:IsFinishTimer(timerNo) == false then
        return 1
    end
    return odds
end

function Nata224000Battle_Activate(ai, goal)
    local targetDist = ai:GetDist(TARGET_ENE_0)
    local front = ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_F, 120)
    local w1 = 0
    local w2 = 0
    local w3 = 0
    local w4 = 0
    local w5 = 0
    local w20 = 0
    local w21 = 0
    local w22 = 0
    if 8 <= targetDist then
        w2 = 50
        w3 = 30
        w20 = 20
    elseif 4.5 <= targetDist then
        if front then
            w1 = 15
            w2 = 45
            w3 = 25
            w22 = 15
        else
            w3 = 30
            w20 = 70
        end
    elseif 3 <= targetDist then
        if front then
            w1 = 25
            w3 = 30
            w5 = 20
            w21 = 10
            w22 = 15
        else
            w1 = 15
            w3 = 35
            w20 = 50
        end
    elseif 1.5 <= targetDist then
        if front then
            w1 = 25
            w4 = 20
            w5 = 30
            w21 = 15
            w22 = 10
        else
            w1 = 20
            w5 = 20
            w21 = 25
            w20 = 35
        end
    else
        if front then
            w1 = 10
            w4 = 35
            w5 = 25
            w21 = 30
        else
            w5 = 15
            w21 = 50
            w20 = 35
        end
    end
    w1 = Nata224000_Cool(ai, w1, 0)
    w2 = Nata224000_Cool(ai, w2, 1)
    w3 = Nata224000_Cool(ai, w3, 2)
    w4 = Nata224000_Cool(ai, w4, 3)
    w5 = Nata224000_Cool(ai, w5, 4)
    local fateAct = ai:GetRandam_Int(1, w1 + w2 + w3 + w4 + w5 + w20 + w21 + w22)
    if fateAct <= w1 then
        Nata224000_Act01(ai, goal)
    elseif fateAct <= w1 + w2 then
        Nata224000_Act02(ai, goal)
    elseif fateAct <= w1 + w2 + w3 then
        Nata224000_Act03(ai, goal)
    elseif fateAct <= w1 + w2 + w3 + w4 then
        Nata224000_Act04(ai, goal)
    elseif fateAct <= w1 + w2 + w3 + w4 + w5 then
        Nata224000_Act05(ai, goal)
    elseif fateAct <= w1 + w2 + w3 + w4 + w5 + w20 then
        Nata224000_Act20(ai, goal)
    elseif fateAct <= w1 + w2 + w3 + w4 + w5 + w20 + w21 then
        Nata224000_Act21(ai, goal)
    else
        Nata224000_Act22(ai, goal)
    end
    return
end

-- walk up to dist, run when more than 3 m are missing
function Nata224000_Approach(ai, goal, dist)
    local targetDist = ai:GetDist(TARGET_ENE_0)
    if dist < targetDist then
        goal:AddSubGoal(GOAL_COMMON_ApproachTarget, 5, TARGET_ENE_0, dist, TARGET_SELF, targetDist < dist + 3, -1)
    end
end

-- turn to the player first (at most 1 s, 30 deg), then attack; the next goal may start at the clip's own combo window
function Nata224000_Attack(goal, animId)
    goal:AddSubGoal(GOAL_COMMON_CommonAttack, 10, animId, TARGET_ENE_0, DIST_None, 180, 1, 30, true, true, false, false, 0, 0)
end

-- 3000 right cut, 3001 back cut
function Nata224000_Act01(ai, goal)
    ai:SetTimer(0, 10)
    Nata224000_Approach(ai, goal, 3.2)
    Nata224000_Attack(goal, 3000)
    goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3001, TARGET_ENE_0, DIST_None, 0)
end

-- 3002 leap
function Nata224000_Act02(ai, goal)
    ai:SetTimer(1, 10)
    Nata224000_Approach(ai, goal, 6)
    Nata224000_Attack(goal, 3002)
end

-- 3003 both cleavers overhead
function Nata224000_Act03(ai, goal)
    ai:SetTimer(2, 10)
    Nata224000_Approach(ai, goal, 5)
    Nata224000_Attack(goal, 3003)
end

-- 3004 three cuts moving forward
function Nata224000_Act04(ai, goal)
    ai:SetTimer(3, 10)
    Nata224000_Approach(ai, goal, 2.4)
    Nata224000_Attack(goal, 3004)
end

-- 3006 left cut, 3007 right cut
function Nata224000_Act05(ai, goal)
    ai:SetTimer(4, 10)
    Nata224000_Approach(ai, goal, 3)
    Nata224000_Attack(goal, 3006)
    goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3007, TARGET_ENE_0, DIST_None, 0)
end

-- come closer (also turns him round when the player is behind)
function Nata224000_Act20(ai, goal)
    goal:AddSubGoal(GOAL_COMMON_ApproachTarget, 3, TARGET_ENE_0, 2.4, TARGET_SELF, ai:GetDist(TARGET_ENE_0) < 6, -1)
end

-- step back and answer with the leap or the overhead blow; sideways when there is no room behind him (SpinStep checks 4 m)
function Nata224000_Act21(ai, goal)
    goal:AddSubGoal(GOAL_COMMON_SpinStep, 5, 701, TARGET_ENE_0, -1, AI_DIR_TYPE_B, 4)
    if ai:GetRandam_Int(1, 100) <= 60 then
        ai:SetTimer(1, 10)
        Nata224000_Attack(goal, 3002)
    end
end

-- circle the player for a moment
function Nata224000_Act22(ai, goal)
    goal:AddSubGoal(GOAL_COMMON_SidewayMove, 1.5, TARGET_ENE_0, ai:GetRandam_Int(0, 1), ai:GetRandam_Int(30, 45), true, true, -1)
end

function Nata224000Battle_Update(ai, goal)
    return GOAL_RESULT_Continue
end

function Nata224000Battle_Terminate(ai, goal)
    return
end

function Nata224000Battle_Interupt(ai, goal)
    local targetDist = ai:GetDist(TARGET_ENE_0)
    -- steps out of an attack or after a hit: the odds of the original script
    if FindAttack_Step(ai, goal, 3, 15, 60, 20, 20) then
        return true
    end
    if Damaged_Step(ai, goal, 3, 15, 60, 20, 20, 3.5) then
        return true
    end
    -- the player missed, drinks or had his guard broken: 30 / 60 / 30 % as in the original script
    local punish = 3003
    if targetDist <= 3.2 then
        punish = 3006
    end
    if MissSwing_Attack(ai, goal, 5.5, 30, punish) then
        return true
    end
    if GuardBreak_Act(ai, goal, 6, 30) or UseItem_Act(ai, goal, 8, 60) then
        if targetDist <= 3.2 then
            Nata224000_Act01(ai, goal)
        elseif targetDist <= 4.5 then
            Nata224000_Act03(ai, goal)
        else
            Nata224000_Act02(ai, goal)
        end
        return true
    end
    return false
end
