/* Alternador de tema do Lavanda Minimal para os sites publicados.
   Cria o botão, alterna o atributo data-theme e guarda a escolha. */
(() => {
  const chave = "lavanda-tema";
  const raiz = document.documentElement;

  function aplica(escuro) {
    raiz.setAttribute("data-theme", escuro ? "dark" : "light");
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", escuro ? "#111113" : "#f6f6f8");
    const b = document.querySelector(".lavanda-tema");
    if (b) {
      b.textContent = escuro ? "Tema claro" : "Tema escuro";
      b.setAttribute("aria-pressed", escuro ? "true" : "false");
    }
    try { localStorage.setItem(chave, escuro ? "dark" : "light"); } catch (e) {}
  }

  function monta() {
    if (document.querySelector(".lavanda-tema")) return;
    const b = document.createElement("button");
    b.type = "button";
    b.className = "lavanda-tema";
    b.setAttribute("aria-label", "Alternar tema claro e escuro");
    b.addEventListener("click", () => aplica(raiz.getAttribute("data-theme") !== "dark"));
    document.body.append(b);
    aplica(raiz.getAttribute("data-theme") === "dark");
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", monta);
  else monta();
})();