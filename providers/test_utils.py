from django.contrib.auth.models import User

from providers.models import ServiceProvider

PROVIDER_CNPJ_1 = "11222333000181"
PROVIDER_CNPJ_2 = "11444777000161"
PROVIDER_CPF_1 = "52998224725"


def create_test_provider(
    *,
    username: str = "prestador1",
    email: str = "prestador1@exemplo.com",
    password: str = "SenhaSegura#123",
    name: str = "Servicos Alpha LTDA",
    cpf_cnpj: str = PROVIDER_CNPJ_1,
    telephone_number: str = "11988887777",
    provider_type: str = ServiceProvider.ProviderType.LEGAL_ENTITY,
) -> tuple[User, ServiceProvider]:
    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
    )
    provider = ServiceProvider.objects.create(
        user=user,
        name=name,
        cpf_cnpj=cpf_cnpj,
        email=email,
        telephone_number=telephone_number,
        provider_type=provider_type,
    )
    return user, provider
