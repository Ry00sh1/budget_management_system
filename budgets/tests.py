from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from budgets.forms import BudgetForm, BudgetProductFormSet
from budgets.models import Budget, BudgetProduct, Service
from budgets.services import render_budget_pdf_html
from catalog.models import Product
from clients.models import Client

VALID_CPF = "52998224725"


class BudgetModelTests(TestCase):
    def setUp(self):
        self.customer = Client.objects.create(
            name="Maria Silva",
            cpf_cnpj=VALID_CPF,
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        self.budget = Budget.objects.create(client=self.customer)

    def test_str_returns_primary_key_as_text(self):
        self.assertEqual(str(self.budget), str(self.budget.pk))

    def test_status_defaults_to_draft(self):
        self.assertEqual(self.budget.status, Budget.Status.DRAFT)

    def test_created_and_updated_at_are_timezone_aware_datetimes(self):
        self.assertTrue(timezone.is_aware(self.budget.created_at))
        self.assertTrue(timezone.is_aware(self.budget.updated_at))

    def test_new_budget_must_start_as_draft(self):
        for invalid_initial in (
            Budget.Status.SENT,
            Budget.Status.CONFIRMED,
            Budget.Status.CANCELLED,
        ):
            budget = Budget(client=self.customer, status=invalid_initial)
            with self.assertRaises(ValidationError) as context:
                budget.full_clean()
            self.assertIn("status", context.exception.message_dict)

    def test_valid_status_transitions_pass_validation(self):
        self.budget.status = Budget.Status.SENT
        self.budget.full_clean()
        self.budget.save()

        self.budget.status = Budget.Status.DRAFT
        self.budget.full_clean()
        self.budget.save()

        self.budget.status = Budget.Status.SENT
        self.budget.full_clean()
        self.budget.save()

        self.budget.status = Budget.Status.CONFIRMED
        self.budget.full_clean()
        self.budget.save()
        self.assertTrue(self.budget.is_finalized)
        self.assertTrue(self.budget.can_download_pdf)
        self.assertFalse(self.budget.is_editable)

        self.budget.status = Budget.Status.CANCELLED
        self.budget.full_clean()
        self.budget.save()
        self.assertFalse(self.budget.can_download_pdf)
        self.assertFalse(self.budget.is_editable)

    def test_invalid_status_transitions_raise_validation_error(self):
        self.budget.status = Budget.Status.CONFIRMED
        with self.assertRaises(ValidationError) as context:
            self.budget.full_clean()
        self.assertIn("status", context.exception.message_dict)

        confirmed = Budget.objects.create(
            client=self.customer, status=Budget.Status.CONFIRMED
        )
        for target in (Budget.Status.DRAFT, Budget.Status.SENT):
            confirmed.status = target
            with self.assertRaises(ValidationError) as context:
                confirmed.full_clean()
            self.assertIn("status", context.exception.message_dict)

        cancelled = Budget.objects.create(
            client=self.customer, status=Budget.Status.CANCELLED
        )
        for target in (
            Budget.Status.DRAFT,
            Budget.Status.SENT,
            Budget.Status.CONFIRMED,
        ):
            cancelled.status = target
            with self.assertRaises(ValidationError) as context:
                cancelled.full_clean()
            self.assertIn("status", context.exception.message_dict)


    def test_locked_budget_and_its_items_reject_model_edits(self):
        confirmed = Budget.objects.create(
            client=self.customer,
            status=Budget.Status.CONFIRMED,
            annotation="Original",
        )
        confirmed.annotation = "Editado no admin"
        with self.assertRaises(ValidationError):
            confirmed.full_clean()

        # Cancelling a confirmed budget without changing fields remains valid
        confirmed.annotation = "Original"
        confirmed.status = Budget.Status.CANCELLED
        confirmed.full_clean()

        service = Service(
            budget=confirmed,
            description="Servico indevido",
            value=Decimal("100.00"),
            service_type=Service.ServiceType.PREVENTIVE,
        )
        with self.assertRaises(ValidationError):
            service.full_clean()

        product = Product.objects.create(name="Notebook", price=Decimal("2500.00"))
        bp = BudgetProduct(budget=confirmed, product=product, quantity=1)
        with self.assertRaises(ValidationError):
            bp.full_clean()


class ServiceModelTests(TestCase):
    def setUp(self):
        client = Client.objects.create(
            name="Maria Silva",
            cpf_cnpj=VALID_CPF,
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        self.budget = Budget.objects.create(client=client)

    def test_str_returns_description(self):
        service = Service(
            budget=self.budget,
            description="Manutencao preventiva",
            value=Decimal("150.00"),
            service_type=Service.ServiceType.PREVENTIVE,
        )

        self.assertEqual(str(service), "Manutencao preventiva")

    def test_description_must_have_at_least_five_characters(self):
        service = Service(
            budget=self.budget,
            description="ABC",
            value=Decimal("150.00"),
            service_type=Service.ServiceType.PREVENTIVE,
        )

        with self.assertRaises(ValidationError):
            service.full_clean()

    def test_value_must_be_positive(self):
        service = Service(
            budget=self.budget,
            description="Manutencao preventiva",
            value=Decimal("0.00"),
            service_type=Service.ServiceType.PREVENTIVE,
        )

        with self.assertRaises(ValidationError):
            service.full_clean()

    def test_created_and_updated_at_are_set_on_create(self):
        service = Service.objects.create(
            budget=self.budget,
            description="Manutencao preventiva",
            value=Decimal("150.00"),
            service_type=Service.ServiceType.PREVENTIVE,
        )

        self.assertIsNotNone(service.created_at)
        self.assertIsNotNone(service.updated_at)


class BudgetProductModelTests(TestCase):
    def setUp(self):
        client = Client.objects.create(
            name="Maria Silva",
            cpf_cnpj=VALID_CPF,
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        budget = Budget.objects.create(client=client)
        self.product = Product.objects.create(
            name="Notebook", price=Decimal("2500.00"), ncm="84713012"
        )
        self.budget_product = BudgetProduct.objects.create(
            budget=budget, product=self.product, quantity=2
        )

    def test_str_returns_product_name_and_quantity(self):
        self.assertEqual(str(self.budget_product), "Notebook (x2)")

    def test_total_price_uses_unit_price_snapshot_even_after_catalog_change(self):
        self.assertEqual(self.budget_product.unit_price, Decimal("2500.00"))
        self.assertEqual(self.budget_product.total_price, Decimal("5000.00"))

        self.product.price = Decimal("3100.00")
        self.product.save()
        self.budget_product.refresh_from_db()

        self.assertEqual(self.budget_product.unit_price, Decimal("2500.00"))
        self.assertEqual(self.budget_product.total_price, Decimal("5000.00"))

    def test_quantity_must_be_at_least_one(self):
        self.budget_product.quantity = 0

        with self.assertRaises(ValidationError):
            self.budget_product.full_clean()

    def test_created_and_updated_at_are_set_on_create(self):
        self.assertIsNotNone(self.budget_product.created_at)
        self.assertIsNotNone(self.budget_product.updated_at)


class BudgetTotalsAndViewTests(TestCase):
    def setUp(self):
        self.customer = Client.objects.create(
            name="Maria Silva",
            cpf_cnpj=VALID_CPF,
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        self.product = Product.objects.create(
            name="Notebook",
            price=Decimal("2500.00"),
            ncm="84713012",
        )
        self.second_product = Product.objects.create(
            name="Mouse sem fio",
            price=Decimal("120.00"),
            ncm="84716053",
        )

    def test_budget_totals_on_empty_and_populated_budget(self):
        budget = Budget.objects.create(client=self.customer)
        self.assertEqual(budget.services_total, Decimal("0.00"))
        self.assertEqual(budget.products_total, Decimal("0.00"))
        self.assertEqual(budget.total, Decimal("0.00"))

        Service.objects.create(
            budget=budget,
            description="Manutencao preventiva",
            value=Decimal("200.00"),
            service_type=Service.ServiceType.PREVENTIVE,
        )
        BudgetProduct.objects.create(
            budget=budget,
            product=self.product,
            quantity=2,
        )

        self.assertEqual(budget.services_total, Decimal("200.00"))
        self.assertEqual(budget.products_total, Decimal("5000.00"))
        self.assertEqual(budget.total, Decimal("5200.00"))

    def test_budget_form_limits_status_choices_by_state(self):
        create_form = BudgetForm()
        create_status = create_form.fields["status"]
        self.assertIsInstance(create_status, forms.ChoiceField)
        assert isinstance(create_status, forms.ChoiceField)
        assert isinstance(create_status.choices, list)
        self.assertEqual(
            [choice[0] for choice in create_status.choices],
            [Budget.Status.DRAFT],
        )

        draft = Budget.objects.create(client=self.customer, status=Budget.Status.DRAFT)
        draft_form = BudgetForm(instance=draft)
        draft_status = draft_form.fields["status"]
        assert isinstance(draft_status, forms.ChoiceField)
        assert isinstance(draft_status.choices, list)
        self.assertEqual(
            set(choice[0] for choice in draft_status.choices),
            {Budget.Status.DRAFT, Budget.Status.SENT, Budget.Status.CANCELLED},
        )

        sent = Budget.objects.create(client=self.customer, status=Budget.Status.SENT)
        sent_form = BudgetForm(instance=sent)
        sent_status = sent_form.fields["status"]
        assert isinstance(sent_status, forms.ChoiceField)
        assert isinstance(sent_status.choices, list)
        self.assertEqual(
            set(choice[0] for choice in sent_status.choices),
            {
                Budget.Status.DRAFT,
                Budget.Status.SENT,
                Budget.Status.CONFIRMED,
                Budget.Status.CANCELLED,
            },
        )

    def test_budget_create_get_uses_formset_and_preselects_client_query_param(self):
        response = self.client.get(
            reverse("budget_create"), {"client": str(self.customer.pk)}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(
            response.context["budgetproduct_formset"], BudgetProductFormSet
        )
        self.assertEqual(response.context["form"].initial["client"], self.customer.pk)

        invalid_param_response = self.client.get(
            reverse("budget_create"), {"client": "invalido"}
        )
        self.assertEqual(invalid_param_response.status_code, 200)
        self.assertNotIn("client", invalid_param_response.context["form"].initial)

    def test_budget_create_post_saves_multiple_services_and_products(self):
        response = self.client.post(
            reverse("budget_create"),
            {
                "client": self.customer.pk,
                "status": Budget.Status.DRAFT,
                "annotation": "Entrega prevista em 5 dias uteis.",
                "services-TOTAL_FORMS": "2",
                "services-INITIAL_FORMS": "0",
                "services-MIN_NUM_FORMS": "0",
                "services-MAX_NUM_FORMS": "1000",
                "services-0-description": "Instalacao de sistema",
                "services-0-value": "350,00",
                "services-0-service_type": Service.ServiceType.PREVENTIVE,
                "services-1-description": "Configuracao de rede",
                "services-1-value": "150,00",
                "services-1-service_type": Service.ServiceType.CORRECTIVE,
                "products-TOTAL_FORMS": "2",
                "products-INITIAL_FORMS": "0",
                "products-MIN_NUM_FORMS": "0",
                "products-MAX_NUM_FORMS": "1000",
                "products-0-product": self.product.pk,
                "products-0-quantity": "2",
                "products-1-product": self.second_product.pk,
                "products-1-quantity": "3",
            },
        )

        budget = Budget.objects.get()
        self.assertRedirects(response, reverse("budget_detail", args=[budget.pk]))
        self.assertEqual(budget.status, Budget.Status.DRAFT)
        self.assertEqual(budget.services.count(), 2)
        self.assertEqual(budget.products.count(), 2)
        self.assertEqual(budget.services_total, Decimal("500.00"))
        self.assertEqual(budget.products_total, Decimal("5360.00"))
        self.assertEqual(budget.total, Decimal("5860.00"))

        detail_response = self.client.get(reverse("budget_detail", args=[budget.pk]))
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, "Instalacao de sistema")
        self.assertContains(detail_response, "Notebook")
        self.assertContains(detail_response, "5860")

    def test_budget_create_rejects_invalid_formsets_atomically(self):
        response = self.client.post(
            reverse("budget_create"),
            {
                "client": self.customer.pk,
                "status": Budget.Status.DRAFT,
                "annotation": "",
                "services-TOTAL_FORMS": "1",
                "services-INITIAL_FORMS": "0",
                "services-MIN_NUM_FORMS": "0",
                "services-MAX_NUM_FORMS": "1000",
                "services-0-description": "ABC",
                "services-0-value": "0.00",
                "services-0-service_type": Service.ServiceType.PREVENTIVE,
                "products-TOTAL_FORMS": "1",
                "products-INITIAL_FORMS": "0",
                "products-MIN_NUM_FORMS": "0",
                "products-MAX_NUM_FORMS": "1000",
                "products-0-product": self.product.pk,
                "products-0-quantity": "0",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Budget.objects.count(), 0)
        self.assertEqual(Service.objects.count(), 0)
        self.assertEqual(BudgetProduct.objects.count(), 0)

    def test_budget_update_removes_service_and_product_and_recalculates_totals(self):
        budget = Budget.objects.create(client=self.customer, status=Budget.Status.DRAFT)
        service_keep = Service.objects.create(
            budget=budget,
            description="Manutencao preventiva",
            value=Decimal("200.00"),
            service_type=Service.ServiceType.PREVENTIVE,
        )
        service_remove = Service.objects.create(
            budget=budget,
            description="Troca de pasta termica",
            value=Decimal("100.00"),
            service_type=Service.ServiceType.CORRECTIVE,
        )
        product_keep = BudgetProduct.objects.create(
            budget=budget,
            product=self.product,
            quantity=1,
        )
        product_remove = BudgetProduct.objects.create(
            budget=budget,
            product=self.second_product,
            quantity=2,
        )

        response = self.client.post(
            reverse("budget_update", args=[budget.pk]),
            {
                "client": self.customer.pk,
                "status": Budget.Status.SENT,
                "annotation": "Revisado para envio.",
                "services-TOTAL_FORMS": "2",
                "services-INITIAL_FORMS": "2",
                "services-MIN_NUM_FORMS": "0",
                "services-MAX_NUM_FORMS": "1000",
                "services-0-id": str(service_keep.pk),
                "services-0-budget": str(budget.pk),
                "services-0-description": service_keep.description,
                "services-0-value": "200.00",
                "services-0-service_type": service_keep.service_type,
                "services-1-id": str(service_remove.pk),
                "services-1-budget": str(budget.pk),
                "services-1-description": service_remove.description,
                "services-1-value": "100.00",
                "services-1-service_type": service_remove.service_type,
                "services-1-DELETE": "on",
                "products-TOTAL_FORMS": "2",
                "products-INITIAL_FORMS": "2",
                "products-MIN_NUM_FORMS": "0",
                "products-MAX_NUM_FORMS": "1000",
                "products-0-id": str(product_keep.pk),
                "products-0-budget": str(budget.pk),
                "products-0-product": str(self.product.pk),
                "products-0-quantity": "1",
                "products-1-id": str(product_remove.pk),
                "products-1-budget": str(budget.pk),
                "products-1-product": str(self.second_product.pk),
                "products-1-quantity": "2",
                "products-1-DELETE": "on",
            },
        )

        self.assertRedirects(response, reverse("budget_detail", args=[budget.pk]))
        budget.refresh_from_db()
        self.assertEqual(budget.status, Budget.Status.SENT)
        self.assertEqual(budget.services.count(), 1)
        self.assertEqual(budget.products.count(), 1)
        self.assertEqual(budget.services_total, Decimal("200.00"))
        self.assertEqual(budget.products_total, Decimal("2500.00"))
        self.assertEqual(budget.total, Decimal("2700.00"))

    def test_budget_update_blocks_finalized_and_cancelled_budgets(self):
        for locked_status in (Budget.Status.CONFIRMED, Budget.Status.CANCELLED):
            budget = Budget.objects.create(client=self.customer, status=locked_status)

            get_response = self.client.get(reverse("budget_update", args=[budget.pk]))
            self.assertRedirects(get_response, reverse("budget_detail", args=[budget.pk]))

            post_response = self.client.post(
                reverse("budget_update", args=[budget.pk]),
                {
                    "client": self.customer.pk,
                    "status": Budget.Status.DRAFT,
                    "annotation": "Tentativa indevida",
                    "services-TOTAL_FORMS": "0",
                    "services-INITIAL_FORMS": "0",
                    "services-MIN_NUM_FORMS": "0",
                    "services-MAX_NUM_FORMS": "1000",
                    "products-TOTAL_FORMS": "0",
                    "products-INITIAL_FORMS": "0",
                    "products-MIN_NUM_FORMS": "0",
                    "products-MAX_NUM_FORMS": "1000",
                },
            )
            self.assertRedirects(
                post_response, reverse("budget_detail", args=[budget.pk])
            )
            budget.refresh_from_db()
            self.assertEqual(budget.status, locked_status)
            self.assertNotEqual(budget.annotation, "Tentativa indevida")

    def test_budget_status_update_view_validates_transitions(self):
        budget = Budget.objects.create(client=self.customer, status=Budget.Status.DRAFT)

        # Invalid jump DRAFT -> CONFIRMED
        invalid_response = self.client.post(
            reverse("budget_status_update", args=[budget.pk]),
            {"status": Budget.Status.CONFIRMED},
        )
        self.assertRedirects(
            invalid_response, reverse("budget_detail", args=[budget.pk])
        )
        budget.refresh_from_db()
        self.assertEqual(budget.status, Budget.Status.DRAFT)

        # Valid DRAFT -> SENT
        sent_response = self.client.post(
            reverse("budget_status_update", args=[budget.pk]),
            {"status": Budget.Status.SENT},
        )
        self.assertRedirects(sent_response, reverse("budget_detail", args=[budget.pk]))
        budget.refresh_from_db()
        self.assertEqual(budget.status, Budget.Status.SENT)

        # Valid SENT -> CONFIRMED
        confirmed_response = self.client.post(
            reverse("budget_status_update", args=[budget.pk]),
            {"status": Budget.Status.CONFIRMED},
        )
        self.assertRedirects(
            confirmed_response, reverse("budget_detail", args=[budget.pk])
        )
        budget.refresh_from_db()
        self.assertEqual(budget.status, Budget.Status.CONFIRMED)

        # GET not allowed
        get_response = self.client.get(reverse("budget_status_update", args=[budget.pk]))
        self.assertEqual(get_response.status_code, 405)

        # Invalid/empty status does not change budget status
        for bad_status in ("", "INEXISTENTE"):
            bad_response = self.client.post(
                reverse("budget_status_update", args=[budget.pk]),
                {"status": bad_status},
            )
            self.assertRedirects(
                bad_response, reverse("budget_detail", args=[budget.pk])
            )
            budget.refresh_from_db()
            self.assertEqual(budget.status, Budget.Status.CONFIRMED)

        missing_response = self.client.post(
            reverse("budget_status_update", args=[999999]),
            {"status": Budget.Status.SENT},
        )
        self.assertEqual(missing_response.status_code, 404)

    def test_budget_update_rejects_invalid_formset_atomically_and_refreshes_unit_price(self):
        budget = Budget.objects.create(
            client=self.customer, status=Budget.Status.DRAFT, annotation="Antes"
        )
        bp = BudgetProduct.objects.create(
            budget=budget, product=self.product, quantity=1
        )

        # Invalid service rolls back annotation change
        invalid_response = self.client.post(
            reverse("budget_update", args=[budget.pk]),
            {
                "client": self.customer.pk,
                "status": Budget.Status.DRAFT,
                "annotation": "Depois",
                "services-TOTAL_FORMS": "1",
                "services-INITIAL_FORMS": "0",
                "services-MIN_NUM_FORMS": "0",
                "services-MAX_NUM_FORMS": "1000",
                "services-0-description": "Cur",
                "services-0-value": "0,00",
                "services-0-service_type": Service.ServiceType.PREVENTIVE,
                "products-TOTAL_FORMS": "1",
                "products-INITIAL_FORMS": "1",
                "products-MIN_NUM_FORMS": "0",
                "products-MAX_NUM_FORMS": "1000",
                "products-0-id": str(bp.pk),
                "products-0-budget": str(budget.pk),
                "products-0-product": str(self.product.pk),
                "products-0-quantity": "1",
            },
        )
        self.assertEqual(invalid_response.status_code, 200)
        budget.refresh_from_db()
        self.assertEqual(budget.annotation, "Antes")

        # Switching product updates unit_price snapshot
        switch_response = self.client.post(
            reverse("budget_update", args=[budget.pk]),
            {
                "client": self.customer.pk,
                "status": Budget.Status.DRAFT,
                "annotation": "Trocado",
                "services-TOTAL_FORMS": "0",
                "services-INITIAL_FORMS": "0",
                "services-MIN_NUM_FORMS": "0",
                "services-MAX_NUM_FORMS": "1000",
                "products-TOTAL_FORMS": "1",
                "products-INITIAL_FORMS": "1",
                "products-MIN_NUM_FORMS": "0",
                "products-MAX_NUM_FORMS": "1000",
                "products-0-id": str(bp.pk),
                "products-0-budget": str(budget.pk),
                "products-0-product": str(self.second_product.pk),
                "products-0-quantity": "2",
            },
        )
        self.assertRedirects(switch_response, reverse("budget_detail", args=[budget.pk]))
        bp.refresh_from_db()
        self.assertEqual(bp.unit_price, self.second_product.price)
        self.assertEqual(bp.total_price, Decimal("240.00"))

    def test_budget_list_status_filter_pagination_delete_and_404(self):
        draft = Budget.objects.create(client=self.customer, status=Budget.Status.DRAFT)
        confirmed = Budget.objects.create(
            client=self.customer, status=Budget.Status.CONFIRMED
        )

        list_response = self.client.get(
            reverse("budget_list"), {"status": Budget.Status.CONFIRMED}
        )
        self.assertEqual(list_response.status_code, 200)
        self.assertContains(list_response, f"#{confirmed.pk}")
        self.assertNotContains(list_response, f"#{draft.pk}")
        self.assertNotContains(
            list_response, reverse("budget_delete", args=[confirmed.pk])
        )

        invalid_status_response = self.client.get(
            reverse("budget_list"), {"status": "INVALIDO", "paginate": "1"}
        )
        self.assertEqual(invalid_status_response.status_code, 200)
        self.assertEqual(invalid_status_response.context["current_status"], "")
        self.assertNotContains(invalid_status_response, "Limpar filtro")
        self.assertContains(invalid_status_response, "?page=2&amp;paginate=1")
        self.assertNotContains(invalid_status_response, "INVALIDO")

        paginated_response = self.client.get(reverse("budget_list"), {"paginate": "1"})
        self.assertEqual(paginated_response.status_code, 200)
        self.assertTrue(paginated_response.context["is_paginated"])
        self.assertEqual(len(paginated_response.context["budgets"]), 1)
        self.assertContains(paginated_response, "?page=2&amp;paginate=1")

        invalid_paginate_response = self.client.get(
            reverse("budget_list"), {"paginate": "abc"}
        )
        self.assertEqual(invalid_paginate_response.status_code, 200)

        # Confirmed budget cannot be deleted
        confirmed_delete_get = self.client.get(
            reverse("budget_delete", args=[confirmed.pk])
        )
        self.assertRedirects(
            confirmed_delete_get, reverse("budget_detail", args=[confirmed.pk])
        )
        confirmed_delete_post = self.client.post(
            reverse("budget_delete", args=[confirmed.pk])
        )
        self.assertRedirects(
            confirmed_delete_post, reverse("budget_detail", args=[confirmed.pk])
        )
        self.assertTrue(Budget.objects.filter(pk=confirmed.pk).exists())

        delete_response = self.client.post(reverse("budget_delete", args=[draft.pk]))
        self.assertRedirects(delete_response, reverse("budget_list"))
        self.assertFalse(Budget.objects.filter(pk=draft.pk).exists())

        for url_name in (
            "budget_detail",
            "budget_update",
            "budget_delete",
            "budget_pdf",
        ):
            not_found = self.client.get(reverse(url_name, args=[999999]))
            self.assertEqual(not_found.status_code, 404)


class BudgetPDFTests(TestCase):
    def setUp(self):
        self.customer = Client.objects.create(
            name="Maria Silva",
            cpf_cnpj=VALID_CPF,
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        self.product = Product.objects.create(
            name="Notebook",
            price=Decimal("2500.00"),
            ncm="84713012",
        )
        self.confirmed_budget = Budget.objects.create(
            client=self.customer,
            status=Budget.Status.CONFIRMED,
            annotation="Garantia de 90 dias.",
        )
        Service.objects.create(
            budget=self.confirmed_budget,
            description="Instalacao de sistema operacional",
            value=Decimal("300.00"),
            service_type=Service.ServiceType.PREVENTIVE,
        )
        BudgetProduct.objects.create(
            budget=self.confirmed_budget,
            product=self.product,
            quantity=2,
        )

    def test_confirmed_budget_downloads_valid_pdf(self):
        response = self.client.get(
            reverse("budget_pdf", args=[self.confirmed_budget.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertEqual(
            response["Content-Disposition"],
            f'attachment; filename="orcamento-{self.confirmed_budget.pk}.pdf"',
        )
        self.assertTrue(response.content.startswith(b"%PDF-"))

    def test_non_finalized_budgets_cannot_download_pdf(self):
        for status in (
            Budget.Status.DRAFT,
            Budget.Status.SENT,
            Budget.Status.CANCELLED,
        ):
            budget = Budget.objects.create(client=self.customer, status=status)
            response = self.client.get(reverse("budget_pdf", args=[budget.pk]))
            self.assertEqual(response.status_code, 403)

    def test_pdf_html_contains_budget_client_items_and_totals_frozen_at_snapshot_price(self):
        self.product.price = Decimal("9999.00")
        self.product.save()

        html = render_budget_pdf_html(self.confirmed_budget)

        self.assertIn(f"Orçamento #{self.confirmed_budget.pk}", html)
        self.assertIn("Maria Silva", html)
        self.assertIn(VALID_CPF, html)
        self.assertIn("Instalacao de sistema operacional", html)
        self.assertIn("Notebook", html)
        self.assertIn("84713012", html)
        self.assertIn("Garantia de 90 dias.", html)
        self.assertIn("2500", html)
        self.assertIn("5300", html)
        self.assertNotIn("9999", html)

    def test_pdf_button_visible_only_for_finalized_budgets_in_detail_and_list(self):
        draft = Budget.objects.create(client=self.customer, status=Budget.Status.DRAFT)
        confirmed_pdf_url = reverse("budget_pdf", args=[self.confirmed_budget.pk])
        draft_pdf_url = reverse("budget_pdf", args=[draft.pk])

        confirmed_detail = self.client.get(
            reverse("budget_detail", args=[self.confirmed_budget.pk])
        )
        self.assertContains(confirmed_detail, confirmed_pdf_url)
        self.assertNotContains(
            confirmed_detail, reverse("budget_update", args=[self.confirmed_budget.pk])
        )

        draft_detail = self.client.get(reverse("budget_detail", args=[draft.pk]))
        self.assertNotContains(draft_detail, draft_pdf_url)
        self.assertContains(draft_detail, reverse("budget_update", args=[draft.pk]))

        list_response = self.client.get(reverse("budget_list"))
        self.assertContains(list_response, confirmed_pdf_url)
        self.assertNotContains(list_response, draft_pdf_url)
