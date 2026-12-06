(() => {
  const MAX_CURRENCY_DIGITS = 10;

  const formatDigitsAsBRL = (digits) => {
    const cleaned = digits.replace(/\D/g, "").slice(0, MAX_CURRENCY_DIGITS);
    if (!cleaned) return "";
    const normalized = cleaned.replace(/^0+/, "") || "0";
    const padded = normalized.padStart(3, "0");
    const integerPart = padded.slice(0, -2).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
    const decimalPart = padded.slice(-2);
    return `${integerPart},${decimalPart}`;
  };

  const parsePastedCurrencyToDigits = (text) => {
    const raw = text.trim().replace(/R\$/gi, "").replace(/\s+/g, "");
    const decimalMatch = raw.match(/^(?:\d{1,3}(?:[.,]\d{3})+|\d+)([.,])(\d{1,2})$/);
    if (decimalMatch) {
      const sepIndex = raw.lastIndexOf(decimalMatch[1]);
      const integerDigits = raw.slice(0, sepIndex).replace(/\D/g, "");
      const fractionDigits = decimalMatch[2].padEnd(2, "0");
      return `${integerDigits}${fractionDigits}`.slice(0, MAX_CURRENCY_DIGITS);
    }
    const digits = raw.replace(/\D/g, "");
    if (!digits) return "";
    return `${digits}00`.slice(0, MAX_CURRENCY_DIGITS);
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { formatDigitsAsBRL, parsePastedCurrencyToDigits };
  }
  if (typeof document === "undefined") return;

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

  // Visual highlight for rows marked for deletion in inline formsets
  const syncDeleteHighlight = (checkbox) => {
    const row = checkbox.closest(".formset-row");
    if (row) {
      row.classList.toggle("is-marked-delete", checkbox.checked);
    }
  };

  document.querySelectorAll("[data-formset-list]").forEach((list) => {
    list.querySelectorAll('input[type="checkbox"][name$="-DELETE"]').forEach(syncDeleteHighlight);
    list.addEventListener("change", (event) => {
      const target = event.target;
      if (target instanceof HTMLInputElement && target.type === "checkbox" && target.name.endsWith("-DELETE")) {
        syncDeleteHighlight(target);
      }
    });
  });

  // Live BRL currency formatting with two decimal places while typing (delegated for dynamic formset rows)
  const isCurrencyInput = (target) =>
    target instanceof HTMLInputElement && target.getAttribute("data-currency-input") === "brl";

  const syncCurrencyValidity = (input) => {
    const digits = input.value.replace(/\D/g, "");
    const cents = digits ? parseInt(digits, 10) : 0;
    if (!digits) {
      input.setCustomValidity(input.required ? "Informe um valor válido." : "");
    } else if (cents <= 0) {
      input.setCustomValidity("O valor deve ser maior que R$ 0,00.");
    } else {
      input.setCustomValidity("");
    }
    input.setAttribute("aria-invalid", input.matches(":user-invalid") ? "true" : "false");
  };

  document.querySelectorAll('[data-currency-input="brl"]').forEach((input) => {
    if (input instanceof HTMLInputElement && /\d/.test(input.value)) {
      input.value = formatDigitsAsBRL(parsePastedCurrencyToDigits(input.value));
    }
  });

  document.addEventListener("paste", (event) => {
    if (!isCurrencyInput(event.target)) return;
    const text = event.clipboardData?.getData("text");
    if (!text) return;
    event.preventDefault();
    event.target.value = formatDigitsAsBRL(parsePastedCurrencyToDigits(text));
    event.target.setCustomValidity("");
    event.target.setAttribute("aria-invalid", "false");
  });

  document.addEventListener("input", (event) => {
    if (!isCurrencyInput(event.target)) return;
    const input = event.target;
    const digits = input.value.replace(/\D/g, "");
    const isDeleting =
      event instanceof InputEvent &&
      typeof event.inputType === "string" &&
      event.inputType.startsWith("delete");

    const formatted =
      isDeleting && !/[1-9]/.test(digits) ? "" : formatDigitsAsBRL(digits);
    input.value = formatted;
    input.setSelectionRange(formatted.length, formatted.length);
    input.setCustomValidity("");
    input.setAttribute("aria-invalid", "false");
  });

  document.addEventListener(
    "blur",
    (event) => {
      if (isCurrencyInput(event.target)) {
        syncCurrencyValidity(event.target);
      }
    },
    true
  );

  // Optional NCM input: digits only, exact 8 digits when provided
  const syncNcmValidity = (input) => {
    const value = input.value.trim();
    if (value && !/^\d{8}$/.test(value)) {
      input.setCustomValidity("O código NCM deve conter exatamente 8 dígitos numéricos.");
    } else {
      input.setCustomValidity("");
    }
    input.setAttribute("aria-invalid", input.matches(":user-invalid") ? "true" : "false");
  };

  document.querySelectorAll("[data-ncm-input]").forEach((input) => {
    if (!(input instanceof HTMLInputElement)) return;

    input.addEventListener("input", () => {
      const digitsOnly = input.value.replace(/\D/g, "").slice(0, 8);
      if (input.value !== digitsOnly) {
        input.value = digitsOnly;
      }
      input.setCustomValidity("");
      input.setAttribute("aria-invalid", "false");
    });

    input.addEventListener("blur", () => {
      syncNcmValidity(input);
    });
  });

  // Focus first invalid field when server-side validation returns errors
  const firstInvalidControl = document.querySelector(".field--invalid input, .field--invalid select, .field--invalid textarea");
  if (firstInvalidControl instanceof HTMLElement) {
    firstInvalidControl.setAttribute("aria-invalid", "true");
    firstInvalidControl.focus();
  }
})();
