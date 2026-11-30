(() => {
  // Mobile navigation toggle
  const header = document.querySelector(".nav");
  const toggle = document.querySelector(".nav__toggle");
  if (header && toggle) {
    toggle.addEventListener("click", () => {
      const open = header.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(open));
    });
  }

  // Dynamic inline formsets on budget_form.html
  document.querySelectorAll("[data-formset-add]").forEach((button) => {
    button.addEventListener("click", () => {
      const prefix = button.getAttribute("data-formset-add");
      const container = document.querySelector(`[data-formset-list="${prefix}"]`);
      const template = document.querySelector(`[data-formset-empty="${prefix}"]`);
      const totalInput = document.querySelector(`#id_${prefix}-TOTAL_FORMS`);
      if (!container || !template || !totalInput) return;

      const index = parseInt(totalInput.value, 10);
      const html = template.innerHTML.replace(/__prefix__/g, String(index));
      const wrapper = document.createElement("div");
      wrapper.innerHTML = html.trim();
      const row = wrapper.firstElementChild;
      if (!row) return;

      container.appendChild(row);
      totalInput.value = String(index + 1);

      const firstInput = row.querySelector("input, select, textarea");
      if (firstInput) firstInput.focus();
    });
  });
})();
