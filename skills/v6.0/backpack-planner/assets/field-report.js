(() => {
  const all = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const checks = all("input[type=checkbox]");
  const gear = all("[data-mass]");
  const group = item => item.closest(".sheet").dataset.group;
  const sameKit = element => gear.filter(box => group(box) === group(element));
  const key = "shanxing.plan.v5." + document.body.dataset.plan;
  const saved = document.querySelector("#saved");
  const transient = "本次勾选仅在此页面有效，离开前请打印或保存 PDF。";
  let local = true;

  try {
    const flags = JSON.parse(localStorage.getItem(key) || "[]");
    if (Array.isArray(flags) && flags.length === checks.length)
      checks.forEach((box, i) => box.checked = flags[i] === true);
  } catch {
    local = false;
  }

  function update(write) {
    const checked = checks.filter(box => box.checked).length;
    if (write && local) {
      try {
        localStorage.setItem(key, JSON.stringify(checks.map(box => box.checked)));
      } catch {
        local = false;
      }
    }
    saved.textContent = checks.length
      ? "全部核对项 " + checked + " / " + checks.length + "　" + (local ? "勾选保存在当前浏览器。" : transient)
      : "";
    for (const tally of all(".tally")) {
      const list = sameKit(tally);
      const selected = list.filter(box => box.checked);
      const packed = selected.filter(box => ["背负", "随行"].includes(box.dataset.zone));
      const unknown = packed.filter(box => box.dataset.mass === "").length;
      const grams = packed.reduce((s, box) => s + Number(box.dataset.mass), 0);
      tally.textContent = "本组装备已核对 " + selected.length + " / " + list.length + " 项　已勾选入包物品 " +
        (grams / 1000).toFixed(3) + " kg" + (unknown ? "，另有 " + unknown + " 项待称" : "") +
        "（只算背负和随行）";
    }
  }
  checks.forEach(box => box.addEventListener("change", () => update(true)));
  update(false);

  function reset(list, question) {
    if (!window.confirm(question)) return;
    for (const box of list) box.checked = false;
    update(true);
  }
  const resetAll = document.querySelector("[data-action=reset]");
  resetAll.hidden = !checks.length;
  resetAll.onclick = () => reset(checks, "重置本计划全部勾选？联络卡文字会保留。");
  for (const btn of all("[data-action=clear]")) {
    btn.onclick = () => reset(sameKit(btn), "清除本组装备勾选？其他核对项会保留。");
  }

  for (const group of all(".cases-block")) {
    const buttons = all("[data-sim]", group);
    const show = selected => {
      for (const button of buttons) {
        const active = button === selected;
        button.setAttribute("aria-pressed", String(active));
        document.getElementById(button.getAttribute("aria-controls")).classList.toggle("selected", active);
      }
    };
    buttons.forEach(button => button.onclick = () => show(button));
    show(buttons[0]);
    group.classList.add("active");
  }

  document.querySelector("[data-action=print]").onclick = () => window.print();
})();

(() => {
  const pad = n => String(n).padStart(2, '0');
  const clock = m => m < 0 || m >= 1440 ? '跨日，需重排' : pad(Math.floor(m / 60)) + ':' + pad(m % 60);
  const delta = m => m === 0 ? '刚好够用' : (m < 0 ? '还差' : '还剩') + Math.abs(m) + '分钟';
  for (const box of document.querySelectorAll('.turn-trial')) {
    const extra = box.querySelector('[data-trial="extra"]');
    const delay = box.querySelector('[data-trial="delay"]');
    const [verdict, times, margins] = box.querySelector('output').children;
    const base = box.dataset;
    function update() {
      for (const field of [extra, delay]) {
        const value = field.value + '分钟';
        field.previousElementSibling.textContent = value;
        field.setAttribute('aria-valuetext', value);
      }
      const added = extra.valueAsNumber;
      const late = delay.valueAsNumber;
      const ready = Number(base.ready) + late;
      const turn = Number(base.turn) - added;
      const daily = Number(base.slack) - added - late;
      const slack = turn - ready;
      const margin = Math.min(daily, slack);
      box.classList.toggle('overdue', margin < 0);
      verdict.textContent = margin < 0 ? '时间不够，需要调整行程。' :
        margin === 0 ? '刚好能按时完成，不能再晚了。' : '两项时间要求都能满足。';
      times.textContent = clock(Number(base.start) + late) + ' 出发，预计 ' + clock(ready)
        + ' 能往回走，最迟必须在 ' + clock(turn) + ' 往回走。预计 ' + clock(Number(base.arrive) + late + added) + ' 到终点。';
      margins.textContent = '全天时间' + delta(daily) + '，' + (slack === 0 ? '刚好按时折返' :
        '预计比最晚折返时间' + (slack < 0 ? '晚' : '早') + Math.abs(slack) + '分钟') + '。';
    }
    box.addEventListener('input', update);
    box.querySelector('[data-trial-reset]').onclick = () => {
      extra.value = delay.value = '0';
      update();
    };
    update();
  }
})();

(() => {
  const targets=document.querySelectorAll('.view-trigger');
  if (!targets.length) return;
  const dialog=document.createElement('dialog');
  dialog.className='photo-view';
  dialog.setAttribute('aria-label','取景参考放大查看');
  dialog.innerHTML='<div class="tools"><strong></strong><button type="button" aria-pressed="false" class="grid-toggle">显示九宫格</button><button type="button" class="dismiss">关闭</button></div><div class="full-img"></div><p></p>';
  document.body.append(dialog);
  const picture=dialog.querySelector('.full-img');
  const lines=dialog.querySelector('.grid-toggle');
  function guide(on){
    picture.classList.toggle('lines',on);
    lines.setAttribute('aria-pressed',String(on));
    lines.textContent=on?'隐藏九宫格':'显示九宫格';
  }
  lines.onclick=()=>guide(!picture.classList.contains('lines'));
  dialog.querySelector('.dismiss').onclick=()=>dialog.close();
  for(const button of targets){
    button.onclick=()=>{
      const card=button.closest('.viewpoint');
      picture.replaceChildren(button.firstElementChild.cloneNode(true));
      dialog.querySelector('strong').textContent=card.querySelector('h3').textContent;
      dialog.querySelector('p').textContent=card.querySelector('figcaption').textContent;
      guide(false);
      dialog.showModal();
    };
  }
})();
(() => {
  for (const panel of document.querySelectorAll('.extra-cost')){
    const count=Number(panel.dataset.people), all=panel.dataset.complete==='1';
    const cents=x=>Math.round(Number(x)*100);
    const currency=panel.dataset.currency;
    const fmt=v=>(currency==='CNY'?'¥':currency+' ')+(v/100).toLocaleString('zh-CN',{maximumFractionDigits:2});
    const label=panel.querySelector('output');
    const fields=Array.from(panel.querySelectorAll('input'));
    function calc(){
      if(fields.some(i=>!i.validity.valid || (i.value && !Number.isSafeInteger(cents(i.value))))){
        label.textContent='请输入非负金额，最多两位小数。';return;
      }
      const total=cents(panel.dataset.base)+cents(fields[0].value)+count*cents(fields[1].value);
      const part=Math.ceil(total/count);
      const margin=cents(fields[2].value)-part;
      let answer=(all?'含机动金':'已知部分含机动金')+'，全队 '+fmt(total)+'，每人准备 '+fmt(part)+'。';
      if(fields[2].value) answer+=margin<0?'每人超出 '+fmt(-margin)+'。':(all?'每人还余 '+fmt(margin)+'。':'缺项未补齐，上限暂不能确认。');
      label.textContent=answer;
    }
    panel.addEventListener('input',calc);calc();
  }
})();

