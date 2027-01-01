// index.html dagi eski so'rovlarni himoyalangan server.py ga ulaydi
(() => {
  const ST = { wait: "Kutilmoqda", done: "Bajarildi", no: "Bekor qilindi" };
  const norm = (s) => s.replace(/\s/g, "");
  let items = [], sending = false;
  document.getElementById("pubgIdInput").value = "";

  async function api(path, body) {
    const o = { headers: { "X-Init-Data": tg ? tg.initData : "" } };
    if (body) {
      o.method = "POST";
      if (body instanceof FormData) o.body = body;
      else { o.headers["Content-Type"] = "application/json"; o.body = JSON.stringify(body); }
    }
    const r = await fetch("/api/" + path, o);
    if (!r.ok) throw new Error("Do'konni bot orqali qayta oching (" + r.status + ")");
    return r.json();
  }

  syncBalance = async function () {
    try {
      const d = await api("me");
      balance = d.bal;
      items = d.items;
      if (d.orders.length) document.getElementById("ordersList").innerHTML = d.orders.map((x) =>
        `<div style="display:flex;justify-content:space-between;padding:8px 0;">
           <strong>#${x.id} ${x.name}</strong><small>${ST[x.status]}</small></div>`).join("");
      updateBalanceUI();
      if (selectedItem) updateBottomBar();
    } catch (e) { alert(e.message); }
  };

  async function once(fn) {
    if (sending) return;
    sending = true;
    try { await fn(); } catch (e) { alert("Xatolik: " + e.message); }
    sending = false;
  }

  handlePrimaryAction = () => once(async () => {
    if (!selectedItem) return alert("Avval paket tanlang!");
    if (balance < selectedItem.price) return openDeposit(selectedItem.price - balance);
    const item = items.findIndex((x) => norm(x.name) === norm(selectedItem.title));
    if (item < 0) return alert("Paket topilmadi, sahifani qayta oching.");
    const r = await api("order", { item, pubg: document.getElementById("pubgIdInput").value.trim() });
    alert(r.msg);
    await syncBalance();
  });

  submitReceipt = () => once(async () => {
    const input = document.getElementById("receiptInput");
    const file = input.files[0];
    if (!file) return alert("Avval chek rasmini yoki PDF faylini tanlang.");
    const t = await api("topup", { sum: depositAmount });
    if (!t.id) return alert(t.msg);
    const fd = new FormData();
    fd.append("id", t.id);
    fd.append("file", file);
    const r = await api("check", fd);
    alert(r.msg);
    input.value = "";
    onFileSelected();
    showView("home");
  });

  document.querySelector(".card-top span:last-child").textContent = "";
  syncBalance();
})();
