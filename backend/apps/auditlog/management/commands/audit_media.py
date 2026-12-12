"""Report database media references whose files are missing from storage."""

from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError

from apps.payments.models import Payment, PaymentMethod
from apps.products.models import Category, ProductImage


class Command(BaseCommand):
    help = (
        'Check every media file referenced by the database against the active '
        'storage backend and list the ones that are missing (404).'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--strict',
            action='store_true',
            help='Exit with an error when missing files are found.',
        )
        parser.add_argument(
            '--limit',
            type=int,
            default=0,
            help='Only check the first N files (0 = all).',
        )

    def handle(self, *args, **options):
        references = self._collect_references()
        if options['limit']:
            references = references[: options['limit']]

        self.stdout.write(
            f'Checking {len(references)} media file(s) with '
            f'{default_storage.__class__.__module__}.'
            f'{default_storage.__class__.__name__}...'
        )

        missing = []
        for kind, pk, name in references:
            try:
                exists = default_storage.exists(name)
            except Exception as exc:  # storage/network failure
                self.stderr.write(
                    self.style.WARNING(f'Could not check {name}: {exc}')
                )
                continue
            if not exists:
                missing.append((kind, pk, name))
                self.stdout.write(
                    self.style.WARNING(f'MISSING  {kind} #{pk}  {name}')
                )

        if not missing:
            self.stdout.write(
                self.style.SUCCESS('All referenced media files exist.')
            )
            return

        self.stdout.write('')
        self.stdout.write(
            self.style.ERROR(
                f'{len(missing)} of {len(references)} file(s) are missing. '
                'Re-upload them through Django admin or the admin dashboard.'
            )
        )
        if options['strict']:
            raise CommandError(f'{len(missing)} media file(s) are missing.')

    def _collect_references(self):
        references = []

        categories = Category.objects.exclude(image='').exclude(image__isnull=True)
        for category in categories.only('id', 'image').iterator():
            references.append(('category image', category.pk, category.image.name))

        for image in ProductImage.objects.only('id', 'image').iterator():
            if image.image:
                references.append(('product image', image.pk, image.image.name))

        methods = PaymentMethod.objects.exclude(logo='').exclude(logo__isnull=True)
        for method in methods.only('id', 'logo').iterator():
            references.append(('payment method logo', method.pk, method.logo.name))

        payments = Payment.objects.exclude(proof_image='').exclude(
            proof_image__isnull=True
        )
        for payment in payments.only('id', 'proof_image').iterator():
            references.append(('payment proof', payment.pk, payment.proof_image.name))

        return references
