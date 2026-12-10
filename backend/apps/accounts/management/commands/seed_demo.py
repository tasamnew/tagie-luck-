from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.utils.text import slugify
from decimal import Decimal
from datetime import timedelta

from apps.accounts.models import Role, UserRole, UserProfile
from apps.products.models import Category, Product
from apps.campaigns.models import Campaign
from apps.compliance.models import LegalAuthorization
from apps.payments.models import PaymentMethod

User = get_user_model()


class Command(BaseCommand):
    help = 'Seed demo data for TAGIE LUCK (demo mode).'

    def handle(self, *args, **options):
        # Roles
        roles = [
            ('super_admin', 'Full platform access'),
            ('campaign_manager', 'Manage products and campaigns'),
            ('finance_admin', 'Manage payments and financial reports'),
            ('support_staff', 'Manage support and user issues'),
        ]
        role_objs = {}
        for name, desc in roles:
            role_objs[name], _ = Role.objects.get_or_create(name=name, defaults={'description': desc})

        # Admin
        admin, created = User.objects.get_or_create(
            username='admin',
            defaults={'email': 'admin@tagieluck.local', 'is_staff': True, 'is_superuser': True, 'is_email_verified': True, 'display_name': 'TAGIE Admin'}
        )
        if created:
            admin.set_password('AdminPass123!')
            admin.save()
            UserProfile.objects.get_or_create(user=admin, defaults={'full_name': 'Platform Administrator'})
            self.stdout.write(self.style.SUCCESS('Created admin / AdminPass123!'))
        for rname in role_objs:
            UserRole.objects.get_or_create(user=admin, role=role_objs[rname])

        # Demo users
        demo_users = [
            ('abel', 'abel@example.com', 'Abel T.'),
            ('sara', 'sara@example.com', 'Sara M.'),
            ('miki', 'miki@example.com', 'Miki D.'),
        ]
        for uname, email, display in demo_users:
            u, created = User.objects.get_or_create(username=uname, defaults={'email': email, 'display_name': display, 'is_email_verified': True})
            if created:
                u.set_password('DemoPass123!')
                u.save()
                UserProfile.objects.get_or_create(user=u, defaults={'full_name': display})
        self.stdout.write('Demo users: abel/sara/miki password DemoPass123!')

        # Authorization (demo)
        auth, _ = LegalAuthorization.objects.get_or_create(
            reference_number='DEMO-AUTH-001',
            defaults={
                'name': 'Demo Authorization (Not a real license)',
                'authority_name': 'Demo Authority',
                'description': 'Demo-only authorization record. Not a real legal approval.',
                'status': LegalAuthorization.STATUS_VERIFIED,
                'valid_from': timezone.localdate() - timedelta(days=10),
                'valid_to': timezone.localdate() + timedelta(days=365),
                'verified_at': timezone.now(),
                'notes': 'FOR DEMO ONLY.'
            }
        )

        # Categories
        categories = [
            ('Shoes & Sneakers', 'shoe-sneakers', 'Footwear prizes'),
            ('Bicycles & Motorcycles', 'bicycles-motorcycles', 'Two-wheel prizes'),
            ('Laptops & Computers', 'laptops-computers', 'Computing prizes'),
            ('Smartphones & Tablets', 'smartphones-tablets', 'Mobile device prizes'),
            ('TVs & Electronics', 'tvs-electronics', 'Home electronics'),
            ('Gaming Consoles', 'gaming-consoles', 'Gaming prizes'),
            ('Clothes & Fashion', 'clothes-fashion', 'Fashion prizes'),
            ('Watches & Accessories', 'watches-accessories', 'Accessories'),
            ('Home Appliances', 'home-appliances', 'Appliances for home'),
        ]
        cat_objs = {}
        for name, slug, desc in categories:
            cat_objs[slug], _ = Category.objects.get_or_create(slug=slug, defaults={'name': name, 'description': desc})

        # Products
        products_data = [
            ('Nike Air Max Pulse', 'nike-air-max-pulse', 'shoe-sneakers', 'Nike', 'Air Max Pulse', 9500, {'size_range': '40-44', 'color': 'White/Black'}),
            ('Samsung Galaxy S24', 'samsung-galaxy-s24', 'smartphones-tablets', 'Samsung', 'Galaxy S24', 85000, {'storage': '256GB', 'ram': '8GB'}),
            ('Dell Inspiron 15', 'dell-inspiron-15', 'laptops-computers', 'Dell', 'Inspiron 15', 78000, {'cpu': 'Intel i5', 'ram': '16GB', 'ssd': '512GB'}),
            ('LG 55" 4K Smart TV', 'lg-55-4k-smart-tv', 'tvs-electronics', 'LG', '55UQ8000', 65000, {'size': '55 inch', 'resolution': '4K UHD'}),
            ('PlayStation 5', 'playstation-5', 'gaming-consoles', 'Sony', 'PS5 Slim', 72000, {'storage': '1TB', 'edition': 'Disc'}),
            ('Roadmaster Bicycle', 'roadmaster-bicycle', 'bicycles-motorcycles', 'Roadmaster', 'R26', 18000, {'type': 'Mountain', 'gears': '21-speed'}),
        ]
        for name, slug, cat_slug, brand, model_name, value, specs in products_data:
            Product.objects.get_or_create(
                slug=slug,
                defaults={
                    'category': cat_objs[cat_slug],
                    'name': name,
                    'brand': brand,
                    'model_name': model_name,
                    'description': f'{name} - premium prize item on TAGIE LUCK. Demo listing.',
                    'retail_value': Decimal(value),
                    'currency': 'ETB',
                    'is_active': True,
                    'is_featured': True,
                    'specifications': specs,
                }
            )

        # Campaigns
        now = timezone.now()
        def mk_campaign(title, product_slug, price, max_tickets, status, closes_days, draw_trigger='deadline', sold=0):
            product = Product.objects.get(slug=product_slug)
            slug = slugify(title)
            c, created = Campaign.objects.get_or_create(
                slug=slug,
                defaults={
                    'product': product,
                    'title': title,
                    'description': f'Win a {product.name} through TAGIE LUCK. This is a DEMO campaign with simulated transactions.',
                    'ticket_price': Decimal(price),
                    'currency': 'ETB',
                    'max_tickets': max_tickets,
                    'tickets_sold_count': sold,
                    'starts_at': now - timedelta(days=2),
                    'closes_at': now + timedelta(days=closes_days),
                    'draw_date': now + timedelta(days=closes_days, hours=2),
                    'status': status,
                    'draw_trigger': draw_trigger,
                    'is_paid': True,
                    'is_demo': True,
                    'legal_authorization_verified': True,
                    'authorization_reference': 'DEMO-AUTH-001',
                    'authorization': auth,
                    'terms_and_conditions': 'DEMO ONLY. No real money. No real prize. Must be 18+ in real campaigns. Subject to local laws and authorization.',
                    'eligibility_requirements': 'Demo participants only. Real campaigns require verified identity and legal eligibility.',
                    'min_age': 18,
                    'created_by': admin,
                }
            )
            return c

        mk_campaign('Win a Samsung Galaxy S24 (Demo)', 'samsung-galaxy-s24', 200, 100, Campaign.STATUS_ACTIVE, 10)
        mk_campaign('Win a PlayStation 5 (Demo)', 'playstation-5', 150, 80, Campaign.STATUS_PUBLISHED, 15)
        mk_campaign('Win Nike Air Max Pulse (Demo)', 'nike-air-max-pulse', 50, 60, Campaign.STATUS_ACTIVE, 5)
        mk_campaign('Win Dell Inspiron 15 (Demo)', 'dell-inspiron-15', 250, 120, Campaign.STATUS_PUBLISHED, 20)
        mk_campaign('Win LG 55\" 4K Smart TV (Demo)', 'lg-55-4k-smart-tv', 300, 90, Campaign.STATUS_ACTIVE, 12)

        # Payment methods (demo)
        PaymentMethod.objects.get_or_create(
            name='Telebirr (Demo)',
            defaults={
                'provider_type': PaymentMethod.PROVIDER_TELEBIRR,
                'account_holder_name': 'TAGIE LUCK DEMO',
                'account_number': '0911000000',
                'instructions': 'DEMO ONLY. Send the ticket amount to this Telebirr number, then upload your screenshot and transaction reference. An admin will verify before issuing tickets.',
                'is_active': True,
            }
        )
        PaymentMethod.objects.get_or_create(
            name='CBE Birr (Demo)',
            defaults={
                'provider_type': PaymentMethod.PROVIDER_CBE_BIRR,
                'account_holder_name': 'TAGIE LUCK DEMO',
                'account_number': '0922000000',
                'instructions': 'DEMO ONLY. Send the ticket amount to this CBE Birr number, then upload your screenshot and transaction reference. An admin will verify before issuing tickets.',
                'is_active': True,
            }
        )

        self.stdout.write(self.style.SUCCESS('Demo seed complete.'))
        self.stdout.write('Login: admin / AdminPass123! (staff)')
        self.stdout.write('Demo users: abel,sara,miki / DemoPass123!')

