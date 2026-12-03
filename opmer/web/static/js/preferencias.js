/* Aplica as preferências de leitura salvas antes de a página ser desenhada.
   Guarda apenas escolhas visuais (nenhum dado de paciente) no localStorage. */
(function () {
  try {
    var p = JSON.parse(localStorage.getItem("opmer-preferencias") || "{}");
    var html = document.documentElement;
    if (p.tamanho && p.tamanho !== "normal") html.classList.add("tamanho-" + p.tamanho);
    if (p.contraste) html.classList.add("contraste");
    if (p.espacamento) html.classList.add("espacamento");
  } catch (e) { /* armazenamento indisponível: segue com o padrão */ }
})();
