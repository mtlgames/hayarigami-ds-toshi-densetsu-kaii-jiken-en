-- Debug warp: from a cold boot, land on any scene or menu. Notes: docs/re/debug.md.
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='ep0_10001'" --frames 2800
--   SCENE = "<file>_<label>" (op ep0-ep3 kirisaki hitomi yuka ranko sukima) or a name in MENUS below.
--   AFTER = "keys:frames;..." pressed once the scene is up. NODES = frame from which every story flag
--   reads as set, so a logic diagram is complete; it also turns the menu's logic entry on. Run with --debugger:
--   the JIT may keep the old code.
--   scene_states.py passes SCENE_FLAG=0 SCENE_VAL=1: the proof is virtual (address 0), see proof() below.
--   With no SCENE (save cases) the proof is "a script is running".
-- No exec hooks: the headless fork's JIT misses them. The warp patches the New Game code in RAM instead.

local FILES = { op = 0, ep0 = 1, ep1 = 2, ep2 = 3, ep3 = 4, kirisaki = 5, hitomi = 6, yuka = 7, ranko = 8,
                sukima = 9 }
local PATCH_FILE, PATCH_LABEL = 0x2035448, 0x2035458  -- New Game handler (0x20353e4)
local STATE = 0x20c15b4          -- game state (= save slot)
local CTX = 0x20a27fc            -- script context 0: +8 label id, +0xc label offset, +0x10 pc from there
local SCRIPT = 0x20a27f8         -- pointer to the loaded script file
local GET_FLAG = 0x2018e34       -- r0 = story flag id -> 0 or 1; a logic diagram shows what its flags unlock

-- Menus. Each: base, then "keys:frames;" steps. base "boot": title idle; "title": the title menu is up;
-- "game": inside ep0_10001 with a message box waiting and the X/Y buttons shown.
local GAME = "a:6;-:300;a:6;-:300;a:6;-:300;a:6;-:300"
local MENUS = {
  title            = { base = "boot",  route = "-:600" },
  title_menu       = { base = "title", route = "-:100" },
  title_newgame    = { base = "title", route = "a:6;-:400" },
  title_select     = { base = "title", route = "a:6;-:300;right:8;-:60;a:8;-:600", unlock = true },
  title_sound_all  = { base = "title", route = "t192,145:10;-:60;a:10;-:400", unlock = true },
  title_load       = { base = "title", route = "t192,43:10;-:60;a:10;-:400" },
  title_option     = { base = "title", route = "t63,145:10;-:60;a:10;-:400" },
  title_sound      = { base = "title", route = "t192,145:10;-:60;a:10;-:400" },
  title_sound_play = { base = "title", route = "t192,145:10;-:60;a:10;-:300;a:10;-:300" },
  menu             = { base = "game",  route = "x:6;-:120" },
  menu_save        = { base = "game",  route = "start:6;-:300" },
  menu_save_ask    = { base = "game",  route = "start:6;-:200;a:6;-:200" },
  menu_saved       = { base = "game",  route = "start:6;-:200;a:6;-:120;left:6;-:20;a:6;-:400" },
  menu_load        = { base = "game",  route = "select:6;-:300" },
  menu_delete      = { base = "game",  route = "x:6;-:90;t48,47:10;-:60;a:12;-:300" },
  menu_logic       = { base = "game",  route = "x:6;-:90;t48,63:10;-:60;a:12;-:400" },
  menu_option      = { base = "game",  route = "x:6;-:90;t48,79:10;-:60;a:12;-:300" },
  menu_select      = { base = "game",  route = "x:6;-:90;t48,95:10;-:60;a:12;-:200" },
  menu_tree        = { base = "game",  route = "x:6;-:90;t156,47:10;-:40;a:6;-:300" },
  menu_db          = { base = "game",  route = "x:6;-:90;t156,63:10;-:40;a:6;-:300" },
  menu_db_entry    = { base = "game",  route = "x:6;-:90;t156,63:10;-:40;a:6;-:200;down:6;-:30;a:6;-:60;t184,90:8;-:60;a:6;-:300" },
  menu_name        = { base = "game",  route = "x:6;-:90;t156,79:10;-:40;a:6;-:300" },
  menu_title_ask   = { base = "game",  route = "x:6;-:90;t156,95:10;-:60;a:12;-:200" },
  shortcut         = { base = "game",  route = "y:6;-:120" },
  backlog          = { base = "game",  route = "a:6;-:150;a:6;-:150;r:8;-:300" },
  menu_db_all      = { base = "game",  route = "x:6;-:90;t156,63:10;-:40;a:6;-:300", unlock = true },
  menu_db_all_entry = { base = "game", route = "x:6;-:90;t156,63:10;-:40;a:6;-:200;down:6;-:30;a:6;-:60;t184,90:8;-:60;a:6;-:300", unlock = true },
  staffroll        = { base = "game",  route = "-:1500", mode = 0x27 },  -- script context 0 into the credits mode
}

local function file_label(name)
  local f, l = (name or ""):match("^(%a+%d?)_(%d+)$")
  if f and FILES[f] then return FILES[f], tonumber(l) end
end

local menu = SCENE and MENUS[SCENE]
local wfile, wlabel = file_label(menu and menu.base == "game" and "ep0_10001" or SCENE)
local scene = (SCENE ~= "" and SCENE) or nil
if scene and not menu and not wfile then error("warp.lua: no scene " .. scene) end

local queued = 0
local function press(keys, n) L.press(keys, n); queued = queued + n end
local function queue(spec)
  for keys, n in spec:gmatch("([^:;]+):(%d+)") do press(keys, tonumber(n)) end
end
if scene then
  local base = menu and menu.base or "game"
  if base == "title" then queue("-:1400") end  -- the title menu is up, nothing pressed yet
  -- New Game, then the prologue (patched to our file); the press at 900 can be ignored by the title, hence three
  -- SAVED: run with --sav; the title then highlights Continue, so New Game has to be touched
  if base == "game" and SAVED then queue("-:1400;t45,30:10;-:60;a:8;-:300;a:8;-:600")
  elseif base == "game" then queue("-:900;a:6;-:400;a:6;-:400;a:6;-:600") end
  if menu then
    if base == "game" then queue(GAME) end
    queue(menu.route)
  end
  if AFTER then queue(AFTER) end
end

-- String viewer: VIEW = "<file>:<hex offset of a 0003 message command>,..." shoots v<NNNN>.png for each message
-- (all one file per run; SCENE a label of that file). Each: write a page break just before the message in RAM,
-- point context 0 there, press A.
local BREAK = { 0xff, 6, 0xcc, 0, 1, 3, 0xff, 4, 4, 0 }  -- wait and new page, message end
local views = {}
for f, o in (VIEW or ""):gmatch("(%a+%d?):(%x+)") do
  assert(FILES[f] == wfile, "warp.lua: VIEW file differs from SCENE's")
  views[#views + 1] = tonumber(o, 16)
end
local VIEW_START, VIEW_STEP = 2600, 240
if #views > 0 then
  press("-", VIEW_START - queued)
  -- two presses per message: the first ends the box's current wait, the second the written page break
  for _ = 1, #views do press("a", 8); press("-", 30); press("a", 8); press("-", VIEW_STEP - 46) end
end

local reached, original = false, nil
local function proof()
  if menu then return reached and L.route_done() end
  -- save cases pass EXPECT = the label the edited save starts at: the loaded script must be in that chapter
  if EXPECT then return math.floor(memory.readdword(CTX + 8) / 1000) == math.floor(EXPECT / 1000) end
  return reached
end

local mode_at = menu and menu.mode and queued - 1500  -- the frame the route's wait starts
local last
L.on_frame(function(n)
  -- unlock: every flag in the live system data (RAM 0x20C1A54 = save offset 0; 0x212B1A8 is only the read buffer),
  -- which opens Scenario Select, every database entry and more of the sound room
  if menu and menu.unlock and n == 1200 then
    for a = 0x20c1a64, 0x20c22e8, 4 do memory.writedword(a, 0xFFFFFFFF) end
  end
  if n == mode_at then
    memory.writebyte(CTX, menu.mode)
    memory.writebyte(CTX + 1, 0)
  end
  if wfile and n == 100 then
    original = { [PATCH_FILE] = memory.readdword(PATCH_FILE) }
    for a = PATCH_LABEL, PATCH_LABEL + 12, 4 do original[a] = memory.readdword(a) end
    memory.writedword(PATCH_FILE, 0xE3A00000 + wfile)     -- mov r0, #file
    memory.writedword(PATCH_LABEL, 0xE59F0004)            -- ldr r0, [pc, #4] (the word at 0x2035464)
    memory.writedword(PATCH_LABEL + 4, 0xEA000001)        -- b 0x2035468 (start label r0)
    memory.writedword(PATCH_LABEL + 8, 0xE1A00000)        -- nop
    memory.writedword(PATCH_LABEL + 12, wlabel)
  end
  if wfile and not reached then
    if memory.readdword(CTX + 8) == wlabel then
      reached = true
      -- put the New Game code back: the in-game Scenario Select runs the same handler
      for a, word in pairs(original or {}) do memory.writedword(a, word) end
      -- A chapter loads its logic diagram (07DC clear, 07D8 n) near its start. Warping past that leaves the diagram
      -- screens empty, so run the last load before this label first: 12 bytes written in front of the label.
      local base, label_at = memory.readdword(SCRIPT), memory.readdword(CTX + 0xc)
      local diagram
      for a = 8 + 8 * memory.readdword(base + 4), label_at - 4, 4 do
        if memory.readdword(base + a) == 0x07D806FF then diagram = memory.readword(base + a + 4) end
      end
      if diagram then
        local code = { 0xff, 4, 0xdc, 7, 0xff, 6, 0xd8, 7, diagram % 256, math.floor(diagram / 256), 0, 0 }
        if NODES then  -- 07D7 1: the menu's logic entry is on
          for _, b in ipairs({ 0xff, 6, 0xd7, 7, 1, 0, 0, 0 }) do code[#code + 1] = b end
        end
        local at = label_at - #code
        for j, b in ipairs(code) do
          memory.writebyte(base + at + j - 1, b)
        end
        memory.writedword(CTX + 0xc, at)
        memory.writedword(CTX + 0x10, 0)
      end
      -- the game writes the current file (+1) into the state's bits 11..14 and puts it in every save
      local bits = memory.readdword(STATE + 0x4a8)
      memory.writedword(STATE + 0x4a8, bits - bits % 0x8000 + bits % 0x800 + (wfile + 1) * 0x800)
      L.log(string.format("WARP %s frame %d state4a8=%x", scene, n, memory.readdword(STATE + 0x4a8)))
    end
  elseif not wfile then
    reached = menu ~= nil or (not scene and memory.readdword(CTX + 8) ~= 0)
  end
  if n == NODES then
    memory.writedword(GET_FLAG, 0xE3A00001)      -- mov r0, #1
    memory.writedword(GET_FLAG + 4, 0xE12FFF1E)  -- bx lr
  end
  local k = n - VIEW_START
  local i = math.floor(k / VIEW_STEP) + 1
  if k >= 0 and views[i] and k % VIEW_STEP == 0 then
    local at = views[i] - #BREAK
    local base = memory.readdword(SCRIPT)
    for j, b in ipairs(BREAK) do memory.writebyte(base + at + j - 1, b) end
    memory.writedword(CTX + 0xc, at)
    memory.writedword(CTX + 0x10, 0)
  elseif k > 0 and views[i] and k % VIEW_STEP == VIEW_STEP - 5 then
    L.shot(string.format("v%04d.png", i))
    L.log(string.format("VIEW %d %x", i, views[i]))
  end
  if SCENE_FLAG then
    local ok = proof()
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (scene or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
