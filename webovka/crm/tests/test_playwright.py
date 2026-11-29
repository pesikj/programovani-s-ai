"""Založení případu přes Playwright a ověření uložených údajů."""
import os

from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import tag
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from crm.models import Case, Person


@tag('playwright')
class CaseCreationPlaywrightTests(StaticLiveServerTestCase):
    def setUp(self):
        get_user_model().objects.create_user('browser-user', password='Browser-test-123')
        self.owner = Person.objects.create(name='Playwright Odpovědný člověk')

    def test_create_case_saves_entered_values_to_database(self):
        title = 'Playwright Název případu'
        company = 'Playwright Zákazník'
        count_before = Case.objects.count()

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=os.environ.get('PLAYWRIGHT_HEADLESS', 'True').lower() == 'true',
            )
            try:
                context = browser.new_context()
                page = context.new_page()
                page.goto(self.live_server_url + reverse('crm:case-create'))
                expect(page.get_by_role('heading', name='Přihlášení')).to_be_visible()
                page.get_by_label('Uživatelské jméno').fill('browser-user')
                page.get_by_label('Heslo', exact=True).fill('Browser-test-123')
                page.get_by_role('button', name='Přihlásit se').click()
                page.get_by_role('textbox', name='Název případu (povinné)').fill(title)
                page.get_by_role('textbox', name='Zákazník (povinné)').fill(company)
                page.get_by_label('Odpovědný člověk (povinné)').select_option(
                    str(self.owner.pk))
                page.get_by_role('button', name='Založit případ').click()

                # Detail se zobrazí až po dokončení požadavku, který ukládá případ.
                expect(page.get_by_role('heading', level=1)).to_have_text(title)
                # Ověření trvalého uložení i novým načtením detailu.
                page.reload()
                expect(page.get_by_role('heading', level=1)).to_have_text(title)
                expect(page.locator('.subtitle')).to_have_text(company)
                expect(page.locator('.summary strong')).to_have_text(self.owner.name)
                detail_url = page.url
            finally:
                browser.close()

        # ORM používáme až po ukončení event loopu synchronního Playwright API.
        self.assertEqual(Case.objects.count(), count_before + 1)
        case = Case.objects.get(title=title)
        self.assertEqual(case.company, company)
        self.assertEqual(case.owner_id, self.owner.pk)
        self.assertEqual(case.stage, Case.Stage.ANALYSIS)
        self.assertEqual(
            detail_url,
            self.live_server_url + reverse('crm:case-detail', args=[case.pk]))
