from django.test import TestCase
from django.urls import reverse

from .models import Vehicle, latest_vehicle_year


class VehicleEditTests(TestCase):
    def setUp(self):
        self.vehicle = Vehicle.objects.create(
            make="Kia", model="Sportage", year=2023, current_mileage=45000
        )
        self.other_vehicle = Vehicle.objects.create(
            make="Toyota", model="Corolla", year=2020, current_mileage=10000
        )
        self.edit_url = reverse("vehicle_edit", args=[self.vehicle.pk])
        self.detail_url = reverse("vehicle_detail", args=[self.vehicle.pk])
        self.valid_data = {
            "make": "Kia",
            "model": "Sportage Hybrid",
            "year": 2024,
            "current_mileage": 50000,
        }

    def test_edit_page_prefills_saved_vehicle_details(self):
        response = self.client.get(self.edit_url)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["is_edit"])
        form = response.context["form"]
        self.assertEqual(form.instance.pk, self.vehicle.pk)
        self.assertEqual(form.initial["make"], "Kia")
        self.assertEqual(form.initial["model"], "Sportage")
        self.assertEqual(form.initial["year"], 2023)
        self.assertEqual(form.initial["current_mileage"], 45000)
        self.assertContains(response, "Save changes")

    def test_vehicle_detail_links_to_edit_page(self):
        response = self.client.get(self.detail_url)

        self.assertContains(response, self.edit_url)

    def test_successful_edit_updates_same_record_without_creating_another(self):
        original_pk = self.vehicle.pk

        response = self.client.post(self.edit_url, self.valid_data)

        self.assertRedirects(response, self.detail_url)
        self.assertEqual(Vehicle.objects.count(), 2)
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.pk, original_pk)
        self.assertEqual(self.vehicle.model, "Sportage Hybrid")
        self.assertEqual(self.vehicle.year, 2024)
        self.assertEqual(self.vehicle.current_mileage, 50000)
        self.assertContains(self.client.get(self.detail_url), "Sportage Hybrid")
        self.assertContains(self.client.get(reverse("vehicle_list")), "Sportage Hybrid")

    def test_editing_one_vehicle_does_not_change_another(self):
        self.client.post(self.edit_url, self.valid_data)

        self.other_vehicle.refresh_from_db()
        self.assertEqual(self.other_vehicle.make, "Toyota")
        self.assertEqual(self.other_vehicle.model, "Corolla")
        self.assertEqual(self.other_vehicle.year, 2020)
        self.assertEqual(self.other_vehicle.current_mileage, 10000)
        self.assertEqual(Vehicle.objects.count(), 2)

    def test_invalid_year_boundaries_preserve_existing_data(self):
        for year in (1885, latest_vehicle_year() + 1):
            with self.subTest(year=year):
                response = self.client.post(
                    self.edit_url, {**self.valid_data, "year": year}
                )

                self.assertEqual(response.status_code, 200)
                self.assertIn("year", response.context["form"].errors)
                self.vehicle.refresh_from_db()
                self.assertEqual(self.vehicle.year, 2023)
                self.assertEqual(self.vehicle.model, "Sportage")
                self.assertEqual(Vehicle.objects.count(), 2)

    def test_negative_mileage_preserves_existing_data(self):
        response = self.client.post(
            self.edit_url, {**self.valid_data, "current_mileage": -1}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("current_mileage", response.context["form"].errors)
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.current_mileage, 45000)
        self.assertEqual(self.vehicle.model, "Sportage")
        self.assertEqual(Vehicle.objects.count(), 2)

    def test_missing_required_fields_do_not_change_vehicle(self):
        for field in self.valid_data:
            with self.subTest(field=field):
                data = self.valid_data.copy()
                data[field] = ""

                response = self.client.post(self.edit_url, data)

                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
                self.vehicle.refresh_from_db()
                self.assertEqual(self.vehicle.model, "Sportage")
                self.assertEqual(self.vehicle.year, 2023)
                self.assertEqual(self.vehicle.current_mileage, 45000)
                self.assertEqual(Vehicle.objects.count(), 2)

    def test_invalid_edit_preserves_all_fields_and_other_vehicle(self):
        response = self.client.post(
            self.edit_url,
            {"make": "Changed", "model": "", "year": 1885, "current_mileage": -1},
        )

        self.assertEqual(response.status_code, 200)
        self.vehicle.refresh_from_db()
        self.other_vehicle.refresh_from_db()
        self.assertEqual(
            (self.vehicle.make, self.vehicle.model, self.vehicle.year, self.vehicle.current_mileage),
            ("Kia", "Sportage", 2023, 45000),
        )
        self.assertEqual(self.other_vehicle.model, "Corolla")
        self.assertEqual(Vehicle.objects.count(), 2)

    def test_nonexistent_vehicle_edit_returns_404_for_get_and_post(self):
        missing_url = reverse("vehicle_edit", args=[999999])

        self.assertEqual(self.client.get(missing_url).status_code, 404)
        self.assertEqual(self.client.post(missing_url, self.valid_data).status_code, 404)
        self.assertEqual(Vehicle.objects.count(), 2)
