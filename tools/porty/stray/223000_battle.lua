GOAL_GreaterDemon223000_Battle = 223000
REGISTER_GOAL(GOAL_GreaterDemon223000_Battle, "GreaterDemon223000Battle")
REGISTER_GOAL_NO_UPDATE(GOAL_GreaterDemon223000_Battle, 1)

local isolatedAttack = nil
local approachDistance = {6, 6, 5, 5, 19, 0.8, 10, 4}
-- Weights by attack ID, from 3000 (advancing sweep) through 3007 (swing and blast).
local close = {20, 17, 26, 22, 0, 8, 0, 7}
local middle = {24, 23, 24, 17, 0, 0, 7, 5}
local reach = {32, 32, 17, 11, 0, 0, 8, 0}
local longReach = {23, 22, 14, 10, 24, 0, 7, 0}
local far = {21, 21, 5, 5, 48, 0, 0, 0}
local flank = {28, 27, 16, 16, 0, 8, 0, 5}
local followUp = {[3000] = 3002, [3001] = 3000, [3002] = 3003}
local lastFirst, lastFinal, blastRecovery = 0, 1, 2

local function chooseAttack(ai, weights)
    local eligible = {}
    local total = 0
    for i = 1, 8 do
        local attack = 2999 + i
        local weight = weights[i]
        if attack ~= ai:GetNumber(lastFirst) and attack ~= ai:GetNumber(lastFinal)
            and (attack < 3005 or ai:GetNumber(blastRecovery) <= 0) then
            eligible[i] = weight
            total = total + weight
        else
            eligible[i] = 0
        end
    end
    local roll = ai:GetRandam_Int(1, total)
    for i = 1, 8 do
        roll = roll - eligible[i]
        if roll <= 0 then
            return 2999 + i
        end
    end
end

local function queueAttack(goal, attack)
    if attack == 3005 or attack == 3007 then
        goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, attack, TARGET_ENE_0, DIST_Middle, 0, -1)
    elseif attack == 3006 then
        goal:AddSubGoal(GOAL_COMMON_Attack, 10, attack, TARGET_ENE_0, DIST_Far, 0)
    else
        goal:AddSubGoal(GOAL_COMMON_Attack, 10, attack, TARGET_ENE_0, DIST_Middle, 0)
    end
end

local function remember(ai, attack, final)
    ai:SetNumber(lastFirst, attack)
    ai:SetNumber(lastFinal, final)
    if attack >= 3005 then
        -- Require three physical selections before any other blast.
        ai:SetNumber(blastRecovery, 3)
    elseif ai:GetNumber(blastRecovery) > 0 then
        ai:SetNumber(blastRecovery, ai:GetNumber(blastRecovery) - 1)
    end
end

function GreaterDemon223000Battle_Activate(ai, goal)
    if ai:GetEventRequest(0) == 10 then
        goal:AddSubGoal(GOAL_COMMON_MoveToSomewhere, 20, POINT_MOVE_POINT, AI_DIR_TYPE_CENTER, 2, TARGET_SELF, true)
        return
    end

    local dist = ai:GetDist(TARGET_ENE_0)
    local front = ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_F, 120)
    if isolatedAttack then
        local distance = approachDistance[isolatedAttack - 2999]
        Approach_Act(ai, goal, distance, distance + 6, 0)
        queueAttack(goal, isolatedAttack)
        return
    end
    if not front and dist >= 2.5 then
        goal:AddSubGoal(GOAL_COMMON_Turn, 2, TARGET_ENE_0, 35, 0, 0)
        return
    end

    local weights
    if not front then
        weights = flank
    elseif dist < 2.5 then
        weights = close
    elseif dist < 6 then
        weights = middle
    elseif dist < 8 then
        weights = reach
    elseif dist < 14 then
        weights = longReach
    else
        weights = far
    end
    local attack = chooseAttack(ai, weights)
    local distance = approachDistance[attack - 2999]
    if not front and attack < 3005 then
        goal:AddSubGoal(GOAL_COMMON_Turn, 2, TARGET_ENE_0, 35, 0, 0)
    end
    Approach_Act(ai, goal, distance, distance + 6, 0)
    local final = 0
    if front and dist < 7 and followUp[attack] and ai:GetRandam_Int(1, 100) <= 25 then
        final = followUp[attack]
    end
    if attack == 3002 and final == 3003 then
        goal:AddSubGoal(GOAL_COMMON_ComboAttack, 10, attack, TARGET_ENE_0, DIST_Middle, 0)
        goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, final, TARGET_ENE_0, DIST_Middle, 0)
    else
        queueAttack(goal, attack)
        if final ~= 0 then
            queueAttack(goal, final)
        end
    end
    remember(ai, attack, final)
end

function GreaterDemon223000Battle_Update(ai, goal)
    return GOAL_RESULT_Continue
end

function GreaterDemon223000Battle_Terminate(ai, goal)
end

function GreaterDemon223000Battle_Interupt(ai, goal)
    if isolatedAttack or ai:GetEventRequest(0) == 10 then
        return false
    end
    if FindAttack_Step(ai, goal, 3, 5, 100, 0, 0, 6) or Damaged_Step(ai, goal, 3, 5, 100, 0, 0, 6) then
        return true
    end
    if ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_F, 120) and UseItem_Act(ai, goal, 12, 15) then
        local dist = ai:GetDist(TARGET_ENE_0)
        local attack = chooseAttack(ai, dist < 6 and {15, 15, 40, 30, 0, 0, 0, 0} or {45, 45, 5, 5, 0, 0, 0, 0})
        local distance = approachDistance[attack - 2999]
        Approach_Act(ai, goal, distance, distance + 6, 0)
        queueAttack(goal, attack)
        remember(ai, attack, 0)
        return true
    end
    return false
end
