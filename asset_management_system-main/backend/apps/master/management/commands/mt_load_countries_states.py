#  Load fixtures of countries and states into the database from a JSON file.
import logging
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from apps.multi_tenancy.models import ClientOrganization
from apps.multi_tenancy.service import setup_tenant_database
from apps.multi_tenancy.tenant_context import tenant_context
from apps.master.models import Country, State
from apps.multi_tenancy.tenant_context import get_current_tenant_db_alias

import pycountry

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Load countries and states from countries_states_combined.json file'

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument(
            '--tenant',
            type=str,
            help='Tenant UUID. If provided, tenant migrations will run on the tenant DB.'
        )

    def handle(self, *args, **options): 


        tenant_uuid = options.get("tenant")
        
        if tenant_uuid and tenant_uuid != "default":

            # Get the list of active client organization
            organization = ClientOrganization.objects.get(id=tenant_uuid)

            with tenant_context(organization.id):
                # Setup the tenant database (add DB config to Django at runtime)
                setup_tenant_database(organization)

                self.stdout.write(f"Loading data for tenant {organization.name} ({organization.id})")
                self._load_data()

                self.stdout.write(f"Data loading completed for tenant {organization.name} ({organization.id})")

        else:

            organizations = ClientOrganization.objects.filter(is_active=True)
            for organization in organizations:
                try:
                    with tenant_context(organization.id):
                        # Setup the tenant database (add DB config to Django at runtime)
                        setup_tenant_database(organization)

                        self.stdout.write(f"Loading data for tenant {organization.name} ({organization.id})")
                        self._load_data()
                        self.stdout.write(f"Data loading completed for tenant {organization.name} ({organization.id})")

                except Exception as e:
                    self.stdout.write(f"Error loading data for tenant {organization.name} ({organization.id}): {str(e)}")


    def _load_data(self):

        try:

            with transaction.atomic(using=get_current_tenant_db_alias()):

                # ----------------------------------------------------------------
                # 1. Countries — single SELECT + single bulk INSERT
                # ----------------------------------------------------------------
                all_py_countries = list(pycountry.countries)
                py_country_map = {c.alpha_3: c for c in all_py_countries}

                existing_country_codes = set(
                    Country.objects.values_list('code', flat=True)
                )

                new_countries = [
                    Country(code=c.alpha_3, name=c.name)
                    for c in all_py_countries
                    if c.alpha_3 not in existing_country_codes
                ]

                if new_countries:
                    Country.objects.bulk_create(new_countries, ignore_conflicts=True)
                    self.stdout.write(f"Created {len(new_countries)} new countries")
                else:
                    self.stdout.write("Countries already up to date")

                # Re-fetch all countries in one query for the state FK lookups
                all_countries = {c.code: c for c in Country.objects.all()}

                # ----------------------------------------------------------------
                # 2. States — single SELECT + single bulk INSERT
                # ----------------------------------------------------------------
                existing_states = set(
                    State.objects.values_list('country_id', 'code')
                )

                new_states = []
                for alpha_3, country in all_countries.items():
                    py_country = py_country_map.get(alpha_3)
                    if not py_country:
                        continue

                    subdivisions = pycountry.subdivisions.get(country_code=py_country.alpha_2)
                    if not subdivisions:
                        continue

                    for subdivision in subdivisions:
                        parts = subdivision.code.split('-', 1)
                        if len(parts) < 2 or not parts[1]:
                            logger.warning(f"Skipping subdivision with unexpected code format: {subdivision.code}")
                            continue
                        state_code = parts[1]
                        if (country.id, state_code) not in existing_states:
                            new_states.append(State(
                                country=country,
                                code=state_code,
                                name=subdivision.name,
                            ))

                if new_states:
                    State.objects.bulk_create(new_states, ignore_conflicts=True, batch_size=500)
                    self.stdout.write(f"Created {len(new_states)} new states/subdivisions")
                else:
                    self.stdout.write("States already up to date")

                self.stdout.write('Successfully loaded countries and states')

        except Exception as e:
            self.stdout.write(f'Error loading data: {str(e)}')
            logger.error(f'Error loading data: {str(e)}', exc_info=True)