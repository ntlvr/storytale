// Рабочий поток прототипа: держит Python (Pyodide) и настоящий движок gigagogol/engine.py, чтобы страница не замирала.
// Вход: сообщения {n, do, args} от index.html. Выход: {n, ok} | {n, error}; пока грузится — {load: 0..1}.
// Файлы engine.txt, style.txt, bridge.txt, pack.txt, data.txt, sounds.txt кладёт рядом build.py (это .py и .txt из репозитория под именами .txt).
import { loadPyodide } from './py/pyodide.mjs';

const ready = (async () => {
  postMessage({ load: 0.1 });
  // артефакт не отдаёт .zip, поэтому библиотека Python лежит текстом base64 (build.py) и здесь снова становится архивом
  const b64 = await (await fetch(new URL('./py/stdlib.txt', self.location.href))).text();
  const zip = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  postMessage({ load: 0.3 });
  const py = await loadPyodide({ indexURL: new URL('./py/', self.location.href).href, stdLibURL: URL.createObjectURL(new Blob([zip])) });
  postMessage({ load: 0.8 });
  py.FS.mkdirTree('/g/pack');
  for (const [from, to] of [['engine', 'engine.py'], ['style', 'style.py'], ['bridge', 'bridge.py'], ['pack', 'pack/pack.txt'], ['data', 'pack/data.txt'], ['sounds', 'pack/sounds.txt']]) {
    const r = await fetch(new URL(`./${from}.txt`, self.location.href));
    if (!r.ok) throw new Error(`нет файла ${from}`);
    py.FS.writeFile('/g/' + to, await r.text());
  }
  py.runPython("import sys; sys.path.insert(0, '/g'); import bridge");
  postMessage({ load: 1 });
  return py.pyimport('bridge').call;
})();
ready.catch(e => postMessage({ fatal: String(e.message || e) }));

self.onmessage = async ({ data: { n, ...m } }) => {
  try { postMessage({ n, ok: JSON.parse((await ready)(JSON.stringify(m))) }); }
  catch (e) { postMessage({ n, error: String(e.message || e).split('\n').filter(Boolean).pop() }); }
};
