# GarageBook

GarageBook is a web app for tracking vehicles, maintenance, and expenses.

Built by Evgeny and Alexander using Python and Django.

## Current status

The vehicle feature lets you add a vehicle, see it in your garage, open its detail page, and edit its details and current mileage. Maintenance and expense tracking are being developed separately.

## Run locally

Requires Python 3.13 and Git.

1. Clone this repository and open its folder in a terminal.
2. Create a virtual environment:

   ```powershell
   py -m venv .venv
   ```

3. Install dependencies:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

4. Set up the local database:

   ```powershell
   .\.venv\Scripts\python.exe manage.py migrate
   ```

5. Start the development server:

   ```powershell
   .\.venv\Scripts\python.exe manage.py runserver
   ```

6. Open http://127.0.0.1:8000/ in a browser.

Press Ctrl+C in the terminal to stop the server.

## Check the vehicle feature

1. On the garage page, select **Add a vehicle**.
2. Enter a make, model, valid year, and non-negative current mileage. Save the vehicle.
3. Confirm that its detail page opens and the vehicle appears on the garage page.
4. On the detail page, select **Edit vehicle**, change its details or current mileage, and save.
5. Confirm the new details appear on both the detail page and garage page without creating another vehicle.
6. Try an invalid year or negative mileage when adding or editing. The form should show an error and leave saved data unchanged.
7. Stop the server with Ctrl+C, start it again, and confirm that the saved details are still there.

Run the automated tests with:

```powershell
.\.venv\Scripts\python.exe manage.py test
```
