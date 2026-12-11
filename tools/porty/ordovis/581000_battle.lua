REGISTER_GOAL(GOAL_Crucible581000_Battle, "Crucible581000Battle")
REGISTER_GOAL_NO_UPDATE(GOAL_Crucible581000_Battle, 1)

local cooldowns = {
    [3000] = 10, [3003] = 12, [3004] = 10, [3005] = 10, [3006] = 10,
    [3007] = 10, [3008] = 10, [3025] = 15, [3028] = 15,
}

local function Attack(ai, goal, animation, reach)
    if reach then
        Approach_Act(ai, goal, reach, reach + 2.5, 70)
    end
    local combo = nil
    local dist = ai:GetDist(TARGET_ENE_0)
    if animation == 3000 and dist <= 4.5 then
        local roll = ai:GetRandam_Int(1, 100)
        if roll <= 60 then
            combo = 3001
        elseif roll <= 80 then
            combo = 3007
        end
    elseif animation == 3025 and dist <= 4.5 then
        combo = 3026
    end
    if combo then
        goal:AddSubGoal(GOAL_COMMON_ComboAttackTunableSpin, 10, animation, TARGET_ENE_0, DIST_Middle, -1, 25)
        if combo == 3001 then
            goal:AddSubGoal(GOAL_COMMON_ComboRepeat, 10, combo, TARGET_ENE_0, DIST_Middle, 0)
            goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, 3002, TARGET_ENE_0, DIST_Middle, 0)
        else
            goal:AddSubGoal(GOAL_COMMON_ComboFinal, 10, combo, TARGET_ENE_0, DIST_Middle, 0)
        end
    else
        goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, animation, TARGET_ENE_0, DIST_Middle, -1, 25)
    end
    local cooldown = cooldowns[animation]
    if cooldown then
        ai:SetTimer(animation - 3000, cooldown)
    end
end

local function FaceTarget(goal)
    goal:AddSubGoal(GOAL_COMMON_Turn, 2, TARGET_ENE_0, 45, 0, 0)
end

local function SideStep(ai, goal)
    goal:AddSubGoal(GOAL_COMMON_SidewayMove, ai:GetRandam_Float(1.5, 2.5),
        TARGET_ENE_0, ai:GetRandam_Int(0, 1), ai:GetRandam_Int(30, 45), true, true, 9910)
end

local bands = {
    {10, {{3005, 40, 4.1}, {3006, 40, 4.1}}},
    {7.5, {{3005, 40, 3.8}, {3006, 40, 3.8}}},
    {5, {{3000, 50, 3.1}, {3005, 10, 3.8}, {3006, 10, 3.8}, {0, 30}}},
    {4.5, {{3000, 40, 3.1}, {3004, 30, 3.8}, {0, 30}}},
    {3.5, {{3000, 25, 3.1}, {3004, 10}, {3007, 20}, {3008, 25}, {3025, 10}, {0, 30}}},
    {1, {{3000, 15}, {3003, 15}, {3004, 10}, {3007, 20}, {3008, 15}, {3025, 10}, {0, 25}}},
    {0, {{3000, 20}, {3003, 15}, {3007, 20}, {3008, 20}, {3025, 10}, {0, 25}}},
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
    if not ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_F, 120) then
        if dist <= 5 and ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_L, 120) then
            if Select(ai, goal, {{3000, 50, 2.8}, {3003, 30}, {0, 20}}) then
                return
            end
        elseif dist <= 5 and ai:IsInsideTarget(TARGET_ENE_0, AI_DIR_TYPE_R, 120) then
            if Select(ai, goal, {{3004, 40, 3.0}, {3007, 40}, {0, 30}}) then
                return
            end
        end
        FaceTarget(goal)
        if dist > 5 then
            goal:AddSubGoal(GOAL_COMMON_ApproachTarget, 2.5, TARGET_ENE_0, 3.0, TARGET_SELF, false, -1)
        end
        return
    end

    if dist < 1 and ai:IsFinishTimer(28) then
        Attack(ai, goal, 3028)
        return
    end
    for _, band in ipairs(bands) do
        if dist >= band[1] then
            if not Select(ai, goal, band[2]) then
                goal:AddSubGoal(GOAL_COMMON_ApproachTarget, 2.5, TARGET_ENE_0, 4.1, TARGET_ENE_0, false, -1)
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
    if dist <= 5 and ai:IsInterupt(INTERUPT_Damaged) and ai:IsFinishTimer(40) and roll <= 80 then
        goal:ClearSubGoal()
        ai:SetTimer(40, 2.5)
        if roll <= 30 then
            Attack(ai, goal, 3007)
        elseif roll <= 60 then
            Attack(ai, goal, 3008)
        else
            FaceTarget(goal)
            local left = ai:GetRandam_Int(0, 1) == 0
            goal:AddSubGoal(GOAL_COMMON_SpinStep, 3, left and 702 or 703,
                TARGET_ENE_0, 0, left and AI_DIR_TYPE_L or AI_DIR_TYPE_R, 4)
        end
        return true
    end
    if ai:IsInterupt(INTERUPT_UseItem) then
        if dist <= 5 and roll <= 80 then
            goal:ClearSubGoal()
            Attack(ai, goal, 3000, 3.1)
            return true
        elseif dist > 5 and dist <= 10 and roll <= 80 then
            goal:ClearSubGoal()
            Attack(ai, goal, roll <= 40 and 3005 or 3006, 4.1)
            return true
        end
    end
    return false
end
