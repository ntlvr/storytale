# v99: Детектив — фото, лента и перки для событий расследования
rep('''  const C = b => { switch (b.kind){
    case "start": return ["village","dawn"];''', '''  const C = b => { if (SIMG_CUR === "detective"){ const d = dScene(b, R, fin, cp, vp); if (d) return d; } switch (b.kind){
    case "start": return ["village","dawn"];''')
rep('b.ph = pick[0] === "@" ? pick.slice(1) : "art/sc/" + pick + ".jpg";', 'b.ph = pick[0] === "@" ? pick.slice(1) : SC_DIR() + pick + ".jpg";')
rep('''function sceneOfBeat(b, R){
  const fin = (ui.edBeats || []).find(x => x.kind === "finale");
''', '''function sceneOfBeat(b, R){
  const fin = (ui.edBeats || []).find(x => x.kind === "finale");
  if (SIMG_CUR === "detective"){ const d = dScene(b, R, fin, () => null, null); if (d && d.find(Boolean)) return d.find(Boolean); }
''')
rep('url(${SC_DIR()}${EDB_SCENE[i]}.jpg)', 'url(${SC_DIR()}${(SIMG_CUR === "detective" ? EDB_SCENE_D : EDB_SCENE)[i]}.jpg)')
rep('put("revenge", b => b.kind === "goal");', 'put("revenge", b => b.kind === "goal"); put("herring", b => b.kind === "cleared" || b.kind === "doubt" || b.kind === "false"); put("mole", b => b.kind === "twist"); put("cheat", b => b.kind === "twist"); put("wrongman", b => b.kind === "finale");')
rep("""["Акт II", "Испытания", 5, 8]""", """["Акт II", ACT_NAMES[1], 5, 8]""")

# v114: в Детективе (кроме драки Корда с громилами) атака — короткий шаг вперёд, а не рывок с ударом
rep('const rng = /archer|wizard|rebel|mage|witch|inspector|reporter|widow|singer|newsboy|detective-lt/.test(kind)', 'const rng = (typeof detMind === "function" && detMind()) || /archer|wizard|rebel|mage|witch|inspector|reporter|widow|singer|newsboy|detective-lt/.test(kind)')
