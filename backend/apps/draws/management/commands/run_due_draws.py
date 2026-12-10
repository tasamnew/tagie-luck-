from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.campaigns.models import Campaign
from apps.draws.services import evaluate_draw_readiness, run_automatic_draw, DrawError


class Command(BaseCommand):
    help = 'Evaluate campaigns and auto-run draws when configured conditions are satisfied.'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry = options['dry_run']
        # only campaigns that are not completed/cancelled/paused and have no draw
        candidates = Campaign.objects.filter(
            status__in=[Campaign.STATUS_ACTIVE, Campaign.STATUS_PUBLISHED, Campaign.STATUS_CLOSED, Campaign.STATUS_DRAW_READY]
        )
        for campaign in candidates:
            if hasattr(campaign, 'draw_record'):
                continue
            ready, reasons, eligible = evaluate_draw_readiness(campaign)
            if not ready:
                self.stdout.write(f'[skip] {campaign.slug}: {"; ".join(reasons)}')
                continue
            if dry:
                self.stdout.write(self.style.WARNING(f'[dry-run] would draw: {campaign.slug} (eligible={eligible})'))
                continue
            try:
                draw, created = run_automatic_draw(campaign_id=campaign.id, actor=None, auto_publish=True)
                if created:
                    self.stdout.write(self.style.SUCCESS(f'[drawn] {campaign.slug} winner_ticket={draw.winning_ticket_number} eligible={eligible}'))
            except DrawError as e:
                self.stdout.write(self.style.ERROR(f'[error] {campaign.slug}: {e}'))
