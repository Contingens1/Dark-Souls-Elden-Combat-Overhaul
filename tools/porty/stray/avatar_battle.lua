GOAL_GreaterDemon223000_Battle = 223000
REGISTER_GOAL(GOAL_GreaterDemon223000_Battle, "GreaterDemon223000Battle")
REGISTER_GOAL_NO_UPDATE(GOAL_GreaterDemon223000_Battle, 1)

local isolatedAction = nil
local includeOriginal = false
local distance = {7, 7, 5, 5, 12, 0, 7, 5, 10, 4}
local firstAttack = {3000, 3001, 3002, 3003, 3004, 3005, 3000, 3002, 3006, 3007}
local lastAttack = {0, 0, 0, 0, 0, 0, 3010, 3012, 0, 0}
-- The final two weights are the original front wave and strike followed by a wave.
local close = {8, 11, 12, 17, 0, 19, 10, 23, 0, 7}
local middle = {14, 14, 14, 17, 0, 0, 18, 23, 7, 5}
local reach = {11, 17, 8, 9, 24, 0, 17, 14, 7, 0}
local far = {8, 14, 8, 6, 48, 0, 11, 5, 0, 0}
local flank = {22, 23, 21, 20, 0, 14, 0, 0, 0, 5}
local itemClose = {15, 15, 40, 30, 0, 0, 0, 0, 0, 0}
local itemFar = {45, 45, 5, 5, 0, 0, 0, 0, 0, 0}
local lastFirst, lastFinal, waveRecovery = 0, 1, 2

local function choose(ai, weights)
    local priorFirst, priorFinal = ai:GetNumber(lastFirst), ai:GetNumber(lastFinal)
    local eligible = {}
    local total = 0
    local originalReady = includeOriginal and ai:GetNumber(waveRecovery) <= 0
    for action = 1, table.getn(firstAttack) do
        local attack = firstAttack[action]
        local weight = weights[action]
        if attack == priorFirst or attack == priorFinal or (action >= 9 and not originalReady) then
            weight = 0
        end
        total = total + weight
        eligible[action] = weight
    end
    local roll = ai:GetRandam_Int(1, total)
    for action = 1, table.getn(firstAttack) do
        roll = roll - eligible[action]
        if roll <= 0 then return action end
    end
end

local function queue(ai, goal, action)
    local attack = firstAttack[action]
    local range = distance[action]
    Approach_Act(ai, goal, range, range + 6, 0)
    if action == 7 then
        goal:AddSubGoal(GOAL_COMMON_ComboAttack, 10, attack, TARGET_ENE_0, DIST_Middle, 0)
        goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3010, TARGET_ENE_0, DIST_Middle, 0)
    elseif action == 8 then
        goal:AddSubGoal(GOAL_COMMON_ComboAttack, 10, attack, TARGET_ENE_0, DIST_Middle, 0)
        goal:AddSubGoal(GOAL_COMMON_ComboRepeat, 10, 3011, TARGET_ENE_0, DIST_Middle, 0)
        goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3012, TARGET_ENE_0, DIST_Middle, 0)
    elseif action == 6 or attack == 3007 then
        goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, attack, TARGET_ENE_0, DIST_Middle, 0, -1)
    elseif attack == 3006 then
        goal:AddSubGoal(GOAL_COMMON_Attack, 10, attack, TARGET_ENE_0, DIST_Far, 0)
    else
        goal:AddSubGoal(GOAL_COMMON_Attack, 10, attack, TARGET_ENE_0, DIST_Middle, 0)
    end
    ai:SetNumber(lastFirst, attack)
    ai:SetNumber(lastFinal, lastAttack[action])
    if action >= 9 then
        ai:SetNumber(waveRecovery, 3)
    elseif includeOriginal and ai:GetNumber(waveRecovery) > 0 then
        ai:SetNumber(waveRecovery, ai:GetNumber(waveRecovery) - 1)
    end
end

function GreaterDemon223000Battle_Activate(ai, goal)
    if ai:GetEventRequest(0) == 10 then
        goal:AddSubGoal(GOAL_COMMON_MoveToSomewhere, 20, POINT_MOVE_POINT, AI_DIR_TYPE_CENTER, 2, TARGET_SELF, true)
        return
    end
    if isolatedAction then
        queue(ai, goal, isolatedAction)
        return
    end
    local dist = ai:GetDist(TARGET_ENE_0)
    local front = ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_F, 120)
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
    elseif dist < 11 then
        weights = reach
    else
        weights = far
    end
    local action = choose(ai, weights)
    if not front and action ~= 6 and action ~= 10 then
        goal:AddSubGoal(GOAL_COMMON_Turn, 2, TARGET_ENE_0, 35, 0, 0)
    end
    queue(ai, goal, action)
end

function GreaterDemon223000Battle_Update(ai, goal)
    return GOAL_RESULT_Continue
end

function GreaterDemon223000Battle_Terminate(ai, goal)
end

function GreaterDemon223000Battle_Interupt(ai, goal)
    if isolatedAction or ai:GetEventRequest(0) == 10 then
        return false
    end
    if FindAttack_Step(ai, goal, 3, 5, 100, 0, 0, 6) or Damaged_Step(ai, goal, 3, 5, 100, 0, 0, 6) then
        return true
    end
    if ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_F, 120) and UseItem_Act(ai, goal, 12, 15) then
        queue(ai, goal, choose(ai, ai:GetDist(TARGET_ENE_0) < 6 and itemClose or itemFar))
        return true
    end
    return false
end
