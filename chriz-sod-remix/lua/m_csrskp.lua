-- chriz-sod-remix component 910: optional SoD skip modal menu controller (EEex).
-- Standalone CSRSKIP.MENU loaded after UI.MENU; zero edits to UI.MENU and zero
-- Infinity_FetchString calls during startup (safe on all languages and UI mods).
--
-- Global contract written on confirmation (identical to csrskip.dlg fallback):
--   CSR_SKIP_CHOICE        2 = Play SoD, 3 = Skip SoD (keep XP), 1 = Skip SoD (+250k XP)
--   CSR_SOD_SKIPPED        0 = Play SoD, 1 = Skipped SoD
--   CSR_SOD_SKIP_XP_BOOST  0 = No XP boost, 1 = +250,000 XP boost applied in BG2
--   CSR_SKIP_UI_OPEN       1 = modal open (suppresses dialog fallback), 2 = confirmed

CSRSkip = CSRSkip or {}
CSRSkip._loaded = false
CSRSkip.step = 0
CSRSkip.pendingChoice = 0

CSRSkip.L = {
    title_main = [=[%csr910_title_main%]=],
    body_main = [=[%csr910_body_main%]=],

    btn_play = [=[%csr910_btn_play%]=],
    sub_play = [=[%csr910_sub_play%]=],

    btn_skip_keep = [=[%csr910_btn_skip_keep%]=],
    sub_skip_keep = [=[%csr910_sub_skip_keep%]=],

    btn_skip_boost = [=[%csr910_btn_skip_boost%]=],
    sub_skip_boost = [=[%csr910_sub_skip_boost%]=],

    title_confirm_2 = [=[%csr910_title_confirm_2%]=],
    body_confirm_2 = [=[%csr910_body_confirm_2%]=],
    detail_confirm_2 = [=[%csr910_detail_confirm_2%]=],

    title_confirm_3 = [=[%csr910_title_confirm_3%]=],
    body_confirm_3 = [=[%csr910_body_confirm_3%]=],
    detail_confirm_3 = [=[%csr910_detail_confirm_3%]=],

    title_confirm_1 = [=[%csr910_title_confirm_1%]=],
    body_confirm_1 = [=[%csr910_body_confirm_1%]=],
    detail_confirm_1 = [=[%csr910_detail_confirm_1%]=],

    btn_confirm = [=[%csr910_btn_confirm%]=],
    btn_back = [=[%csr910_btn_back%]=],
}

function CSRSkip._OnOpen()
    if CSRSkip.step ~= 0 and CSRSkip.step ~= 1 then
        CSRSkip.step = 0
    end
end

function CSRSkip.GetTitle()
    if CSRSkip.step == 1 then
        return CSRSkip.L["title_confirm_" .. tostring(CSRSkip.pendingChoice)] or CSRSkip.L.title_main
    end
    return CSRSkip.L.title_main
end

function CSRSkip.GetBody()
    if CSRSkip.step == 1 then
        return CSRSkip.L["body_confirm_" .. tostring(CSRSkip.pendingChoice)] or CSRSkip.L.body_main
    end
    return CSRSkip.L.body_main
end

function CSRSkip.GetConfirmDetail()
    if CSRSkip.step == 1 then
        return CSRSkip.L["detail_confirm_" .. tostring(CSRSkip.pendingChoice)] or ""
    end
    return ""
end

function CSRSkip.Select(choice)
    if choice ~= 1 and choice ~= 2 and choice ~= 3 then return end
    CSRSkip.pendingChoice = choice
    CSRSkip.step = 1
end

function CSRSkip.Back()
    CSRSkip.pendingChoice = 0
    CSRSkip.step = 0
end

function CSRSkip.Confirm()
    local c = CSRSkip.pendingChoice
    if c ~= 1 and c ~= 2 and c ~= 3 then return end
    local skipped = (c == 1 or c == 3) and 1 or 0
    local xpBoost = (c == 1) and 1 or 0
    if type(EEex_GameState_SetGlobalInt) == "function" then
        EEex_GameState_SetGlobalInt("CSR_SOD_SKIPPED", skipped)
        EEex_GameState_SetGlobalInt("CSR_SOD_SKIP_XP_BOOST", xpBoost)
        EEex_GameState_SetGlobalInt("CSR_SKIP_CHOICE", c)
        EEex_GameState_SetGlobalInt("CSR_SKIP_UI_OPEN", 2)
    end
    CSRSkip.step = 0
    CSRSkip.pendingChoice = 0
    if type(Infinity_IsMenuOnStack) == "function" and Infinity_IsMenuOnStack("CSR_SKIP_MENU") then
        Infinity_PopMenu("CSR_SKIP_MENU")
    end
end

local function loadMenu()
    if type(EEex_Menu_LoadFile) ~= "function" then
        CSRSkip._loaded = false
        return false
    end
    local ok, err = pcall(EEex_Menu_LoadFile, "CSRSKIP")
    if ok then
        CSRSkip._loaded = true
        return true
    end
    CSRSkip._loaded = false
    print("[CSR Skip] Failed to load CSRSKIP.MENU: " .. tostring(err))
    return false
end

-- Called from csrskask.bcs via EEex_LuaAction("CSRSkip.Open()").
-- Must return nothing: EEex_LuaAction treats a return value as action status.
function CSRSkip.Open()
    if not EEex_Active then return end
    if type(Infinity_PushMenu) ~= "function" or type(EEex_GameState_SetGlobalInt) ~= "function" then
        return
    end
    if not CSRSkip._loaded then
        if not loadMenu() then return end
    end
    CSRSkip.step = 0
    CSRSkip.pendingChoice = 0
    EEex_GameState_SetGlobalInt("CSR_SKIP_UI_OPEN", 1)
    if type(Infinity_IsMenuOnStack) ~= "function" or not Infinity_IsMenuOnStack("CSR_SKIP_MENU") then
        local ok, err = pcall(Infinity_PushMenu, "CSR_SKIP_MENU")
        if not ok then
            print("[CSR Skip] Failed to push CSR_SKIP_MENU: " .. tostring(err))
            EEex_GameState_SetGlobalInt("CSR_SKIP_UI_OPEN", 0)
        end
    end
end

if EEex_Active and type(EEex_Menu_AddAfterMainFileLoadedListener) == "function" then
    EEex_Menu_AddAfterMainFileLoadedListener(function()
        loadMenu()
    end)
    if type(EEex_Menu_AddAfterMainFileReloadedListener) == "function" then
        EEex_Menu_AddAfterMainFileReloadedListener(function()
            loadMenu()
        end)
    end
end
