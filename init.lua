rex.action({name='auto_group', title='Auto Group by Project', run=function()
  local result = assert(rex.exec({'/usr/bin/python3', '/Users/dt/code/github.com/rex-stuff/auto_group.py', '--apply'}))
  assert(result.ok, result.stderr)
  rex.log(result.stdout)
end})
rex.bind('ctrl+j>g', 'auto_group')

-- ~/code/dotfiles/tmux/.tmux.conf (US keyboard layout)
local function prefix(key, action, args)
  if args then
    rex.bind('ctrl+j>' .. key, action, args)
  else
    rex.bind('ctrl+j>' .. key, action)
  end
end

prefix('tab', 'client.tab.previous')
prefix('w', 'session.switch')
prefix('a', 'client.sidebar.activity.toggle')
prefix('s', 'client.sidebar.activity.by_session')
prefix('p', 'client.sidebar.activity.by_priority')
prefix('shift+\\', 'pane.split.right') -- |
prefix('-', 'pane.split.down')
prefix('shift+,', 'client.tab.move.backward')
prefix('shift+.', 'client.tab.move.forward')
prefix('ctrl+j', 'pane.focus_next')
for key, direction in pairs({h='left', j='down', k='up', l='right'}) do
  prefix('shift+' .. key, 'pane.resize', {direction=direction, amount=5})
end

-- Common tmux defaults that are still available under the custom prefix.
prefix('c', 'client.tab.new')
prefix('n', 'client.tab.next')
prefix(',', 'client.tab.rename')
prefix('z', 'pane.zoom')
for i=1,9 do prefix(tostring(i), 'client.tab.goto', {index=i}) end
for _, dir in ipairs({'left', 'right', 'up', 'down'}) do
  prefix(dir, 'pane.focus.' .. dir)
end

rex.action({name='split_quarter', title='Bottom 25%', run=function()
    local proc = assert(rex.call('com.superlogical.terminal.process', {
      session_id=rex.session_id, block_id=rex.block_id,
    }))
    local options = {cwd=assert((proc.foreground or {}).cwd, 'No terminal cwd')}
    local request = {
      session_id=rex.session_id, focus=true,
      layout={block={flavor='com.superlogical.terminal.shell', label='Bottom 25%', options=options}},
    }
    request.anchor_id, request.direction = rex.block_id, 'vertical'
    request.side, request.ratio = 'after', 0.75
    assert(rex.call('session.new_split', request))
end})
prefix('t', 'split_quarter')
