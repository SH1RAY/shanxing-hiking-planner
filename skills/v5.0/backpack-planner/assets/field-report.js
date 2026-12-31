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
