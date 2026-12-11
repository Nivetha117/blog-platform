document.querySelectorAll("form[data-confirm]").forEach((form) => {
  form.addEventListener("submit", (event) => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
});
document.querySelectorAll(".flash").forEach((item) => {
  window.setTimeout(() => item.classList.add("fade"), 4500);
});
