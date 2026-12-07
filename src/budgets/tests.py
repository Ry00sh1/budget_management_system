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
from providers.test_utils import PROVIDER_CNPJ_2, create_test_provider

VALID_CPF = "52998224725"
VALID_CNPJ_CLIENT = "11444777000161"


class BudgetModelTests(TestCase):
    def setUp(self):
        _, self.provider = create_test_provider()
        self.customer = Client.objects.create(
            service_provider=self.provider,
            name="Maria Silva",
            email="maria@exemplo.com",
            cpf_cnpj=VALID_CPF,
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        self.budget = Budget.objects.create(
            service_provider=self.provider,
            client=self.customer,
        )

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
            Budget.Status.NF_CONFIRMED,
            Budget.Status.NF_ISSUED,
            Budget.Status.CANCELLED,
        ):
            budget = Budget(
                service_provider=self.provider,
                client=self.customer,
                status=invalid_initial,
            )
            with self.assertRaises(ValidationError) as context:
                budget.full_clean()
            self.assertIn("status", context.exception.message_dict)

    def test_valid_pipeline_transitions_pass_validation(self):
        # Path 1: DRAFT -> SENT -> DRAFT -> SENT -> NF_CONFIRMED -> NF_ISSUED
        self.budget.status = Budget.Status.SENT
        self.budget.full_clean()
        self.budget.save()
        self.assertFalse(self.budget.is_editable)
        self.assertTrue(self.budget.can_download_pdf)

        self.budget.status = Budget.Status.DRAFT
        self.budget.full_clean()
        self.budget.save()
        self.assertTrue(self.budget.is_editable)

        self.budget.status = Budget.Status.SENT
        self.budget.full_clean()
        self.budget.save()

        self.budget.status = Budget.Status.NF_CONFIRMED
        self.budget.full_clean()
        self.budget.save()
        self.assertFalse(self.budget.is_editable)
        self.assertEqual(
            self.budget.get_allowed_next_statuses(), (Budget.Status.NF_ISSUED,)
        )

        self.budget.status = Budget.Status.NF_ISSUED
        self.budget.full_clean()
        self.budget.save()
        self.assertTrue(self.budget.is_finalized)
        self.assertFalse(self.budget.is_editable)
        self.assertEqual(self.budget.get_allowed_next_statuses(), ())

        # Path 2: DRAFT -> SENT -> CANCELLED
        other = Budget.objects.create(
            service_provider=self.provider,
            client=self.customer,
        )
        other.status = Budget.Status.SENT
        other.full_clean()
        other.save()

        other.status = Budget.Status.CANCELLED
        other.full_clean()
        other.save()
        self.assertTrue(other.is_finalized)
        self.assertFalse(other.is_editable)
        self.assertEqual(other.get_allowed_next_statuses(), ())

    def test_invalid_status_transitions_raise_validation_error(self):
        # DRAFT cannot jump to NF_CONFIRMED, NF_ISSUED or CANCELLED directly
        for target in (
            Budget.Status.NF_CONFIRMED,
            Budget.Status.NF_ISSUED,
            Budget.Status.CANCELLED,
        ):
            self.budget.status = target
            with self.assertRaises(ValidationError) as context:
                self.budget.full_clean()
            self.assertIn("status", context.exception.message_dict)

        # NF_CONFIRMED can only transition to NF_ISSUED
        nf_confirmed = Budget.objects.create(
            service_provider=self.provider,
            client=self.customer,
            status=Budget.Status.NF_CONFIRMED,
        )
        for target in (
            Budget.Status.DRAFT,
            Budget.Status.SENT,
            Budget.Status.CANCELLED,
        ):
            nf_confirmed.status = target
            with self.assertRaises(ValidationError) as context:
                nf_confirmed.full_clean()
            self.assertIn("status", context.exception.message_dict)

        # NF_ISSUED and CANCELLED are terminal states
        for terminal_status in (Budget.Status.NF_ISSUED, Budget.Status.CANCELLED):
            terminal = Budget.objects.create(
                service_provider=self.provider,
                client=self.customer,
                status=terminal_status,
            )
            for target in Budget.Status.values:
                if target == terminal_status:
                    continue
                terminal.status = target
                with self.assertRaises(ValidationError) as context:
                    terminal.full_clean()
                self.assertIn("status", context.exception.message_dict)

    def test_non_draft_budget_and_its_items_reject_model_edits(self):
        sent = Budget.objects.create(
            service_provider=self.provider,
            client=self.customer,
            status=Budget.Status.SENT,
            annotation="Original",
        )
        sent.annotation = "Editado no admin"
        with self.assertRaises(ValidationError):
            sent.full_clean()

        # Returning SENT -> DRAFT without modifying fields remains valid
        sent.annotation = "Original"
        sent.status = Budget.Status.DRAFT
        sent.full_clean()

        service = Service(
            budget=Budget.objects.create(
                service_provider=self.provider,
                client=self.customer,
                status=Budget.Status.SENT,
            ),
            description="Servico indevido",
            value=Decimal("100.00"),
            service_type=Service.ServiceType.PREVENTIVE,
        )
        with self.assertRaises(ValidationError):
            service.full_clean()

        product = Product.objects.create(
            service_provider=self.provider,
            name="Notebook",
            price=Decimal("2500.00"),
        )
        bp = BudgetProduct(
            budget=Budget.objects.create(
                service_provider=self.provider,
                client=self.customer,
                status=Budget.Status.NF_CONFIRMED,
            ),
            product=product,
            quantity=1,
        )
        with self.assertRaises(ValidationError):
            bp.full_clean()

    def test_cross_provider_client_and_product_are_rejected(self):
        _, other_provider = create_test_provider(
            username="outro",
            email="outro@exemplo.com",
            cpf_cnpj=PROVIDER_CNPJ_2,
        )
        other_client = Client.objects.create(
            service_provider=other_provider,
            name="Cliente Outro",
            email="outro.cliente@exemplo.com",
            cpf_cnpj=VALID_CPF,
            telephone_number="11999999999",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        bad_budget = Budget(
            service_provider=self.provider,
            client=other_client,
        )
        with self.assertRaises(ValidationError) as ctx:
            bad_budget.full_clean()
        self.assertIn("client", ctx.exception.message_dict)

        other_product = Product.objects.create(
            service_provider=other_provider,
            name="Produto Outro",
            price=Decimal("50.00"),
        )
        bad_bp = BudgetProduct(
            budget=self.budget,
            product=other_product,
            quantity=1,
        )
        with self.assertRaises(ValidationError) as ctx:
            bad_bp.full_clean()
        self.assertIn("product", ctx.exception.message_dict)


class ServiceModelTests(TestCase):
    def setUp(self):
        _, self.provider = create_test_provider()
        client = Client.objects.create(
            service_provider=self.provider,
            name="Maria Silva",
            email="maria@exemplo.com",
            cpf_cnpj=VALID_CPF,
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        self.budget = Budget.objects.create(
            service_provider=self.provider,
            client=client,
        )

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
        _, self.provider = create_test_provider()
        client = Client.objects.create(
            service_provider=self.provider,
            name="Maria Silva",
            email="maria@exemplo.com",
            cpf_cnpj=VALID_CPF,
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        budget = Budget.objects.create(
            service_provider=self.provider,
            client=client,
        )
        self.product = Product.objects.create(
            service_provider=self.provider,
            name="Notebook",
            price=Decimal("2500.00"),
            ncm="84713012",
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
        self.user, self.provider = create_test_provider()
        self.client.force_login(self.user)
        self.customer = Client.objects.create(
            service_provider=self.provider,
            name="Maria Silva",
            email="maria@exemplo.com",
            cpf_cnpj=VALID_CPF,
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        self.product = Product.objects.create(
            service_provider=self.provider,
            name="Notebook",
            price=Decimal("2500.00"),
            ncm="84713012",
        )
        self.second_product = Product.objects.create(
            service_provider=self.provider,
            name="Mouse sem fio",
            price=Decimal("120.00"),
            ncm="84716053",
        )

    def test_budget_totals_on_empty_and_populated_budget(self):
        budget = Budget.objects.create(
            service_provider=self.provider,
            client=self.customer,
        )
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
        create_form = BudgetForm(service_provider=self.provider)
        create_status = create_form.fields["status"]
        self.assertIsInstance(create_status, forms.ChoiceField)
        assert isinstance(create_status, forms.ChoiceField)
        assert isinstance(create_status.choices, list)
        self.assertEqual(
            [choice[0] for choice in create_status.choices],
            [Budget.Status.DRAFT],
        )

        draft = Budget.objects.create(
            service_provider=self.provider,
            client=self.customer,
            status=Budget.Status.DRAFT,
        )
        draft_form = BudgetForm(instance=draft, service_provider=self.provider)
        draft_status = draft_form.fields["status"]
        assert isinstance(draft_status, forms.ChoiceField)
        assert isinstance(draft_status.choices, list)
        self.assertEqual(
            set(choice[0] for choice in draft_status.choices),
            {Budget.Status.DRAFT, Budget.Status.SENT},
        )

        sent = Budget.objects.create(
            service_provider=self.provider,
            client=self.customer,
            status=Budget.Status.SENT,
        )
        sent_form = BudgetForm(instance=sent, service_provider=self.provider)
        sent_status = sent_form.fields["status"]
        assert isinstance(sent_status, forms.ChoiceField)
        assert isinstance(sent_status.choices, list)
        self.assertEqual(
            set(choice[0] for choice in sent_status.choices),
            {
                Budget.Status.DRAFT,
                Budget.Status.SENT,
                Budget.Status.NF_CONFIRMED,
                Budget.Status.CANCELLED,
            },
        )

    def test_budget_create_get_uses_formset_combobox_and_preselects_client(self):
        response = self.client.get(
            reverse("budget_create"), {"client": str(self.customer.pk)}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(
            response.context["budgetproduct_formset"], BudgetProductFormSet
        )
        self.assertEqual(response.context["form"].initial["client"], self.customer.pk)
        self.assertContains(response, reverse("product_search"))
        self.assertContains(response, 'id="confirm-item-delete-dialog"')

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
        self.assertEqual(budget.service_provider, self.provider)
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
        budget = Budget.objects.create(
            service_provider=self.provider,
            client=self.customer,
            status=Budget.Status.DRAFT,
        )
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

    def test_budget_update_blocks_all_non_draft_statuses(self):
        for locked_status in (
            Budget.Status.SENT,
            Budget.Status.NF_CONFIRMED,
            Budget.Status.NF_ISSUED,
            Budget.Status.CANCELLED,
        ):
            budget = Budget.objects.create(
                service_provider=self.provider,
                client=self.customer,
                status=locked_status,
            )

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

    def test_budget_status_update_view_executes_and_validates_pipeline(self):
        budget = Budget.objects.create(
            service_provider=self.provider,
            client=self.customer,
            status=Budget.Status.DRAFT,
        )

        # Invalid jump DRAFT -> NF_CONFIRMED
        invalid_response = self.client.post(
            reverse("budget_status_update", args=[budget.pk]),
            {"status": Budget.Status.NF_CONFIRMED},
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

        # Valid SENT -> DRAFT
        back_response = self.client.post(
            reverse("budget_status_update", args=[budget.pk]),
            {"status": Budget.Status.DRAFT},
        )
        self.assertRedirects(back_response, reverse("budget_detail", args=[budget.pk]))
        budget.refresh_from_db()
        self.assertEqual(budget.status, Budget.Status.DRAFT)

        # Valid DRAFT -> SENT -> NF_CONFIRMED -> NF_ISSUED
        self.client.post(
            reverse("budget_status_update", args=[budget.pk]),
            {"status": Budget.Status.SENT},
        )
        self.client.post(
            reverse("budget_status_update", args=[budget.pk]),
            {"status": Budget.Status.NF_CONFIRMED},
        )
        budget.refresh_from_db()
        self.assertEqual(budget.status, Budget.Status.NF_CONFIRMED)

        # Invalid NF_CONFIRMED -> CANCELLED
        self.client.post(
            reverse("budget_status_update", args=[budget.pk]),
            {"status": Budget.Status.CANCELLED},
        )
        budget.refresh_from_db()
        self.assertEqual(budget.status, Budget.Status.NF_CONFIRMED)

        # Valid NF_CONFIRMED -> NF_ISSUED
        self.client.post(
            reverse("budget_status_update", args=[budget.pk]),
            {"status": Budget.Status.NF_ISSUED},
        )
        budget.refresh_from_db()
        self.assertEqual(budget.status, Budget.Status.NF_ISSUED)

        # GET not allowed
        get_response = self.client.get(reverse("budget_status_update", args=[budget.pk]))
        self.assertEqual(get_response.status_code, 405)

        # Invalid/empty status does not change budget status
        for bad_status in ("", "INEXISTENTE", Budget.Status.DRAFT):
            bad_response = self.client.post(
                reverse("budget_status_update", args=[budget.pk]),
                {"status": bad_status},
            )
            self.assertRedirects(
                bad_response, reverse("budget_detail", args=[budget.pk])
            )
            budget.refresh_from_db()
            self.assertEqual(budget.status, Budget.Status.NF_ISSUED)

        missing_response = self.client.post(
            reverse("budget_status_update", args=[999999]),
            {"status": Budget.Status.SENT},
        )
        self.assertEqual(missing_response.status_code, 404)

    def test_budget_update_rejects_invalid_formset_atomically_and_refreshes_unit_price(self):
        budget = Budget.objects.create(
            service_provider=self.provider,
            client=self.customer,
            status=Budget.Status.DRAFT,
            annotation="Antes",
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
        draft = Budget.objects.create(
            service_provider=self.provider,
            client=self.customer,
            status=Budget.Status.DRAFT,
        )
        issued = Budget.objects.create(
            service_provider=self.provider,
            client=self.customer,
            status=Budget.Status.NF_ISSUED,
        )

        list_response = self.client.get(
            reverse("budget_list"), {"status": Budget.Status.NF_ISSUED}
        )
        self.assertEqual(list_response.status_code, 200)
        self.assertContains(list_response, f"#{issued.pk}")
        self.assertNotContains(list_response, f"#{draft.pk}")
        self.assertNotContains(
            list_response, reverse("budget_delete", args=[issued.pk])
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

        # Non-draft budget cannot be deleted
        issued_delete_get = self.client.get(
            reverse("budget_delete", args=[issued.pk])
        )
        self.assertRedirects(
            issued_delete_get, reverse("budget_detail", args=[issued.pk])
        )
        issued_delete_post = self.client.post(
            reverse("budget_delete", args=[issued.pk])
        )
        self.assertRedirects(
            issued_delete_post, reverse("budget_detail", args=[issued.pk])
        )
        self.assertTrue(Budget.objects.filter(pk=issued.pk).exists())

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
        self.user, self.provider = create_test_provider()
        self.client.force_login(self.user)
        self.pf_customer = Client.objects.create(
            service_provider=self.provider,
            name="Maria Silva",
            email="maria@exemplo.com",
            cpf_cnpj=VALID_CPF,
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        self.pj_customer = Client.objects.create(
            service_provider=self.provider,
            name="Empresa Cliente LTDA",
            email="financeiro@empresacliente.com",
            cpf_cnpj=VALID_CNPJ_CLIENT,
            telephone_number="1133334444",
            client_type=Client.ClientType.LEGAL_ENTITY,
        )
        self.product = Product.objects.create(
            service_provider=self.provider,
            name="Notebook",
            price=Decimal("2500.00"),
            ncm="84713012",
        )
        self.budget = Budget.objects.create(
            service_provider=self.provider,
            client=self.pf_customer,
            status=Budget.Status.DRAFT,
            annotation="Garantia de 90 dias.",
        )
        Service.objects.create(
            budget=self.budget,
            description="Instalacao de sistema operacional",
            value=Decimal("300.00"),
            service_type=Service.ServiceType.PREVENTIVE,
        )
        BudgetProduct.objects.create(
            budget=self.budget,
            product=self.product,
            quantity=2,
        )

    def test_pdf_download_works_for_every_status_in_pipeline(self):
        for status in Budget.Status.values:
            budget = Budget.objects.create(
                service_provider=self.provider,
                client=self.pf_customer,
                status=status,
            )
            response = self.client.get(reverse("budget_pdf", args=[budget.pk]))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response["Content-Type"], "application/pdf")
            self.assertEqual(
                response["Content-Disposition"],
                f'attachment; filename="orcamento-{budget.pk}.pdf"',
            )
            self.assertTrue(response.content.startswith(b"%PDF-"))

    def test_pdf_html_follows_all_layout_and_content_rules(self):
        self.product.price = Decimal("9999.00")
        self.product.save()

        html = render_budget_pdf_html(self.budget)

        # Must not mention application name or NCM or generic CPF/CNPJ or client type
        self.assertNotIn("Budget Manager", html)
        self.assertNotIn("84713012", html)
        self.assertNotIn("<th>NCM</th>", html)
        self.assertNotIn("CPF / CNPJ", html)
        self.assertNotIn("CPF/CNPJ", html)
        self.assertNotIn("Pessoa Física", html)
        self.assertNotIn("Pessoa Jurídica", html)
        self.assertNotIn("Dados do cliente", html)

        # Must contain Prestador de Serviços & Tomador de Serviços with dynamic doc labels
        self.assertIn("Prestador de Serviços", html)
        self.assertIn(self.provider.name, html)
        self.assertIn(self.provider.email, html)
        self.assertIn('<span class="label">CNPJ</span>', html)
        self.assertIn("11.222.333/0001-81", html)

        self.assertIn("Tomador de Serviços", html)
        self.assertIn("Maria Silva", html)
        self.assertIn("maria@exemplo.com", html)
        self.assertIn('<span class="label">CPF</span>', html)
        self.assertIn("529.982.247-25", html)

        # Must contain items, snapshot prices and totals
        self.assertIn("Instalacao de sistema operacional", html)
        self.assertIn("Notebook", html)
        self.assertIn("Garantia de 90 dias.", html)
        self.assertIn("2500", html)
        self.assertIn("5300", html)
        self.assertNotIn("9999", html)

        # PJ client shows CNPJ label
        pj_budget = Budget.objects.create(
            service_provider=self.provider,
            client=self.pj_customer,
            status=Budget.Status.SENT,
        )
        pj_html = render_budget_pdf_html(pj_budget)
        self.assertIn("Empresa Cliente LTDA", pj_html)
        self.assertIn("11.444.777/0001-61", pj_html)
        self.assertNotIn('<span class="label">CPF</span>', pj_html)

    def test_pdf_link_always_visible_in_detail_and_list_for_all_statuses(self):
        sent = Budget.objects.create(
            service_provider=self.provider,
            client=self.pf_customer,
            status=Budget.Status.SENT,
        )
        draft_pdf_url = reverse("budget_pdf", args=[self.budget.pk])
        sent_pdf_url = reverse("budget_pdf", args=[sent.pk])

        draft_detail = self.client.get(reverse("budget_detail", args=[self.budget.pk]))
        self.assertContains(draft_detail, draft_pdf_url)
        self.assertContains(draft_detail, reverse("budget_update", args=[self.budget.pk]))

        sent_detail = self.client.get(reverse("budget_detail", args=[sent.pk]))
        self.assertContains(sent_detail, sent_pdf_url)
        self.assertNotContains(sent_detail, reverse("budget_update", args=[sent.pk]))

        list_response = self.client.get(reverse("budget_list"))
        self.assertContains(list_response, draft_pdf_url)
        self.assertContains(list_response, sent_pdf_url)
