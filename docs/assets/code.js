// コードの表示とコピー。
// <div class="code" data-src="gas/teichi-notify/Code.gs"></div> を、GitHub にある元のファイルで埋める。
// 手順書とコードがずれないように、ページにはコードを書き写さず、毎回リポジトリから読む。
(function () {
  const RAW = 'https://raw.githubusercontent.com/iwaohig/lineworks-gas-woff-handson/main/';
  const VIEW = 'https://github.com/iwaohig/lineworks-gas-woff-handson/blob/main/';

  function copyText(text, btn) {
    const ok = () => {
      btn.textContent = 'コピーしました';
      btn.classList.add('done');
      setTimeout(() => { btn.textContent = 'コピー'; btn.classList.remove('done'); }, 2000);
    };
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(ok, () => fallback());
    } else {
      fallback();
    }
    function fallback() {
      const ta = document.createElement('textarea');
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
      ok();
    }
  }
  window.copyText = copyText;

  document.querySelectorAll('.code[data-src]').forEach(async (el) => {
    const src = el.dataset.src;
    const name = src.split('/').pop();
    el.innerHTML =
      '<div class="bar"><span class="name"></span><span class="sp"></span>' +
      '<a target="_blank" rel="noopener">GitHub で見る</a><button type="button" disabled>読み込み中</button></div>' +
      '<details><summary>中身を表示</summary><pre></pre></details>';
    el.querySelector('.name').textContent = name;
    el.querySelector('a').href = VIEW + src;
    const btn = el.querySelector('button');
    const pre = el.querySelector('pre');
    try {
      const res = await fetch(RAW + src, { cache: 'no-cache' });
      if (!res.ok) throw new Error(res.status);
      const text = await res.text();
      pre.textContent = text;
      btn.disabled = false;
      btn.textContent = 'コピー';
      btn.onclick = () => copyText(text, btn);
    } catch (e) {
      btn.textContent = '読めませんでした';
      pre.textContent = '読み込めませんでした。「GitHub で見る」から開いて、中身をコピーしてください。';
    }
  });
})();
