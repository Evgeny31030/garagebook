from django.test import TestCase
from django.urls import reverse

from .models import Vehicle, latest_vehicle_year


class VehiclePageTests(TestCase):
    def setUp(self):
        self.create_url = reverse("vehicle_create")
        self.list_url = reverse("vehicle_list")
        self.valid_data = {
            "make": "Kia",
            "model": "Sportage",
            "year": 2023,
            "current_mileage": 45000,
        }

    def test_create_page_is_available(self):
        response = self.client.get(self.create_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Save vehicle")

    def test_creating_vehicle_persists_and_redirects_to_its_detail_page(self):
        response = self.client.post(self.create_url, self.valid_data)

        vehicle = Vehicle.objects.get()
        self.assertRedirects(response, reverse("vehicle_detail", args=[vehicle.pk]))
        self.assertEqual(vehicle.make, "Kia")
        self.assertEqual(vehicle.model, "Sportage")
        self.assertEqual(vehicle.year, 2023)
        self.assertEqual(vehicle.current_mileage, 45000)

        # A separate request reads the saved vehicle from the database.
        detail = self.client.get(reverse("vehicle_detail", args=[vehicle.pk]))
        self.assertContains(detail, "2023 Kia Sportage")
        self.assertContains(detail, "45000 km")

    def test_list_shows_saved_vehicles_and_links_to_details(self):
        older = Vehicle.objects.create(
            make="Toyota", model="Corolla", year=2020, current_mileage=10000
        )
        newer = Vehicle.objects.create(**self.valid_data)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "2020 Toyota Corolla")
        self.assertContains(response, "2023 Kia Sportage")
        self.assertContains(response, reverse("vehicle_detail", args=[older.pk]))
        self.assertContains(response, reverse("vehicle_detail", args=[newer.pk]))
        self.assertEqual(list(response.context["vehicles"]), [newer, older])

    def test_empty_list_invites_user_to_add_vehicle(self):
        response = self.client.get(self.list_url)

        self.assertContains(response, "No vehicles yet")
        self.assertContains(response, self.create_url)

    def test_detail_shows_only_requested_vehicle(self):
        requested = Vehicle.objects.create(**self.valid_data)
        Vehicle.objects.create(
            make="Toyota", model="Corolla", year=2020, current_mileage=10000
        )

        response = self.client.get(reverse("vehicle_detail", args=[requested.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "2023 Kia Sportage")
        self.assertContains(response, "45000 km")
        self.assertNotContains(response, "Toyota Corolla")

    def test_missing_required_fields_show_errors_without_saving(self):
        for field in self.valid_data:
            with self.subTest(field=field):
                data = self.valid_data.copy()
                data[field] = ""

                response = self.client.post(self.create_url, data)

                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
                self.assertEqual(Vehicle.objects.count(), 0)

    def test_year_boundaries_are_accepted(self):
        for year in (1886, latest_vehicle_year()):
            with self.subTest(year=year):
                data = {**self.valid_data, "year": year}

                response = self.client.post(self.create_url, data)

                self.assertEqual(response.status_code, 302)
                self.assertTrue(Vehicle.objects.filter(year=year).exists())

    def test_years_outside_boundaries_are_rejected(self):
        for year in (1885, latest_vehicle_year() + 1):
            with self.subTest(year=year):
                response = self.client.post(
                    self.create_url, {**self.valid_data, "year": year}
                )

                self.assertEqual(response.status_code, 200)
                self.assertIn("year", response.context["form"].errors)
                self.assertEqual(Vehicle.objects.count(), 0)

    def test_zero_mileage_is_accepted(self):
        response = self.client.post(
            self.create_url, {**self.valid_data, "current_mileage": 0}
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Vehicle.objects.get().current_mileage, 0)

    def test_negative_mileage_is_rejected_without_saving(self):
        response = self.client.post(
            self.create_url, {**self.valid_data, "current_mileage": -1}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("current_mileage", response.context["form"].errors)
        self.assertEqual(Vehicle.objects.count(), 0)

    def test_invalid_submission_does_not_change_existing_vehicles(self):
        existing = Vehicle.objects.create(**self.valid_data)

        response = self.client.post(
            self.create_url,
            {"make": "", "model": "", "year": 1885, "current_mileage": -1},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Vehicle.objects.count(), 1)
        existing.refresh_from_db()
        self.assertEqual(existing.current_mileage, 45000)

    def test_nonexistent_vehicle_returns_404(self):
        response = self.client.get(reverse("vehicle_detail", args=[999999]))

        self.assertEqual(response.status_code, 404)
