# GarageBook

GarageBook is a web app for tracking vehicles, maintenance, and expenses.

Built by Evgeny and Alexander using Python and Django.

## Current status

The vehicle feature lets you add a vehicle, see it in your garage, and open its detail page. Maintenance and expense tracking are being developed separately.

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
4. Try adding another vehicle with an invalid year or negative mileage. The form should show an error and should not save it.
5. Stop the server with Ctrl+C, start it again, and confirm that the saved vehicle is still there.
