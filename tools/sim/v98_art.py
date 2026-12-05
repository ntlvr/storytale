# v98: арт Детектива — фоны по событию, фото досье, сцены по жанру
rep('if (genre === "fantasy" && act === 1 && L && L.length > 1 && f){', 'if ((genre === "fantasy" || genre === "detective") && act === 1 && L && L.length > 1 && f){')
rep('if (act === 1 && f && genre === "fantasy"){', 'if (act === 1 && f && (genre === "fantasy" || genre === "detective")){')
rep('ground:({"@guard":107})[key]}', 'ground:genre === "fantasy" ? ({"@guard":107})[key] : undefined}')
rep('const src = ui.genre === "fantasy" && PT_IMG[id];', 'const src = (ui.genre === "fantasy" || ui.genre === "detective") && PT_IMG[id];')
rep('"art/sc/" + sceneOfBeat(b, R) + ".jpg"', 'SC_DIR() + sceneOfBeat(b, R) + ".jpg"')
rep('url(art/sc/${EDB_SCENE[i]}.jpg)', 'url(${SC_DIR()}${EDB_SCENE[i]}.jpg)')
