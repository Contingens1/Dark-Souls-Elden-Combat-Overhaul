REGISTER_GOAL(GOAL_Crucible581000_Battle, "Crucible581000Battle")
REGISTER_GOAL_NO_UPDATE(GOAL_Crucible581000_Battle, 1)

local cooldowns = {
    [3000] = 6, [3003] = 12, [3004] = 8, [3005] = 8, [3006] = 8,
    [3007] = 6, [3008] = 9, [3025] = 12, [3028] = 14,
}

-- Per-move spin tracking (inspired by Devonia c5800 gemini/porty-ai @ 81ef952):
-- short turnTime + wide frontAngle on stomps prevents jerky 602..605 turn loops;
-- 0.35s / 45 deg on sword swings pairs smoothly with turnVellocity=160.
local spinParams = {
    [3003] = {0.25, 60},
    [3007] = {0.25, 65},
    [3008] = {0.25, 90},
    [3025] = {0.25, 90},
    [3028] = {0.40, 45},
}

local function Attack(ai, goal, animation, reach)
    if reach then
        Approach_Act(ai, goal, reach, reach + 2.5, 70)
    end
    local sp = spinParams[animation] or {0.35, 45}
    local turnTime, frontAngle = sp[1], sp[2]
    local dist = ai:GetDist(TARGET_ENE_0)

    if animation == 3000 and dist <= 4.5 then
        local roll = ai:GetRandam_Int(1, 100)
        -- Standalone AttackTunableSpin for 3000 so follow-ups re-face a circling player smoothly
        goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3000, TARGET_ENE_0, DIST_Middle, turnTime, frontAngle)
        if roll <= 50 then
            goal:AddSubGoal(GOAL_COMMON_ComboAttackTunableSpin, 10, 3001, TARGET_ENE_0, DIST_Middle, 0.35, 45)
            goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3002, TARGET_ENE_0, DIST_Middle, 0)
        elseif roll <= 75 then
            goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3007, TARGET_ENE_0, DIST_Middle, 0.25, 60)
        end
    elseif animation == 3025 and dist <= 4.5 then
        goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3025, TARGET_ENE_0, DIST_Middle, turnTime, frontAngle)
        if ai:GetRandam_Int(1, 100) <= 65 then
            goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, 3026, TARGET_ENE_0, DIST_Middle, 0.35, 45)
        end
    else
        goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, animation, TARGET_ENE_0, DIST_Middle, turnTime, frontAngle)
    end
    local cooldown = cooldowns[animation]
    if cooldown then
        ai:SetTimer(animation - 3000, cooldown)
    end
end

local function FaceTarget(goal)
    goal:AddSubGoal(GOAL_COMMON_Turn, 0.6, TARGET_ENE_0, 45, 0, 0)
end

local function SideStep(ai, goal)
    goal:AddSubGoal(GOAL_COMMON_SidewayMove, ai:GetRandam_Float(1.0, 1.5),
        TARGET_ENE_0, ai:GetRandam_Int(0, 1), ai:GetRandam_Int(30, 45), true, true, 9910)
end

-- Balanced distance bands: regular stomps (3008/3025), non-spam charged wave (3028),
-- and shield bash (3003) at close/shield range with 12s cooldown.
local bands = {
    {10,  {{3005, 45, 4.1}, {3006, 45, 4.1}, {3000, 10, 3.1}}},
    {7.5, {{3005, 40, 3.8}, {3006, 40, 3.8}, {3004, 20, 3.8}}},
    {5,   {{3000, 35, 3.1}, {3005, 20, 3.8}, {3006, 20, 3.8}, {3008, 12, 3.4}, {3028, 8, 3.6}, {0, 10}}},
    {4.5, {{3000, 28, 3.1}, {3004, 22, 3.8}, {3008, 20, 3.4}, {3028, 16, 3.6}, {3025, 10, 3.4}, {0, 10}}},
    {3.5, {{3028, 24}, {3008, 22}, {3000, 20, 3.1}, {3025, 15}, {3004, 12}, {3007, 14}, {0, 10}}},
    {1,   {{3028, 24}, {3008, 22}, {3025, 15}, {3000, 16}, {3007, 16}, {3003, 14}, {3004, 10}, {0, 10}}},
    {0,   {{3008, 24}, {3028, 22}, {3025, 16}, {3007, 18}, {3000, 14}, {3003, 14}, {0, 10}}},
}

local function Select(ai, goal, choices)
    local total = 0
    local weights = {}
    for i, choice in ipairs(choices) do
        local animation, weight = choice[1], choice[2]
        if cooldowns[animation] and not ai:IsFinishTimer(animation - 3000) then
            weight = 0
        end
        weights[i] = weight
        total = total + weight
    end
    if total == 0 then
        return false
    end
    local roll = ai:GetRandam_Int(1, total)
    for i, choice in ipairs(choices) do
        roll = roll - weights[i]
        if roll <= 0 then
            if choice[1] == 0 then
                SideStep(ai, goal)
            else
                Attack(ai, goal, choice[1], choice[3])
            end
            return true
        end
    end
end

function Crucible581000Battle_Activate(ai, goal)
    local dist = ai:GetDist(TARGET_ENE_0)

    -- Anti-circling punish (inspired by Devonia c5800): when player circles to back/flank within 4.5 m,
    -- punish immediately with stomp AoE (3008/3025) or quick chop (3007) instead of looping slow turns.
    if dist <= 4.5 and ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_B, 160) then
        if Select(ai, goal, {{3008, 40}, {3007, 35}, {3025, 25}}) then
            return
        end
        -- Fallback even if timers are cooling down: snappy 3008 or 3007
        Attack(ai, goal, ai:GetRandam_Int(1, 100) <= 50 and 3008 or 3007)
        return
    end

    if not ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_F, 120) then
        if dist <= 5 and ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_L, 120) then
            if Select(ai, goal, {{3003, 35}, {3008, 30}, {3000, 25, 2.8}, {0, 10}}) then
                return
            end
        elseif dist <= 5 and ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_R, 120) then
            if Select(ai, goal, {{3007, 35}, {3008, 30}, {3004, 25, 3.0}, {0, 10}}) then
                return
            end
        end
        FaceTarget(goal)
        if dist > 5 then
            goal:AddSubGoal(GOAL_COMMON_ApproachTarget, 2.0, TARGET_ENE_0, 3.2, TARGET_SELF, false, 9910)
        end
        return
    end

    for _, band in ipairs(bands) do
        if dist >= band[1] then
            if not Select(ai, goal, band[2]) then
                goal:AddSubGoal(GOAL_COMMON_ApproachTarget, 2.0, TARGET_ENE_0, 3.6, TARGET_ENE_0, false, 9910)
            end
            return
        end
    end
end

function Crucible581000Battle_Update(ai, goal)
    return GOAL_RESULT_Continue
end

function Crucible581000Battle_Terminate(ai, goal)
end

function Crucible581000Battle_Interupt(ai, goal)
    local dist = ai:GetDist(TARGET_ENE_0)
    if not ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_F, 120) then
        return false
    end
    local roll = ai:GetRandam_Int(1, 100)
    if dist <= 5 and ai:IsInterupt(INTERUPT_SuccessGuard) and ai:IsFinishTimer(3) and roll <= 80 then
        goal:ClearSubGoal()
        Attack(ai, goal, 3003)
        return true
    end
    if dist <= 5 and ai:IsInterupt(INTERUPT_Damaged) and ai:IsFinishTimer(40) and roll <= 75 then
        goal:ClearSubGoal()
        ai:SetTimer(40, 3.0)
        if roll <= 25 then
            Attack(ai, goal, 3007)
        elseif roll <= 60 then
            Attack(ai, goal, 3008)
        else
            FaceTarget(goal)
            local left = ai:GetRandam_Int(0, 1) == 0
            goal:AddSubGoal(GOAL_COMMON_SpinStep, 2.5, left and 702 or 703,
                TARGET_ENE_0, 0, left and AI_DIR_TYPE_L or AI_DIR_TYPE_R, 4)
        end
        return true
    end
    if ai:IsInterupt(INTERUPT_UseItem) then
        if dist <= 5 and roll <= 75 then
            goal:ClearSubGoal()
            Attack(ai, goal, roll <= 45 and 3000 or 3008, 3.1)
            return true
        elseif dist > 5 and dist <= 10 and roll <= 75 then
            goal:ClearSubGoal()
            Attack(ai, goal, roll <= 40 and 3005 or 3006, 4.1)
            return true
        end
    end
    return false
end
