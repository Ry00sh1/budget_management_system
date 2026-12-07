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

  const reindexFormsetAttribute = (value, prefix, newIndex) => {
    if (!value) return value;
    const escapedPrefix = prefix.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return value.replace(
      new RegExp(`(^|id_)${escapedPrefix}-\\d+-`),
      `$1${prefix}-${newIndex}-`
    );
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = {
      formatDigitsAsBRL,
      parsePastedCurrencyToDigits,
      reindexFormsetAttribute,
    };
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

  // Header user profile menu (hover/focus via CSS + click toggle for touch/keyboard)
  const userMenu = document.querySelector("[data-user-menu]");
  if (userMenu) {
    const menuTrigger = userMenu.querySelector(".user-menu__trigger");
    if (menuTrigger) {
      menuTrigger.addEventListener("click", () => {
        const open = userMenu.classList.toggle("is-open");
        menuTrigger.setAttribute("aria-expanded", String(open));
      });
      document.addEventListener("click", (event) => {
        if (!userMenu.contains(event.target)) {
          userMenu.classList.remove("is-open");
          menuTrigger.setAttribute("aria-expanded", "false");
        }
      });
      document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && userMenu.classList.contains("is-open")) {
          userMenu.classList.remove("is-open");
          menuTrigger.setAttribute("aria-expanded", "false");
          menuTrigger.focus();
        }
      });
    }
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

      const firstInput = row.querySelector('input:not([type="hidden"]), select, textarea');
      if (firstInput instanceof HTMLElement) firstInput.focus();
    });
  });

  // Formset item deletion with native <dialog> confirmation modal
  const deleteDialog = document.getElementById("confirm-item-delete-dialog");
  const deleteDialogMessage = document.getElementById("confirm-item-delete-message");
  const announcer = document.querySelector("[data-formset-announcer]");
  let pendingDeleteRow = null;

  const getRowDisplayLabel = (row) => {
    const kind = row.getAttribute("data-item-kind") || "item";
    const descInput = row.querySelector('input[name$="-description"]');
    if (descInput instanceof HTMLInputElement && descInput.value.trim()) {
      return `o ${kind} "${descInput.value.trim()}"`;
    }
    const productSearch = row.querySelector("[data-product-search-input]");
    if (productSearch instanceof HTMLInputElement && productSearch.value.trim()) {
      return `o ${kind} "${productSearch.value.trim()}"`;
    }
    return `este ${kind}`;
  };

  const reindexFormset = (container) => {
    const prefix = container.getAttribute("data-formset-list");
    if (!prefix) return;

    const rows = Array.from(container.querySelectorAll(":scope > [data-formset-row]"));
    rows.forEach((row, index) => {
      row.querySelectorAll("[name], [id], [for], [aria-controls]").forEach((el) => {
        ["name", "id", "for", "aria-controls"].forEach((attr) => {
          const current = el.getAttribute(attr);
          if (!current) return;
          const updated = reindexFormsetAttribute(current, prefix, index);
          if (updated !== current) {
            el.setAttribute(attr, updated);
          }
        });
      });
    });

    const totalInput = document.querySelector(`#id_${prefix}-TOTAL_FORMS`);
    if (totalInput instanceof HTMLInputElement) {
      totalInput.value = String(rows.length);
    }
  };

  const restoreFocusAfterRowDeletion = (container, fallbackRow) => {
    const targetInput = fallbackRow?.querySelector('input:not([type="hidden"]), select, textarea');
    if (targetInput instanceof HTMLElement) {
      targetInput.focus();
      return;
    }
    const prefix = container?.getAttribute("data-formset-list");
    if (!prefix) return;
    const addButton = document.querySelector(`[data-formset-add="${prefix}"]`);
    if (addButton instanceof HTMLElement) {
      addButton.focus();
    }
  };

  const applyRowDeletion = (row) => {
    const container = row.closest("[data-formset-list]");
    const visibleSiblings = container instanceof HTMLElement
      ? Array.from(container.querySelectorAll(":scope > [data-formset-row]")).filter(
          (item) => !item.hidden
        )
      : [];
    const currentIndex = visibleSiblings.indexOf(row);
    const fallbackRow =
      visibleSiblings[currentIndex + 1] || visibleSiblings[currentIndex - 1] || null;

    const idInput = row.querySelector('input[type="hidden"][name$="-id"]');
    const isUnsavedRow = !(idInput instanceof HTMLInputElement && idInput.value.trim());

    if (isUnsavedRow) {
      row.remove();
      if (container instanceof HTMLElement) {
        reindexFormset(container);
      }
    } else {
      const deleteCheckbox = row.querySelector('input[type="checkbox"][name$="-DELETE"]');
      if (deleteCheckbox instanceof HTMLInputElement) {
        deleteCheckbox.checked = true;
      }
      row.hidden = true;
    }

    restoreFocusAfterRowDeletion(container instanceof HTMLElement ? container : null, fallbackRow);

    if (announcer) {
      announcer.textContent = "Item removido do orçamento.";
    }
  };

  if (deleteDialog instanceof HTMLDialogElement) {
    document.addEventListener("click", (event) => {
      const trigger = event.target instanceof Element
        ? event.target.closest("[data-formset-delete-trigger]")
        : null;
      if (!trigger) return;

      const row = trigger.closest("[data-formset-row]");
      if (!(row instanceof HTMLElement)) return;

      pendingDeleteRow = row;
      if (deleteDialogMessage) {
        deleteDialogMessage.textContent = `Confirma a exclusão de ${getRowDisplayLabel(row)} deste orçamento?`;
      }
      deleteDialog.showModal();
    });

    deleteDialog.addEventListener("close", () => {
      const choice = deleteDialog.returnValue;
      deleteDialog.returnValue = "";
      if (choice === "confirm" && pendingDeleteRow) {
        applyRowDeletion(pendingDeleteRow);
      }
      pendingDeleteRow = null;
    });
  }

  // Incremental product search combobox inside budget_form.html
  const productListContainer = document.querySelector('[data-formset-list="products"]');
  if (productListContainer instanceof HTMLElement) {
    const searchUrl = productListContainer.getAttribute("data-product-search-url") || "";
    const debounceTimers = new WeakMap();
    const abortControllers = new WeakMap();

    const closeCombobox = (combobox) => {
      const input = combobox.querySelector("[data-product-search-input]");
      const listbox = combobox.querySelector("[data-product-results]");
      if (input) input.setAttribute("aria-expanded", "false");
      if (listbox instanceof HTMLElement) {
        listbox.hidden = true;
        listbox.innerHTML = "";
      }
    };

    const selectOption = (combobox, optionEl) => {
      const row = combobox.closest("[data-formset-row]");
      const searchInput = combobox.querySelector("[data-product-search-input]");
      const hiddenInput = row?.querySelector("[data-product-value]");
      const id = optionEl.getAttribute("data-product-id") || "";
      const name = optionEl.getAttribute("data-product-name") || "";

      if (hiddenInput instanceof HTMLInputElement) hiddenInput.value = id;
      if (searchInput instanceof HTMLInputElement) searchInput.value = name;
      closeCombobox(combobox);
    };

    const renderResults = (combobox, results, query) => {
      const input = combobox.querySelector("[data-product-search-input]");
      const listbox = combobox.querySelector("[data-product-results]");
      if (!(listbox instanceof HTMLElement)) return;

      listbox.innerHTML = "";
      if (!results.length) {
        const empty = document.createElement("li");
        empty.className = "combobox__empty";
        empty.textContent = query
          ? `Nenhum produto encontrado para "${query}".`
          : "Nenhum produto cadastrado.";
        listbox.appendChild(empty);
      } else {
        results.forEach((item, index) => {
          const li = document.createElement("li");
          li.setAttribute("role", "option");
          li.setAttribute("aria-selected", index === 0 ? "true" : "false");
          li.className = index === 0 ? "combobox__option is-active" : "combobox__option";
          li.setAttribute("data-product-id", String(item.id));
          li.setAttribute("data-product-name", item.name);

          const nameSpan = document.createElement("span");
          nameSpan.className = "combobox__name";
          nameSpan.textContent = item.name;

          const priceSpan = document.createElement("span");
          priceSpan.className = "combobox__price mono";
          priceSpan.textContent = item.price_display;

          li.append(nameSpan, priceSpan);
          listbox.appendChild(li);
        });
      }

      listbox.hidden = false;
      if (input) input.setAttribute("aria-expanded", "true");
    };

    const fetchProducts = async (combobox, query) => {
      if (!searchUrl) return;
      const previousController = abortControllers.get(combobox);
      if (previousController) previousController.abort();

      const controller = new AbortController();
      abortControllers.set(combobox, controller);

      try {
        const url = `${searchUrl}?q=${encodeURIComponent(query)}`;
        const response = await fetch(url, {
          headers: { Accept: "application/json" },
          signal: controller.signal,
        });
        if (!response.ok) return;
        const payload = await response.json();
        renderResults(combobox, payload.results || [], query);
      } catch (error) {
        if (error instanceof DOMException && error.name === "AbortError") return;
      }
    };

    const scheduleSearch = (combobox, query) => {
      const existingTimer = debounceTimers.get(combobox);
      if (existingTimer) clearTimeout(existingTimer);
      const timer = setTimeout(() => fetchProducts(combobox, query), 150);
      debounceTimers.set(combobox, timer);
    };

    productListContainer.addEventListener("input", (event) => {
      const target = event.target;
      if (!(target instanceof HTMLInputElement) || !target.hasAttribute("data-product-search-input")) {
        return;
      }
      const combobox = target.closest("[data-product-combobox]");
      const row = target.closest("[data-formset-row]");
      const hiddenInput = row?.querySelector("[data-product-value]");
      if (hiddenInput instanceof HTMLInputElement) hiddenInput.value = "";
      if (combobox) scheduleSearch(combobox, target.value.trim());
    });

    productListContainer.addEventListener(
      "focus",
      (event) => {
        const target = event.target;
        if (!(target instanceof HTMLInputElement) || !target.hasAttribute("data-product-search-input")) {
          return;
        }
        const combobox = target.closest("[data-product-combobox]");
        if (combobox) fetchProducts(combobox, target.value.trim());
      },
      true
    );

    productListContainer.addEventListener("pointerdown", (event) => {
      const option = event.target instanceof Element
        ? event.target.closest(".combobox__option")
        : null;
      if (!option) return;
      event.preventDefault();
      const combobox = option.closest("[data-product-combobox]");
      if (combobox) selectOption(combobox, option);
    });

    productListContainer.addEventListener("keydown", (event) => {
      const target = event.target;
      if (!(target instanceof HTMLInputElement) || !target.hasAttribute("data-product-search-input")) {
        return;
      }
      const combobox = target.closest("[data-product-combobox]");
      const listbox = combobox?.querySelector("[data-product-results]");
      if (!combobox || !(listbox instanceof HTMLElement) || listbox.hidden) return;

      const options = Array.from(listbox.querySelectorAll(".combobox__option"));
      if (!options.length) {
        if (event.key === "Escape") closeCombobox(combobox);
        return;
      }

      const activeIndex = options.findIndex((el) => el.classList.contains("is-active"));
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        const delta = event.key === "ArrowDown" ? 1 : -1;
        const nextIndex = (activeIndex + delta + options.length) % options.length;
        options.forEach((opt, idx) => {
          opt.classList.toggle("is-active", idx === nextIndex);
          opt.setAttribute("aria-selected", String(idx === nextIndex));
        });
        options[nextIndex].scrollIntoView({ block: "nearest" });
      } else if (event.key === "Enter" && !event.isComposing) {
        event.preventDefault();
        const chosen = options[activeIndex >= 0 ? activeIndex : 0];
        if (chosen) selectOption(combobox, chosen);
      } else if (event.key === "Escape") {
        event.preventDefault();
        closeCombobox(combobox);
      }
    });

    productListContainer.addEventListener(
      "focusout",
      (event) => {
        const target = event.target;
        if (!(target instanceof Element)) return;
        const combobox = target.closest("[data-product-combobox]");
        if (!combobox) return;
        const nextFocus = event.relatedTarget;
        if (nextFocus instanceof Node && combobox.contains(nextFocus)) return;
        closeCombobox(combobox);
      }
    );
  }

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
  const firstInvalidControl = document.querySelector(".field--invalid input:not([type='hidden']), .field--invalid select, .field--invalid textarea");
  if (firstInvalidControl instanceof HTMLElement) {
    firstInvalidControl.setAttribute("aria-invalid", "true");
    firstInvalidControl.focus();
  }
})();
