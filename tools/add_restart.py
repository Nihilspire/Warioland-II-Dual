"""RESTART STAGE: a hidden state (stage.st) the moment a stage starts, right after its card; the pause menu loads it.
Also the launcher backdrop's edge sampling and footer colour."""
R = '/home/claude/wl2-dual/'


def edit(path, pairs):
    s = open(R + path).read().replace('\r\n', '\n')
    for a, b in pairs:
        assert s.count(a) == 1, (path, s.count(a), a[:90])
        s = s.replace(a, b)
    open(R + path, 'w', newline='\n').write(s)
    print('edited', path)


edit('app/src/com/jack/wl2dual/MainActivity.java', [
    ('''                    int rr = Native.runFrame(held | turbo, px);
                    if (codeCoins) applyCodes();''', '''                    int rr = Native.runFrame(held | turbo, px);
                    if (codeCoins) applyCodes();
                    watchStageStart();'''),
    ('''        private void publish(int w, int h) {''', '''        /** RESTART STAGE: a hidden state (stage.st) the moment a stage starts, on the first frame of play after its card
         *  ($C6F1 3, $C6F2 $0B, then $x1; WL2-RAM.md "States"). The pause menu offers it while that stage is on. */
        private boolean cardSeen;
        private void watchStageStart() {
            int m = Native.peek(Gb.STATE), sub = Native.peek(Gb.SUB);
            if (m != 3) { cardSeen = false; return; }
            if (sub == 0x0B) { cardSeen = true; return; }
            if (cardSeen && (sub & 0x0F) == 1) {
                cardSeen = false;
                int stage = Native.peek(Gb.STAGE);
                if (Native.stateSave(new File(stateDir, "stage.st").getAbsolutePath()) == 0) prefs.edit().putInt("restartStage", stage).apply();
            }
        }

        private void publish(int w, int h) {'''),
    ('''                o.put("devUsed", devUsed);''', '''                o.put("devUsed", devUsed);
                o.put("restart", started && Native.peek(Gb.STATE) == 3 && prefs.getInt("restartStage", -1) == Native.peek(Gb.STAGE)
                        && new File(stateDir, "stage.st").exists());'''),
    ('''        @JavascriptInterface public String thumb(int slot) { return slotThumb(slot); }
        @JavascriptInterface public void quit() {''', '''        @JavascriptInterface public String thumb(int slot) { return slotThumb(slot); }
        /** RESTART STAGE: back to the moment this stage started (stage.st, taken as its card ended). */
        @JavascriptInterface public boolean restart() {
            final File f = new File(stateDir, "stage.st");
            if (!started || !f.exists()) return false;
            final boolean[] ok = { false };
            emu.call(new Runnable() { public void run() { ok[0] = Native.stateLoad(f.getAbsolutePath()) == 0; } }, 3000);
            if (ok[0]) ui.post(new Runnable() { public void run() { closeMenu(); game.showOsd("STAGE RESTARTED"); } });
            return ok[0];
        }
        @JavascriptInterface public void quit() {'''),
])
edit('app/assets/menu/menu.js', [
    ('''        rows.push({ label: 'SAVE STATES', fn: function () { go('states'); } });     // 0.60: one page, SAVE and LOAD on each card''',
     '''        rows.push({ label: 'SAVE STATES', fn: function () { go('states'); } });     // one page, SAVE and LOAD on each card
        if (info.restart) rows.push({ label: 'RESTART STAGE', fn: function () { ask('START THIS STAGE AGAIN?', function () { H0.restart(); }); } });'''),
    # carry the title's rows out from a few pixels in: its own first and last columns are a dark edge
    ('''        var tx = Math.max(0, Math.min(159, xx - ox)), s = (ty * 160 + tx) * 4, o = (yy * W + xx) * 4;''',
     '''        var tx = xx - ox < 0 ? 6 : xx - ox > 159 ? 153 : xx - ox, s = (ty * 160 + tx) * 4, o = (yy * W + xx) * 4;'''),
    ('''      G.text(ctx, 'v' + (info.version || ''), 4, H - 10, C.lgrey);''',
     '''      ctx.fillStyle = 'rgba(16,8,24,0.55)'; ctx.fillRect(0, H - 12, W, 12);
      G.text(ctx, 'v' + (info.version || ''), 4, H - 10, C.lgrey);'''),
])
