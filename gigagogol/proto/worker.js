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

// Пока игрок выбирает ответ, считаем следующий вопрос для каждого варианта (bridge.py guess()), а после книги — экран героев.
// jobs = очередь таких заготовок. Между ними поток отпускаем (setTimeout), поэтому нажатие ждёт не больше одной; новое сообщение очередь сбрасывает.
let jobs = [], timer = 0;
const pump = call => { clearTimeout(timer); timer = setTimeout(() => {
  if (!jobs.length) return;
  try { call(JSON.stringify({ do: 'guess', args: jobs.shift() })); } catch { /* не вышло заранее — посчитаем по нажатию */ }
  pump(call); }, 0); };

function plan(m, got) {                          // m = сообщение страницы, got = ответ на него -> какие вопросы могут понадобиться следующими
  if (m.do === 'write' && !got.error) { const [, , plot, , sad, skills] = m.args; return [[[], plot, sad, skills]]; }
  if (m.do !== 'ask' || m.args[0].filter(p => !p[2]).length > 1) return [];    // после третьего ответа вопросов нет, там пишется книга
  const [picks, ...rest] = m.args, own = got.auto ? [[...got.auto, 1]] : [];
  return got.options.map(o => [[...picks, ...own, [got.cat, o.id]], ...rest]);
}

self.onmessage = async ({ data: { n, ...m } }) => {
  jobs = [];
  try {
    const call = await ready, ok = JSON.parse(call(JSON.stringify(m)));
    postMessage({ n, ok });
    jobs = plan(m, ok); pump(call);
  } catch (e) { postMessage({ n, error: String(e.message || e).split('\n').filter(Boolean).pop() }); }
};
