const fs = require('fs');
const path = require('path');

const TOKEN = process.env.GH_TOKEN;
if (!TOKEN) { console.error('NO TOKEN'); process.exit(1); }

const OWNER = 'Maoshangtian';
const REPO = 'yamada-ryo-desktop-pet';
const ROOT = 'E:\\WorkBuddy\\2026-11-19-09-50-35';
const API = 'https://api.github.com';

const EXCL_DIRS = new Set(['build', 'build_dbg', 'build_share', 'dist', 'dist_dbg', 'dist_dir', 'dist_share', '分享版', 'previews', '__pycache__', '.git', '.workbuddy']);
const EXCL_EXT = new Set(['.pyc', '.exe', '.zip', '.7z', '.rar']);
const EXCL_PREFIX = ['tools\\shots\\', 'tools/git/', 'tools/shots/', 'tools\\git\\'];

const sleep = ms => new Promise(r => setTimeout(r, ms));

async function gh(p, opt = {}) {
  const url = p.startsWith('http') ? p : API + p;
  let lastErr;
  for (let i = 0; i < 5; i++) {
    try {
      const res = await fetch(url, {
        ...opt,
        headers: {
          Authorization: 'Bearer ' + TOKEN,
          'User-Agent': 'doubao-agent',
          Accept: 'application/vnd.github+json',
          'Content-Type': 'application/json',
          ...(opt.headers || {})
        }
      });
      const txt = await res.text();
      if (res.ok) return txt ? JSON.parse(txt) : {};
      if (res.status === 401 || res.status === 403 || res.status === 408 || res.status === 429 || res.status >= 500) {
        lastErr = new Error(res.status + ' ' + p + ' ' + txt.slice(0, 200));
        await sleep(2500 * (i + 1));
        continue;
      }
      throw new Error(res.status + ' ' + p + '\n' + txt.slice(0, 600));
    } catch (e) {
      lastErr = e;
      if (String(e.message).startsWith('4')) throw e;
      await sleep(1000 * (i + 1));
    }
  }
  throw lastErr;
}

function walk(dir, rel, out) {
  let ents;
  try { ents = fs.readdirSync(dir, { withFileTypes: true }); } catch { return; }
  for (const e of ents) {
    const full = path.join(dir, e.name);
    const r = rel ? rel + '/' + e.name : e.name;
    if (e.isDirectory()) {
      if (EXCL_DIRS.has(e.name)) continue;
      if (EXCL_PREFIX.some(p => (r + '/').startsWith(p))) continue;
      walk(full, r, out);
    } else {
      const ext = path.extname(e.name).toLowerCase();
      if (EXCL_EXT.has(ext)) continue;
      if (EXCL_PREFIX.some(p => r.startsWith(p))) continue;
      let st;
      try { st = fs.statSync(full); } catch { continue; }
      if (st.size > 95 * 1024 * 1024) { console.log('SKIP huge: ' + r); continue; }
      out.push({ full, rel: r, size: st.size });
    }
  }
}

async function pool(items, n, fn) {
  let idx = 0, done = 0;
  const total = items.length;
  const workers = Array.from({ length: n }, async () => {
    while (true) {
      const k = idx++;
      if (k >= total) return;
      await fn(items[k], k);
      done++;
      if (done % 25 === 0) console.log(`blobs ${done}/${total}`);
    }
  });
  await Promise.all(workers);
}

(async () => {
  const files = [];
  walk(ROOT, '', files);
  const totalMB = files.reduce((s, f) => s + f.size, 0) / 1024 / 1024;
  console.log(`files=${files.length} totalMB=${totalMB.toFixed(1)}`);

  const extra = [
    {
      rel: '.gitignore',
      content: [
        '# 构建产物',
        'build/', 'build_dbg/', 'build_share/',
        'dist/', 'dist_dbg/', 'dist_dir/', 'dist_share/',
        '分享版/',
        '# 打包压缩包',
        '*.zip', '*.exe', '*.7z',
        '# 预览与截图',
        'previews/', 'tools/shots/',
        '# Python',
        '__pycache__/', '*.pyc',
        '# 编辑器',
        '.workbuddy/', '.idea/', '.vscode/'
      ].join('\n') + '\n'
    },
    {
      rel: 'README.md',
      content: [
        '# 猫耳山田凉桌宠',
        '',
        'PyQt5 纯自绘桌面宠物，雾蓝 + 灰 + 暖白液态玻璃风格，界面全中文。',
        '',
        '## 运行',
        '',
        '```bash',
        'pip install PyQt5 Pillow numpy',
        'python desktop_pet.py',
        '```',
        '',
        '## 结构',
        '',
        '- `desktop_pet.py` 主程序（窗口、表情、动作、渲染）',
        '- `ui_kit.py` 自绘控件与液态玻璃风格',
        '- `action_fx.py` 动作特效',
        '- `pet_chat.py` / `pet_llm.py` / `pet_memory.py` / `pet_tools.py` / `pet_voice.py` 对话、记忆、工具与语音',
        '- `pet_assets/` 立绘与素材',
        '- `tools/` 开发期建模、截图、打包脚本',
        '',
        '## 特性',
        '',
        '- 九个表情：平常 / 开心 / 脸红 / 困倦 / 无聊 / 无语 / 惊讶 / 生气 / 星星眼',
        '- 表情专属闭眼帧，眨眼不跳脸',
        '- 摸头后脸脸红 3~8 秒',
        '- 纯自绘，不使用原生控件',
        ''
      ].join('\n')
    }
  ];

  const entries = [];
  for (const ex of extra) {
    entries.push({ rel: ex.rel, sha: null, content: Buffer.from(ex.content, 'utf8') });
  }
  for (const f of files) entries.push({ rel: f.rel, sha: null, file: f.full });

  let n = 0;
  await pool(entries, 2, async (it) => {
    const buf = it.content ? it.content : fs.readFileSync(it.file);
    const r = await gh(`/repos/${OWNER}/${REPO}/git/blobs`, {
      method: 'POST',
      body: JSON.stringify({ content: buf.toString('base64'), encoding: 'base64' })
    });
    it.sha = r.sha;
    n++;
    await sleep(120);
  });
  console.log('blobs done: ' + n);
  fs.writeFileSync(path.join(__dirname, '_gh_tree.json'), JSON.stringify(entries.map(e => ({ path: e.rel, mode: '100644', type: 'blob', sha: e.sha }))));

  const tree = await gh(`/repos/${OWNER}/${REPO}/git/trees`, {
    method: 'POST',
    body: JSON.stringify({ tree: entries.map(e => ({ path: e.rel, mode: '100644', type: 'blob', sha: e.sha })) })
  });
  console.log('tree: ' + tree.sha);

  const commit = await gh(`/repos/${OWNER}/${REPO}/git/commits`, {
    method: 'POST',
    body: JSON.stringify({ message: '初始化：猫耳山田凉桌宠 PyQt5 桌宠源码与素材', tree: tree.sha, parents: [] })
  });
  console.log('commit: ' + commit.sha);

  let ref = null;
  try { ref = await gh(`/repos/${OWNER}/${REPO}/git/ref/heads/main`); } catch (e) { ref = null; }

  if (ref && ref.object) {
    await gh(`/repos/${OWNER}/${REPO}/git/refs/heads/main`, { method: 'PATCH', body: JSON.stringify({ sha: commit.sha, force: true }) });
    console.log('ref updated');
  } else {
    await gh(`/repos/${OWNER}/${REPO}/git/refs`, { method: 'POST', body: JSON.stringify({ ref: 'refs/heads/main', sha: commit.sha }) });
    console.log('ref created');
  }
  console.log('OK https://github.com/' + OWNER + '/' + REPO);
})().catch(e => { console.error('FAILED: ' + e.message); process.exit(1); });
