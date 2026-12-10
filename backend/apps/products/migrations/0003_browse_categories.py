from django.db import migrations


CATEGORIES = [
    ('Smartphones', 'smartphones', ['smartphone', 'smartphones-tablets']),
    ('Laptops', 'laptops', ['laptops-computers', 'computers']),
    ('TVs & Electronics', 'tvs-electronics', ['tv-electronics']),
    ('Gaming', 'gaming', ['gaming-consoles']),
    ('Fashion', 'fashion', ['clothes-fashion']),
]


def add_browse_categories(apps, schema_editor):
    Category = apps.get_model('products', 'Category')

    for name, slug, aliases in CATEGORIES:
        match = Category.objects.filter(slug=slug).first()
        if match is None and aliases:
            match = Category.objects.filter(slug__in=aliases).first()

        if match is not None:
            match.name = name
            match.save()
            continue

        if Category.objects.filter(name__iexact=name).exists():
            continue

        Category.objects.create(
            name=name,
            slug=slug,
            description='',
            icon='',
            is_active=True,
        )


class Migration(migrations.Migration):
    dependencies = [
        ('products', '0002_product_condition'),
    ]

    operations = [
        migrations.RunPython(add_browse_categories, migrations.RunPython.noop),
    ]
